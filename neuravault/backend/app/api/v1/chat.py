from fastapi import APIRouter, Depends, HTTPException, Body
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional, Dict, Any, AsyncGenerator
import uuid
import json
import asyncio
import logging

from app.api.deps import require_chat_session_access, require_vault_access
from app.api.v1.auth import get_current_user
from app.core.database import get_db
from app.models.chat import ChatSession, ChatMessage
from app.models.user import User
from app.services.reader import RAGService
from app.services.llm import llm_service

router = APIRouter(prefix="/chat", tags=["chat"])
logger = logging.getLogger(__name__)

_CHAT_GENERATION_ERROR_MESSAGE = "Failed to generate chat response"


def _raise_chat_generation_error(error: Optional[Dict[str, Any]] = None) -> None:
    logger.warning(
        "chat_generation_failed",
        extra={
            "error_type": (error or {}).get("type"),
            "error_message": (error or {}).get("message"),
        },
    )
    raise HTTPException(status_code=502, detail=_CHAT_GENERATION_ERROR_MESSAGE)


def _build_conversation_history(
    db: Session, session_id: UUID, exclude_message_id: UUID | None = None, limit: int = 6
) -> List[Dict[str, str]]:
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(limit + 1)
        .all()
    )

    history = []
    for message in reversed(messages):
        if exclude_message_id and message.id == exclude_message_id:
            continue
        if not message.content:
            continue
        history.append({"role": message.role, "content": message.content})

    return history[-limit:]


@router.post("/sessions")
async def create_chat_session(
    vault_id: UUID = Body(..., embed=True),
    title: Optional[str] = Body(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new chat session for a vault."""
    require_vault_access(db, vault_id, current_user.id)

    session = ChatSession(
        id=uuid.uuid4(), vault_id=vault_id, user_id=current_user.id, title=title
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    return {
        "session_id": str(session.id),
        "vault_id": str(vault_id),
        "title": session.title,
        "created_at": session.created_at.isoformat() if session.created_at else None,
    }


@router.get("/sessions")
async def list_chat_sessions(
    vault_id: UUID,
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List chat sessions for a user and vault."""
    require_vault_access(db, vault_id, current_user.id)

    sessions = (
        db.query(ChatSession)
        .filter(
            ChatSession.vault_id == vault_id, ChatSession.user_id == current_user.id
        )
        .order_by(ChatSession.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return {
        "sessions": [
            {
                "id": str(s.id),
                "title": s.title,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in sessions
        ]
    }


@router.post("/sessions/{session_id}/message")
async def send_message(
    session_id: UUID,
    content: str = Body(..., embed=True),
    stream: bool = Body(False, embed=True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Send a message to the RAG chatbot.
    Returns answer with citations from the user's vault.
    Supports streaming via SSE when stream=true.
    """
    # Get session
    session = require_chat_session_access(db, session_id, current_user.id)

    # Create user message
    user_message = ChatMessage(
        id=uuid.uuid4(), session_id=session_id, role="user", content=content
    )
    db.add(user_message)
    db.flush()
    conversation_history = _build_conversation_history(
        db, session_id, exclude_message_id=user_message.id
    )

    # RAG retrieval
    rag_service = RAGService(db)
    chunks = await rag_service.retrieve_context(
        query=content, vault_id=str(session.vault_id), top_k=10
    )

    if stream:
        return StreamingResponse(
            stream_rag_response(
                session_id,
                content,
                chunks,
                db,
                conversation_history=conversation_history,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    # Non-streaming response
    llm_result = await llm_service.generate(
        content,
        chunks,
        conversation_history=conversation_history,
    )
    if not llm_result["ok"]:
        _raise_chat_generation_error(llm_result.get("error"))

    answer = llm_result["content"]

    # Format citations
    sources = [
        rag_service.format_citation(chunk, i + 1) for i, chunk in enumerate(chunks[:5])
    ]

    # Create assistant message
    assistant_message = ChatMessage(
        id=uuid.uuid4(),
        session_id=session_id,
        role="assistant",
        content=answer,
        sources=sources,
        meta={
            "model": llm_service.model_name,
            "chunks_retrieved": len(chunks),
            "usage": llm_result["usage"],
            "latency_ms": llm_result["latency_ms"],
        },
    )
    db.add(assistant_message)
    db.commit()

    return {
        "message_id": str(assistant_message.id),
        "role": "assistant",
        "content": answer,
        "sources": sources,
        "created_at": assistant_message.created_at.isoformat()
        if assistant_message.created_at
        else None,
    }


async def stream_rag_response(
    session_id: UUID,
    query: str,
    chunks: List[Dict[str, Any]],
    db: Session,
    conversation_history: Optional[List[Dict[str, str]]] = None,
) -> AsyncGenerator[str, None]:
    """
    Stream RAG response using Server-Sent Events.
    """
    rag_service = RAGService(db)
    message_id = str(uuid.uuid4())
    full_response = ""
    llm_metadata = {"usage": None, "latency_ms": None}
    sources = [
        rag_service.format_citation(chunk, i + 1) for i, chunk in enumerate(chunks[:5])
    ]

    try:
        async for event in llm_service.generate_streaming(
            query,
            chunks,
            conversation_history=conversation_history,
        ):
            if event["type"] == "content":
                text_chunk = event["content"]
                full_response += text_chunk
                yield f"data: {json.dumps({'type': 'content', 'content': text_chunk})}\n\n"
                await asyncio.sleep(0.01)
            elif event["type"] == "metadata":
                llm_metadata = {
                    "usage": event.get("usage"),
                    "latency_ms": event.get("latency_ms"),
                }
            elif event["type"] == "error":
                logger.warning(
                    "chat_stream_generation_failed",
                    extra={
                        "error_type": event["error"].get("type"),
                        "error_message": event["error"].get("message"),
                    },
                )
                yield (
                    "data: "
                    + json.dumps(
                        {
                            "type": "error",
                            "error": {
                                "type": "generation_error",
                                "message": _CHAT_GENERATION_ERROR_MESSAGE,
                            },
                        }
                    )
                    + "\n\n"
                )
                return

        # Send completion event
        yield f"data: {json.dumps({'type': 'done', 'message_id': message_id})}\n\n"

        # Save message to database
        assistant_message = ChatMessage(
            id=uuid.UUID(message_id),
            session_id=session_id,
            role="assistant",
            content=full_response,
            sources=sources,
            meta={
                "model": llm_service.model_name,
                "chunks_retrieved": len(chunks),
                "usage": llm_metadata["usage"],
                "latency_ms": llm_metadata["latency_ms"],
            },
        )
        db.add(assistant_message)
        db.commit()

    except Exception as e:
        logger.exception("chat_stream_unexpected_error")
        yield (
            "data: "
            + json.dumps(
                {
                    "type": "error",
                    "error": {
                        "type": "stream_error",
                        "message": "Failed to stream response",
                    },
                }
            )
            + "\n\n"
        )


@router.get("/sessions/{session_id}/history")
async def get_chat_history(
    session_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get message history for a chat session."""
    require_chat_session_access(db, session_id, current_user.id)

    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    return {
        "messages": [
            {
                "id": str(m.id),
                "role": m.role,
                "content": m.content,
                "sources": m.sources,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in messages
        ]
    }
