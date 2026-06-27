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
    list_decisions as _list_decisions,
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
from app.models.decision_graph import DecisionGraph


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
            dims_result = await self.decomp.expand_dimensions(
                result,
                existing_dimensions=[],
                conversation_summary="",
            )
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

    def _build_conversation_summary(self, history: list[dict]) -> str:
        """从对话历史构建摘要，供增量维度展开使用"""
        parts = []
        # 取最近 4 轮有效对话（用户确认/补充类消息）
        relevant = [
            msg["content"]
            for msg in history[-10:]
            if msg.get("role") == "user" and msg.get("content", "").strip()
        ]
        for i, content in enumerate(relevant[-4:], 1):
            short = content[:200] if len(content) > 200 else content
            parts.append(f"第{i}轮: {short}")
        return "\n".join(parts) if parts else "暂无对话历史"

    def _track_dimension_changes(
        self,
        old_dims: list[dict],
        new_dims: list[dict],
        llm_new: list[str] | None,
        llm_deepened: list[str] | None,
    ) -> tuple[list[str], list[str]]:
        """对比新旧维度列表，识别新增和深化的维度

        优先使用 LLM 返回的 new_dimensions / deepened_dimensions，
        如果 LLM 未提供，则通过对比计算。
        """
        old_names = {d.get("name", "") for d in old_dims}
        new_names = {d.get("name", "") for d in new_dims}

        if llm_new and llm_deepened:
            # LLM 提供的变化信息已包含缺失维度中的新增
            # 但仍需计算 deepended：对比 completeness 变化
            old_by_name = {d.get("name", ""): d.get("completeness_score", 0) for d in old_dims}
            computed_deepened = []
            for nd in new_dims:
                name = nd.get("name", "")
                if name in old_by_name:
                    new_score = nd.get("completeness_score", 0)
                    if new_score > old_by_name.get(name, 0):
                        computed_deepened.append(name)
            return llm_new, computed_deepened or llm_deepened

        # 程序化对比
        new_ones = [n for n in new_names if n not in old_names]
        old_by_name = {d.get("name", ""): d.get("completeness_score", 0) for d in old_dims}
        deepened = []
        for nd in new_dims:
            name = nd.get("name", "")
            if name in old_by_name:
                new_score = nd.get("completeness_score", 0)
                if new_score > old_by_name.get(name, 0):
                    deepened.append(name)
        return new_ones, deepened

    async def _handle_dimension_stage(self, state: DialogState, user_message: str) -> dict:
        # 收集当前已有的维度信息用于增量展开
        existing_dims = state.dimensions_data.get("dimensions", [])
        prev_missing = state.dimensions_data.get("missing_dimensions", [])
        conversation_summary = self._build_conversation_summary(state.history)

        # 准备输入：融合意图 + 已有维度 + 用户补充
        expand_input = {
            **state.intent_data,
            "user_supplement": user_message,
            "missing_dimensions": prev_missing,
        }

        updated_dims = await self.decomp.expand_dimensions(
            expand_input,
            existing_dimensions=existing_dims,
            conversation_summary=conversation_summary,
        )

        # 识别维度变化
        llm_new = updated_dims.get("new_dimensions")
        llm_deepened = updated_dims.get("deepened_dimensions")
        new_dims, deepened_dims = self._track_dimension_changes(
            existing_dims, updated_dims.get("dimensions", []), llm_new, llm_deepened
        )

        # 记录变化元数据
        updated_dims["_meta"] = {
            "new_dimensions": new_dims,
            "deepened_dimensions": deepened_dims,
        }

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

        notes = []
        if new_dims:
            notes.append(f"新增维度：{'、'.join(new_dims)}")
        if deepened_dims:
            notes.append(f"深化维度：{'、'.join(deepened_dims)}")

        return {
            "stage": state.stage.value,
            "message": "维度展开尚不充分，请继续补充：",
            "dimensions": updated_dims,
            "missing": updated_dims.get("missing_dimensions", []),
            "changes": {
                "new": new_dims,
                "deepened": deepened_dims,
            },
            "notes": "; ".join(notes) if notes else "暂无显著变化",
        }

    def _build_decision_dependency_report(
        self,
        decision_id: str,
        all_decisions_mapping: dict[str, Decision],
    ) -> dict:
        """为指定决策构建依赖图报告。"""
        decisions_in_domain = list(all_decisions_mapping.values())
        graph = DecisionGraph()

        # 把所有决策加入图
        for d in decisions_in_domain:
            graph.add_node(d.id)

        # 添加依赖边（从每个决策的 dependency_graph 字段读取）
        for d in decisions_in_domain:
            for from_id, condition in d.dependency_graph.items():
                graph.add_dependency(from_id, d.id, condition)

        # 检查环
        cycles = graph.detect_cycle()

        # 获取当前决策的依赖信息
        prerequisites = graph.get_prerequisites(decision_id)
        dependents = graph.get_dependents(decision_id)

        return {
            "decision_id": decision_id,
            "has_cycle": len(cycles) > 0,
            "cycles": [" → ".join(c) for c in cycles],
            "prerequisites": [
                {"id": pid, "condition": cond} for pid, cond in prerequisites
            ],
            "dependents": [
                {"id": did, "condition": cond} for did, cond in dependents
            ],
            "topological_order": graph.topological_sort(),
            "graph_dict": graph.to_dict(),
        }

    async def _handle_closure_stage(self, state: DialogState, user_message: str) -> dict:
        overall_score = state.closure_result.get("completeness_score", 0)

        # 构建决策依赖图报告
        all_decisions = _list_decisions(domain_id=state.domain_id) if state.domain_id else []
        all_dec_mapping = {d.id: d for d in all_decisions}
        dep_report = {}
        for d in all_decisions:
            dep_report[d.id] = self._build_decision_dependency_report(d.id, all_dec_mapping)
        state.closure_result["dependency_reports"] = dep_report

        # 简单逻辑：用户确认后直接进入文档生成
        if "确认" in user_message or "生成" in user_message or overall_score >= 0.85:
            return await self._handle_output_stage(state, user_message)

        return {
            "stage": state.stage.value,
            "message": "闭环评分未达标，请补充以下信息：",
            "closure": state.closure_result,
            "flags": state.closure_result.get("flags", []),
            "dependency_reports": dep_report,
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
