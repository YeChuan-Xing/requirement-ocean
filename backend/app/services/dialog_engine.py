"""Dialog Engine - 4阶段对话状态机"""

from __future__ import annotations
import json
import logging
import uuid
from datetime import datetime
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)

from .decomp_engine import DecompEngine, MockLLMClient
from .closure_detector import run_closure_check
from .requirement_store import (
    save_decision_domain,
    save_decision,
    save_info_dimension,
    save_collection_point,
    save_field,
    save_source,
    save_session,
    get_closure_check as load_closure_check,
)
from .doc_generator import generate_document


class DialogStage(str, Enum):
    INTENT_UNDERSTANDING = "intent_understanding"
    DIMENSION_EXPANSION = "dimension_expansion"
    CLOSURE_DETECTION = "closure_detection"
    STRUCTURED_OUTPUT = "structured_output"
    COMPLETED = "completed"


class DialogState:
    """对话状态"""

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.stage = DialogStage.INTENT_UNDERSTANDING
        self.history: list[dict] = []
        self.intent_data: dict = {}
        self.dimensions_data: dict = {}
        self.closure_result: dict = {}
        self.domain_id: str = ""
        self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "stage": self.stage.value,
            "history": self.history,
            "intent_data": self.intent_data,
            "dimensions_data": self.dimensions_data,
            "closure_result": self.closure_result,
            "domain_id": self.domain_id,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> DialogState:
        state = cls(data["session_id"])
        state.stage = DialogStage(data["stage"])
        state.history = data.get("history", [])
        state.intent_data = data.get("intent_data", {})
        state.dimensions_data = data.get("dimensions_data", {})
        state.closure_result = data.get("closure_result", {})
        state.domain_id = data.get("domain_id", "")
        state.created_at = data.get("created_at", "")
        state.updated_at = data.get("updated_at", "")
        return state


# In-memory session store (MVP)
_sessions: dict[str, DialogState] = {}


class DialogEngine:
    """4阶段对话引擎"""

    def __init__(self, decomp_engine: DecompEngine | None = None):
        self.decomp = decomp_engine or DecompEngine()

    def start_session(self) -> DialogState:
        session_id = str(uuid.uuid4())[:8]
        state = DialogState(session_id)
        _sessions[session_id] = state
        return state

    def get_session(self, session_id: str) -> DialogState | None:
        return _sessions.get(session_id)

    async def process_message(self, session_id: str, user_message: str) -> dict:
        state = _sessions.get(session_id)
        if not state:
            return {"error": "Session not found"}

        state.history.append({"role": "user", "content": user_message})
        state.updated_at = datetime.now().isoformat()

        if state.stage == DialogStage.INTENT_UNDERSTANDING:
            result = await self._handle_intent_stage(state, user_message)
        elif state.stage == DialogStage.DIMENSION_EXPANSION:
            result = await self._handle_dimension_stage(state, user_message)
        elif state.stage == DialogStage.CLOSURE_DETECTION:
            result = await self._handle_closure_stage(state, user_message)
        elif state.stage == DialogStage.STRUCTURED_OUTPUT:
            result = await self._handle_output_stage(state, user_message)
        else:
            result = {"message": "对话已完成", "stage": state.stage.value}

        # 持久化会话状态到 PostgreSQL
        try:
            save_session(state.to_dict())
        except Exception as e:
            logger.warning(f"Session persist failed (non-fatal): {e}")

        return result

    async def _handle_intent_stage(self, state: DialogState, user_message: str) -> dict:
        result = await self.decomp.understand_intent(user_message, state.history)
        state.intent_data = result

        if result.get("confidence", 0) >= 0.7:
            # 意图足够明确，进入维度展开
            state.stage = DialogStage.DIMENSION_EXPANSION
            dims_result = await self.decomp.expand_dimensions(result)
            state.dimensions_data = dims_result
            state.history.append({"role": "assistant", "content": json.dumps(dims_result, ensure_ascii=False)})

            return {
                "stage": state.stage.value,
                "message": "已理解您的需求，进入维度展开阶段。以下是初步拆解：",
                "intent": result,
                "dimensions": dims_result,
                "next_action": "请确认或补充各维度的信息",
            }
        else:
            follow_ups = result.get("follow_up_questions", ["请进一步描述您的需求"])
            state.history.append({"role": "assistant", "content": json.dumps(follow_ups, ensure_ascii=False)})
            return {
                "stage": state.stage.value,
                "message": "还需要更多信息来理解您的需求：",
                "follow_up_questions": follow_ups,
            }

    async def _handle_dimension_stage(self, state: DialogState, user_message: str) -> dict:
        # 重新展开维度，融入用户补充
        updated_dims = await self.decomp.expand_dimensions({
            **state.intent_data,
            "user_supplement": user_message,
        })
        state.dimensions_data = updated_dims

        overall = updated_dims.get("overall_completeness", 0)
        # Allow explicit user confirmation to proceed even if mock completeness is low
        if overall >= 0.7 or any(kw in user_message for kw in ["确认", "生成", "继续", "够了吧"]):
            # 维度展开充分，进入闭环检测
            state.stage = DialogStage.CLOSURE_DETECTION

            # 构建需求树并存储
            domain, decisions, info_dims, cps, fields, sources = await self.decomp.build_requirement_tree(
                state.intent_data, state.dimensions_data
            )
            state.domain_id = domain.id
            save_decision_domain(domain)
            for d in decisions:
                save_decision(d)
            for dim in info_dims:
                save_info_dimension(dim)
            for cp in cps:
                save_collection_point(cp)
            for f in fields:
                save_field(f)
            for s in sources:
                save_source(s)

            # 运行闭环检测
            for d in decisions:
                run_closure_check(d.id)

            # 获取第一个决策的检测结果
            if decisions:
                check = load_closure_check(decisions[0].id)
                if check:
                    state.closure_result = check.to_dict() if hasattr(check, "to_dict") else {}

            state.history.append({"role": "assistant", "content": f"闭环评分：{state.closure_result.get('completeness_score', 'N/A')}"})

            return {
                "stage": state.stage.value,
                "message": "已进入闭环检测阶段",
                "dimensions": updated_dims,
                "closure": state.closure_result,
                "next_action": "请补充闭环缺口信息，或确认生成文档",
            }

        return {
            "stage": state.stage.value,
            "message": "维度展开尚不充分，请继续补充：",
            "dimensions": updated_dims,
            "missing": updated_dims.get("missing_dimensions", []),
        }

    async def _handle_closure_stage(self, state: DialogState, user_message: str) -> dict:
        overall_score = state.closure_result.get("completeness_score", 0)

        # 简单逻辑：用户确认后直接进入文档生成
        if "确认" in user_message or "生成" in user_message or overall_score >= 0.85:
            return await self._handle_output_stage(state, user_message)

        return {
            "stage": state.stage.value,
            "message": "闭环评分未达标，请补充以下信息：",
            "closure": state.closure_result,
            "flags": state.closure_result.get("flags", []),
        }

    async def _handle_output_stage(self, state: DialogState, user_message: str) -> dict:
        doc = generate_document(
            intent=state.intent_data,
            dimensions=state.dimensions_data,
            closure=state.closure_result,
        )
        state.stage = DialogStage.COMPLETED
        state.history.append({"role": "assistant", "content": "文档已生成"})

        return {
            "stage": state.stage.value,
            "message": "需求文档已生成",
            "document": doc,
        }
