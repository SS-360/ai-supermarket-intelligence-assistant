"""AI Shopping Assistant routes (SQL + RAG + Anti-Hallucination)."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai_engine.chatbot.assistant import SupermarketAssistant

from ..auth import get_optional_user
from ..config import get_settings
from ..database import get_db
from ..models import User
from ..rate_limit import limiter
from ..schemas import ChatRequest, ChatResponse
from ..services.inventory_service import mark_expired_batches

router = APIRouter(prefix="/api/chatbot", tags=["AI Shopping Assistant"])
settings = get_settings()
_assistant: Optional[SupermarketAssistant] = None


def get_assistant() -> SupermarketAssistant:
    global _assistant
    if _assistant is None:
        _assistant = SupermarketAssistant()
    return _assistant


@router.get("/status")
def chatbot_status():
    assistant = get_assistant()
    return {
        "mode": assistant.llm.active_mode,
        "live_llm_enabled": assistant.llm.is_live_llm_available(),
        "rag_chunks_indexed": len(assistant.rag.chunks),
    }


@router.post("/ask", response_model=ChatResponse)
@limiter.limit(settings.RATE_LIMIT_CHAT)
def ask_assistant(
    request: Request,
    payload: ChatRequest,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    mark_expired_batches(db)
    assistant = get_assistant()
    result = assistant.answer(
        db,
        message=payload.message,
        session_id=payload.session_id,
        user_id=current_user.id if current_user else None,
        data_scope=payload.data_scope,
    )
    return ChatResponse(**result)
