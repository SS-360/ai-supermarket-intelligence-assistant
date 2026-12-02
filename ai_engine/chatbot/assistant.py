"""AI Shopping Assistant orchestrator combining intent detection, SQL, RAG, LLM, and validation."""

from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.app.models import ChatLog

from .intent_classifier import ParsedIntent, classify_query
from .llm_client import LLMClient
from .rag_retriever import RetrievedChunk, get_rag_retriever
from .response_validator import validate_response
from .sql_retriever import retrieve_from_database


def _format_deterministic_reply(
    user_query: str,
    parsed: ParsedIntent,
    products: List[Dict[str, Any]],
    recommendations: List[Dict[str, Any]],
    rag_chunks: List[RetrievedChunk],
    is_demo_mode: bool,
) -> str:
    if parsed.intent == "greeting":
        return (
            "Hello! Welcome to FreshMart AI Supermarket Assistant. "
            "You can ask me about product prices, stock availability, active offers, "
            "budget items (e.g., 'products under Rs.100'), frequently bought-together suggestions, "
            "or store policies."
        )

    parts: List[str] = []

    if parsed.intent == "policy_faq" and rag_chunks:
        top = rag_chunks[0]
        parts.append(f"Based on our store documentation ({top.source} - {top.section}):\n{top.content}")
        if products:
            parts.append("\nMatching store products:")
    elif products:
        if parsed.intent == "offers_query":
            parts.append(f"Here are {len(products)} product(s) currently on active offer:")
        elif parsed.intent == "budget_filter" and parsed.max_price is not None:
            parts.append(f"Found {len(products)} in-stock product(s) priced under Rs.{parsed.max_price:.0f}:")
        elif parsed.intent == "category_query" and parsed.category_hint:
            parts.append(f"Available products in {parsed.category_hint}:")
        elif parsed.intent == "recommendation_query":
            parts.append(f"Matched item(s) for your query: {', '.join(p['name'] for p in products[:3])}.")
        else:
            parts.append(f"Here is what I found in our live store inventory ({len(products)} match(es)):")

        for p in products[:6]:
            if p["discounted_price"] < p["price"]:
                price_txt = f"Rs.{p['discounted_price']:.2f} (MRP Rs.{p['price']:.2f} - {p['offer_title']})"
            else:
                price_txt = f"Rs.{p['price']:.2f}"
            stock_txt = (
                f"In stock ({p['available_quantity']} units)"
                if p["in_stock"]
                else "Currently OUT OF STOCK (0 non-expired units)"
            )
            parts.append(
                f"• {p['name']} ({p['unit']}, {p['brand']}): {price_txt} | {stock_txt} | {p['aisle_location']}"
            )
    elif rag_chunks:
        top = rag_chunks[0]
        parts.append(f"From our store guide ({top.source} - {top.section}):\n{top.content}")
    else:
        parts.append(
            "I could not find any matching products, offers, or store information for your request in our live database. "
            "Please try searching by a specific product name, brand, or category (for example: Aavin milk, Ponni rice, dairy category, or return policy)."
        )

    if recommendations:
        parts.append("\nFrequently bought together (from Market Basket Analysis):")
        for r in recommendations[:4]:
            parts.append(
                f"• {r['name']} ({r['unit']}) — Rs.{r['discounted_price']:.2f} "
                f"(Confidence: {r.get('confidence', 0)*100:.0f}%, Lift: {r.get('lift', 1):.2f}x, {r['aisle_location']})"
            )
    elif parsed.intent == "recommendation_query" and products:
        parts.append(
            "\nNo strong historical basket association rules were found yet for that item in our transaction history."
        )

    if is_demo_mode:
        parts.append("\n[Mode: Verified Database & RAG Demo Fallback — deterministic grounded response]")

    return "\n".join(parts)


class SupermarketAssistant:
    def __init__(self):
        self.rag = get_rag_retriever()
        self.llm = LLMClient()

    def _get_recent_context(self, db: Session, session_id: str) -> tuple[Optional[str], List[int]]:
        recent = (
            db.query(ChatLog)
            .filter(ChatLog.session_id == session_id)
            .order_by(desc(ChatLog.id))
            .limit(3)
            .all()
        )
        if not recent:
            return None, []
        summary = "\n".join(
            f"User: {r.user_query}\nAssistant: {r.assistant_response[:200]}"
            for r in reversed(recent)
        )
        # Try resolving product names mentioned in the last assistant response
        last_reply = recent[0].assistant_response
        return summary, []

    def answer(
        self,
        db: Session,
        message: str,
        session_id: Optional[str] = None,
        user_id: Optional[int] = None,
        data_scope: str = "all",
    ) -> Dict[str, Any]:
        sid = session_id or f"chat-{uuid.uuid4().hex[:12]}"
        parsed = classify_query(message)
        history_summary, context_ids = self._get_recent_context(db, sid)

        # If follow-up without explicit product terms, re-run on previous user query terms
        if parsed.is_followup and not parsed.search_terms and history_summary:
            prev_logs = (
                db.query(ChatLog)
                .filter(ChatLog.session_id == sid)
                .order_by(desc(ChatLog.id))
                .limit(3)
                .all()
            )
            for log in prev_logs:
                prev_parsed = classify_query(log.user_query)
                if prev_parsed.search_terms:
                    parsed.search_terms = prev_parsed.search_terms
                    break

        products: List[Dict[str, Any]] = []
        recommendations: List[Dict[str, Any]] = []
        if parsed.needs_sql:
            products, recommendations = retrieve_from_database(
                db,
                parsed=parsed,
                data_scope=data_scope,
                context_product_ids=context_ids,
            )

        rag_chunks: List[RetrievedChunk] = []
        if parsed.needs_rag or (parsed.needs_sql and not products):
            rag_chunks = self.rag.retrieve(message, top_k=2)

        retrieval_source = (
            "sql+rag"
            if (products and rag_chunks)
            else ("sql" if products else ("rag" if rag_chunks else "none"))
        )

        # Generate reply via configured LLM if active, else deterministic grounded mode
        llm_reply = None
        if self.llm.is_live_llm_available() and parsed.intent != "greeting":
            llm_reply = self.llm.generate_grounded_reply(
                user_query=message,
                intent=parsed.intent,
                products=products,
                recommendations=recommendations,
                rag_chunks=rag_chunks,
                history_summary=history_summary,
            )

        is_demo_mode = llm_reply is None
        reply = llm_reply or _format_deterministic_reply(
            user_query=message,
            parsed=parsed,
            products=products,
            recommendations=recommendations,
            rag_chunks=rag_chunks,
            is_demo_mode=not self.llm.is_live_llm_available(),
        )

        passed, _reason = validate_response(
            reply=reply,
            intent=parsed.intent,
            products=products,
            recommendations=recommendations,
            rag_chunks=rag_chunks,
        )
        if not passed:
            # Strict fallback if LLM response failed factual validation
            reply = _format_deterministic_reply(
                user_query=message,
                parsed=parsed,
                products=products,
                recommendations=recommendations,
                rag_chunks=rag_chunks,
                is_demo_mode=True,
            )

        mode_label = self.llm.active_mode if not is_demo_mode else "demo_fallback"
        log_entry = ChatLog(
            session_id=sid,
            user_id=user_id,
            user_query=message,
            detected_intent=parsed.intent,
            retrieval_source=retrieval_source,
            llm_mode=mode_label,
            assistant_response=reply,
            validation_passed=passed,
        )
        db.add(log_entry)
        db.commit()

        sources = []
        if products:
            sources.append("MySQL / Live Inventory & Offers DB")
        if recommendations:
            sources.append("Apriori Market Basket Rules")
        for c in rag_chunks:
            sources.append(f"RAG: {c.source} ({c.section})")

        return {
            "session_id": sid,
            "reply": reply,
            "intent": parsed.intent,
            "retrieval_source": retrieval_source,
            "llm_mode": mode_label,
            "validation_passed": passed,
            "products": products,
            "recommendations": recommendations,
            "sources": list(dict.fromkeys(sources)),
        }
