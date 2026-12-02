"""Configurable LLM provider client with explicit demo fallback mode."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from backend.app.config import get_settings

from .rag_retriever import RetrievedChunk


class LLMClient:
    """
    Wraps external LLM providers (Groq, OpenAI, Anthropic) configured via environment variables.
    If no API key is set or provider == 'demo', explicitly operates in deterministic fallback mode.
    """

    def __init__(self):
        settings = get_settings()
        self.provider = (settings.LLM_PROVIDER or "demo").lower().strip()
        self.api_key = settings.resolved_llm_api_key
        self.model = settings.LLM_MODEL
        self.base_url = settings.LLM_BASE_URL
        self.temperature = settings.LLM_TEMPERATURE

    @property
    def active_mode(self) -> str:
        if self.provider in ("groq", "openai", "anthropic") and self.api_key:
            return f"llm:{self.provider}:{self.model}"
        return "demo_fallback"

    def is_live_llm_available(self) -> bool:
        return self.active_mode != "demo_fallback"

    def generate_grounded_reply(
        self,
        user_query: str,
        intent: str,
        products: List[Dict[str, Any]],
        recommendations: List[Dict[str, Any]],
        rag_chunks: List[RetrievedChunk],
        history_summary: Optional[str] = None,
    ) -> Optional[str]:
        """
        Attempt live LLM generation strictly grounded in retrieved facts.
        Returns None if operating in demo_fallback or if provider call fails.
        """
        if not self.is_live_llm_available():
            return None

        facts_payload = {
            "user_query": user_query,
            "detected_intent": intent,
            "database_products": [
                {
                    "sku": p["sku"],
                    "name": p["name"],
                    "brand": p["brand"],
                    "category": p["category"],
                    "unit": p["unit"],
                    "price_inr": p["price"],
                    "discounted_price_inr": p["discounted_price"],
                    "offer_title": p.get("offer_title"),
                    "available_quantity": p["available_quantity"],
                    "in_stock": p["in_stock"],
                    "aisle_location": p["aisle_location"],
                }
                for p in products
            ],
            "apriori_recommendations": [
                {
                    "name": r["name"],
                    "price_inr": r["discounted_price"],
                    "available_quantity": r["available_quantity"],
                    "aisle_location": r["aisle_location"],
                    "confidence": r.get("confidence"),
                    "lift": r.get("lift"),
                }
                for r in recommendations
            ],
            "store_policy_excerpts": [
                {"source": c.source, "section": c.section, "text": c.content}
                for c in rag_chunks
            ],
        }

        system_prompt = (
            "You are FreshMart AI Supermarket Assistant. "
            "STRICT GROUNDING RULE: Answer ONLY using the exact JSON database facts and store policy excerpts provided. "
            "NEVER invent prices, stock quantities, offers, aisle locations, or product names that are not present in the JSON. "
            "If database_products is empty for a product query and no policy excerpt answers the question, clearly inform the customer "
            "that the requested product or information is not currently available in our store database. "
            "Keep answers concise, helpful, and use 'Rs.' for currency."
        )
        user_prompt = (
            f"Conversation Context:\n{history_summary or 'None'}\n\n"
            f"Retrieved Verified Facts:\n{json.dumps(facts_payload, ensure_ascii=False)}\n\n"
            f"Customer Question: {user_query}"
        )

        try:
            if self.provider == "groq":
                from groq import Groq

                client = Groq(api_key=self.api_key)
                resp = client.chat.completions.create(
                    model=self.model or "llama-3.3-70b-versatile",
                    temperature=self.temperature,
                    max_tokens=450,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                )
                return resp.choices[0].message.content.strip()

            if self.provider == "openai":
                from openai import OpenAI

                kwargs = {"api_key": self.api_key}
                if self.base_url:
                    kwargs["base_url"] = self.base_url
                client = OpenAI(**kwargs)
                resp = client.chat.completions.create(
                    model=self.model or "gpt-4o-mini",
                    temperature=self.temperature,
                    max_tokens=450,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                )
                return resp.choices[0].message.content.strip()

            if self.provider == "anthropic":
                import anthropic

                kwargs = {"api_key": self.api_key}
                if self.base_url:
                    kwargs["base_url"] = self.base_url
                client = anthropic.Anthropic(**kwargs)
                resp = client.messages.create(
                    model=self.model or "claude-3-5-haiku-latest",
                    max_tokens=450,
                    temperature=self.temperature,
                    system=system_prompt,
                    messages=[{"role": "user", "content": user_prompt}],
                )
                return "".join(block.text for block in resp.content if hasattr(block, "text")).strip()
        except Exception:
            return None

        return None
