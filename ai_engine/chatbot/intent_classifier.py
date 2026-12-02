"""Rule-based + pattern intent detection and entity extraction for supermarket queries."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ParsedIntent:
    intent: str
    search_terms: List[str] = field(default_factory=list)
    category_hint: Optional[str] = None
    max_price: Optional[float] = None
    min_price: Optional[float] = None
    needs_sql: bool = True
    needs_rag: bool = False
    is_followup: bool = False


CATEGORY_ALIASES = {
    "dairy": "Dairy & Bakery",
    "bakery": "Dairy & Bakery",
    "milk": "Dairy & Bakery",
    "rice": "Rice, Grains & Pulses",
    "grain": "Rice, Grains & Pulses",
    "grains": "Rice, Grains & Pulses",
    "pulses": "Rice, Grains & Pulses",
    "dal": "Rice, Grains & Pulses",
    "oil": "Cooking Oils & Masalas",
    "oils": "Cooking Oils & Masalas",
    "masala": "Cooking Oils & Masalas",
    "spices": "Cooking Oils & Masalas",
    "beverage": "Beverages, Tea & Coffee",
    "beverages": "Beverages, Tea & Coffee",
    "drinks": "Beverages, Tea & Coffee",
    "tea": "Beverages, Tea & Coffee",
    "coffee": "Beverages, Tea & Coffee",
    "snack": "Snacks, Biscuits & Noodles",
    "snacks": "Snacks, Biscuits & Noodles",
    "biscuits": "Snacks, Biscuits & Noodles",
    "noodles": "Snacks, Biscuits & Noodles",
    "fruit": "Fruits & Vegetables",
    "fruits": "Fruits & Vegetables",
    "vegetable": "Fruits & Vegetables",
    "vegetables": "Fruits & Vegetables",
    "produce": "Fruits & Vegetables",
    "personal care": "Personal Care & Hygiene",
    "hygiene": "Personal Care & Hygiene",
    "soap": "Personal Care & Hygiene",
    "shampoo": "Personal Care & Hygiene",
    "household": "Household & Cleaning",
    "cleaning": "Household & Cleaning",
    "detergent": "Household & Cleaning",
    "breakfast": "Breakfast, Sauces & Spreads",
    "sauces": "Breakfast, Sauces & Spreads",
    "spreads": "Breakfast, Sauces & Spreads",
}

STOPWORDS = {
    "what", "is", "the", "price", "of", "cost", "rate", "how", "much", "does",
    "are", "available", "in", "stock", "do", "you", "have", "sell", "carry",
    "show", "me", "list", "all", "products", "items", "under", "below", "less",
    "than", "above", "over", "more", "rs", "inr", "rupees", "rupee", "currently",
    "on", "offer", "offers", "discount", "discounts", "deals", "deal", "can",
    "i", "buy", "along", "with", "pair", "together", "recommend", "recommendations",
    "category", "which", "where", "find", "aisle", "location", "for", "a", "an",
    "please", "tell", "about", "any", "some", "give", "and", "or", "to", "from",
    "there", "this", "that", "it", "they", "them", "its", "my", "our", "your",
    "store", "supermarket", "freshmart", "currently", "now", "today", "goes", "well",
}

RAG_POLICY_KEYWORDS = (
    "return", "refund", "exchange", "policy", "policies", "timing", "timings",
    "hours", "open", "close", "closing", "delivery", "pickup", "payment",
    "pay", "upi", "card", "cash", "expired", "expiry", "fefo", "privacy",
    "register", "account", "faq", "help", "support", "contact", "how does",
    "apriori", "floor plan", "aisles", "store guide",
)


def _extract_terms(cleaned: str) -> List[str]:
    tokens = re.findall(r"[a-z0-9']+", cleaned)
    terms = [t.strip("'") for t in tokens if t.strip("'") not in STOPWORDS and len(t) > 1]
    return terms


def classify_query(query: str) -> ParsedIntent:
    text = query.strip()
    low = text.lower()

    # Check if purely conversational follow-up referring to previous context ("it", "that", "this")
    pronoun_followup = bool(
        re.search(r"\b(it|that|this|them|same)\b", low)
        and len(_extract_terms(low)) == 0
    )

    # Price constraint extraction: "under Rs.100", "below 150", "under ₹50"
    max_price = None
    min_price = None
    m_under = re.search(r"(?:under|below|less\s+than|max|upto|up\s+to)\s*(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)", low)
    if m_under:
        max_price = float(m_under.group(1))
    m_above = re.search(r"(?:above|over|more\s+than|min|at\s+least)\s*(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)", low)
    if m_above:
        min_price = float(m_above.group(1))

    # Greeting
    if re.fullmatch(r"(hi|hello|hey|good morning|good afternoon|good evening|namaste)[!. ]*", low):
        return ParsedIntent(intent="greeting", needs_sql=False, needs_rag=False)

    # Check explicit recommendation / pairing intent
    if any(p in low for p in ("along with", "buy with", "goes with", "pair with", "frequently bought", "recommend", "combo", "complement")):
        terms = _extract_terms(low)
        return ParsedIntent(
            intent="recommendation_query",
            search_terms=terms,
            needs_sql=True,
            needs_rag=False,
            is_followup=pronoun_followup,
        )

    # Check explicit offers intent
    if any(p in low for p in ("offer", "offers", "discount", "discounts", "deal", "deals", "promo", "sale", "clearance")):
        terms = _extract_terms(low)
        return ParsedIntent(
            intent="offers_query",
            search_terms=terms,
            max_price=max_price,
            min_price=min_price,
            needs_sql=True,
            needs_rag=False,
            is_followup=pronoun_followup,
        )

    # Check policy / FAQ RAG intent
    if any(kw in low for kw in RAG_POLICY_KEYWORDS):
        # If query also asks about a specific aisle/product, combine SQL + RAG
        terms = _extract_terms(low)
        cat_hint = None
        for alias, cname in CATEGORY_ALIASES.items():
            if re.search(rf"\b{re.escape(alias)}\b", low):
                cat_hint = cname
                break
        is_aisle_product = "aisle" in low or "where" in low
        return ParsedIntent(
            intent="policy_faq" if not is_aisle_product else "aisle_query",
            search_terms=terms,
            category_hint=cat_hint,
            needs_sql=is_aisle_product and bool(terms),
            needs_rag=True,
            is_followup=pronoun_followup,
        )

    # Check category listing intent ("in the dairy category", "dairy products")
    cat_hint = None
    for alias, cname in CATEGORY_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", low):
            cat_hint = cname
            break

    if ("category" in low or "section" in low or "department" in low) and cat_hint:
        return ParsedIntent(
            intent="category_query",
            search_terms=[],
            category_hint=cat_hint,
            max_price=max_price,
            min_price=min_price,
            needs_sql=True,
            needs_rag=False,
        )

    # Price filter query ("products under Rs.100")
    if max_price is not None or min_price is not None:
        terms = _extract_terms(re.sub(r"(?:rs\.?|inr|₹)?\s*\d+(?:\.\d+)?", "", low))
        return ParsedIntent(
            intent="budget_filter",
            search_terms=terms,
            category_hint=cat_hint if not terms else None,
            max_price=max_price,
            min_price=min_price,
            needs_sql=True,
            needs_rag=False,
        )

    # Price query ("What is the price of Aavin milk?")
    if any(p in low for p in ("price", "cost", "rate", "how much")):
        terms = _extract_terms(low)
        return ParsedIntent(
            intent="price_query",
            search_terms=terms,
            needs_sql=True,
            needs_rag=False,
            is_followup=pronoun_followup,
        )

    # Stock / availability query ("Is rice available?", "stock of ...")
    if any(p in low for p in ("available", "availability", "stock", "in store", "have ", "carry", "sell")):
        terms = _extract_terms(low)
        return ParsedIntent(
            intent="stock_query",
            search_terms=terms,
            needs_sql=True,
            needs_rag=False,
            is_followup=pronoun_followup,
        )

    # Aisle / location query
    if any(p in low for p in ("where", "aisle", "shelf", "locate", "location")):
        terms = _extract_terms(low)
        return ParsedIntent(
            intent="aisle_query",
            search_terms=terms,
            needs_sql=True,
            needs_rag=True,
            is_followup=pronoun_followup,
        )

    # Default product search + RAG fallback
    terms = _extract_terms(low)
    return ParsedIntent(
        intent="product_search",
        search_terms=terms,
        category_hint=cat_hint if len(terms) <= 1 else None,
        needs_sql=bool(terms or cat_hint),
        needs_rag=True,
        is_followup=pronoun_followup,
    )
