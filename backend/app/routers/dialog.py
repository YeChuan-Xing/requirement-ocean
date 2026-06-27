"""Dialog Router - 对话接口"""

from __future__ import annotations
from fastapi import APIRouter
from pydantic import BaseModel

from ..services.dialog_engine import DialogEngine

router = APIRouter(prefix="/api/dialog", tags=["dialog"])
engine = DialogEngine()


class StartResponse(BaseModel):
    session_id: str
    stage: str
    message: str


class MessageRequest(BaseModel):
    message: str


@router.post("/start", response_model=StartResponse)
async def start_dialog():
    state = engine.start_session()
    return StartResponse(
        session_id=state.session_id,
        stage=state.stage.value,
        message="欢迎使用需求拆解助手！请描述您的业务需求。",
    )


@router.post("/{session_id}/message")
async def send_message(session_id: str, req: MessageRequest):
    result = await engine.process_message(session_id, req.message)
    return result


@router.get("/{session_id}/state")
async def get_state(session_id: str):
    state = engine.get_session(session_id)
    if not state:
        return {"error": "Session not found"}
    return state.to_dict()


@router.get("/sessions")
async def list_sessions():
    """List all sessions from PostgreSQL (for session list UI)."""
    from ..services.requirement_store import list_sessions_db
    return list_sessions_db(limit=50)
