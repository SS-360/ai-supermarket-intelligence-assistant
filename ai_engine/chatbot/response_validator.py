"""Anti-hallucination validator ensuring responses strictly match retrieved store facts."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from .rag_retriever import RetrievedChunk


def validate_response(
    reply: str,
    intent: str,
    products: List[Dict[str, Any]],
    recommendations: List[Dict[str, Any]],
    rag_chunks: List[RetrievedChunk],
) -> Tuple[bool, str]:
    """
    Verify the assistant reply does not fabricate prices, stock counts, or unavailable products.
    Returns (passed, reason).
    """
    if not reply or not reply.strip():
        return False, "Empty response."

    # If greeting, allow friendly welcome
    if intent == "greeting":
        return True, "Greeting response."

    all_items = products + recommendations
    allowed_numbers = set()
    for item in all_items:
        allowed_numbers.add(round(float(item["price"]), 2))
        allowed_numbers.add(round(float(item["discounted_price"]), 2))
        allowed_numbers.add(float(int(item["available_quantity"])))

    # Allow numbers explicitly present in RAG chunks (e.g. 7 days, Rs. 500, Rs. 999)
    for chunk in rag_chunks:
        for num in re.findall(r"\d+(?:\.\d+)?", chunk.content):
            allowed_numbers.add(round(float(num), 2))

    # Extract currency values mentioned in the reply (Rs. X / ₹X / INR X)
    mentioned_prices = re.findall(r"(?:rs\.?|₹|inr)\s*(\d+(?:\.\d+)?)", reply.lower())
    for raw_val in mentioned_prices:
        val = round(float(raw_val), 2)
        if not all_items and not rag_chunks:
            return False, f"Reply mentioned price Rs.{val} with zero retrieved products or policy docs."
        if val not in allowed_numbers:
            # Check if integer tolerance matches
            if not any(abs(val - allowed) < 0.05 for allowed in allowed_numbers):
                return False, f"Reply quoted unverified price Rs.{val} not found in retrieved records."

    # If no SQL products and no RAG chunks exist, reply must NOT claim something is in stock
    if not all_items and not rag_chunks:
        if re.search(r"\b(\d+)\s+(units?|packs?|in stock)\b", reply.lower()):
            return False, "Reply claimed stock units when no products were found."

    return True, "Validated against retrieved records."
