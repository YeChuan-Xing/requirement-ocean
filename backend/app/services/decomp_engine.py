"""5W1H+D Decomposition Engine - 需求拆解引擎"""

from __future__ import annotations
import json
import logging
import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any


logger = logging.getLogger(__name__)

from ..models.schemas import (
    DecisionDomain,
    Decision,
    DecisionType,
    InfoDimension,
    CollectionPoint,
    Field,
    Source,
    SourceType,
    CollectionType,
    DataType,
    FieldValidationRules,
    UiSpec,
)


class LLMClient(ABC):
    """Abstract LLM client interface"""

    @abstractmethod
    async def chat(self, system_prompt: str, user_message: str, **kwargs) -> str:
        ...


class RealLLMClient(LLMClient):
    """Real LLM client using OpenAI SDK with DeepSeek API (or any OpenAI-compatible endpoint)."""

    def __init__(self) -> None:
        from app.config import settings

        if not settings.is_configured():
            raise RuntimeError(
                "LLM not configured: set LLM_API_KEY and LLM_MODEL in .env"
            )

        try:
            from openai import AsyncOpenAI
        except ImportError:
            raise RuntimeError(
                "openai package not installed; run: pip install openai>=1.30.0"
            )

        self._client = AsyncOpenAI(
            api_key=settings.llm_api_key,
            base_url=settings.base_url,
            timeout=settings.llm_timeout,
            max_retries=2,
        )
        self._model = settings.llm_model
        self._temperature = settings.llm_temperature

    async def chat(self, system_prompt: str, user_message: str, **kwargs: Any) -> str:
        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                temperature=kwargs.get("temperature", self._temperature),
            )
            content = response.choices[0].message.content
            if content is None:
                return ""
            return content.strip()
        except Exception as exc:
            logger.error("LLM chat call failed: %s", exc)
            raise


class MockLLMClient(LLMClient):
    """Mock LLM client for development - returns structured supplier admission data"""

    async def chat(self, system_prompt: str, user_message: str, **kwargs) -> str:
        if "意图" in system_prompt or "intent" in system_prompt.lower():
            return json.dumps({
                "domain_name": "供应商准入管理",
                "business_context": "企业需要对新供应商进行准入评估，决定是否允许其进入合格供应商名录",
                "decision_purpose": "基于多维度信息自动判断供应商是否满足准入标准",
                "key_terms": ["供应商准入", "白名单", "资质审核", "风险评估"],
                "confidence": 0.85,
                "follow_up_questions": [
                    "当前准入流程涉及几个审批层级？",
                    "评估标准是固定规则还是需要专家判断？",
                ],
            }, ensure_ascii=False)

        if "5W1H" in system_prompt or "维度" in system_prompt:
            # 判断是首次展开还是增量展开（检查 existing_dimensions 是否为空）
            try:
                user_data = json.loads(user_message)
                existing = user_data.get("existing_dimensions", [])
            except json.JSONDecodeError:
                existing = []

            if existing:
                # 增量展开：沿用已有维度，适度深化
                return json.dumps({
                    "dimensions": existing,
                    "missing_dimensions": ["When - 时效要求", "Where - 系统来源"],
                    "overall_completeness": 0.72,
                    "new_dimensions": [],
                    "deepened_dimensions": [],
                }, ensure_ascii=False)

            # 首次展开
            return json.dumps({
                "dimensions": [
                    {
                        "name": "Who - 供应商主体",
                        "description": "识别供应商基本信息和主体资质",
                        "questions": ["供应商是制造商还是贸易商？", "是否有集团关联企业？"],
                        "source_type": "ERP",
                        "completeness_score": 0.8,
                        "fields": [
                            {"name": "供应商名称", "data_type": "string", "source": "ERP_VENDOR_TABLE", "required": True},
                            {"name": "统一社会信用代码", "data_type": "string", "source": "ERP_VENDOR_TABLE", "required": True},
                            {"name": "注册资金", "data_type": "number", "source": "EXTERNAL_API", "required": True},
                        ],
                    },
                    {
                        "name": "What - 准入标准",
                        "description": "定义供应商需要满足的准入条件和评估维度",
                        "questions": ["准入的主要评估维度有哪些？", "是否有行业特殊要求？"],
                        "source_type": "MANUAL",
                        "completeness_score": 0.6,
                        "fields": [
                            {"name": "资质证书类型", "data_type": "string", "source": "MANUAL_INPUT", "required": True},
                            {"name": "最低注册资金", "data_type": "number", "source": "MANUAL_INPUT", "required": False},
                            {"name": "行业准入许可证", "data_type": "string", "source": "MANUAL_INPUT", "required": True},
                        ],
                    },
                    {
                        "name": "Why - 风险评估",
                        "description": "评估供应商带来的潜在风险",
                        "questions": ["是否有历史合作纠纷？", "外部征信是否有异常记录？"],
                        "source_type": "AI",
                        "completeness_score": 0.5,
                        "fields": [
                            {"name": "征信评分", "data_type": "number", "source": "EXTERNAL_API", "required": True},
                            {"name": "历史违约记录", "data_type": "string", "source": "ERP_HISTORY", "required": False},
                        ],
                    },
                ],
                "missing_dimensions": ["When", "Where", "How", "Decision"],
                "overall_completeness": 0.63,
                "new_dimensions": ["Who - 供应商主体", "What - 准入标准", "Why - 风险评估"],
                "deepened_dimensions": [],
            }, ensure_ascii=False)

        return json.dumps({"status": "ok", "message": "Mock response"}, ensure_ascii=False)


class DecompEngine:
    """5W1H+D 需求拆解引擎"""

    DIMENSIONS = ["Who", "What", "When", "Where", "Why", "How", "Decision"]

    def __init__(self, llm_client: LLMClient | None = None, prompts_dir: Path | None = None):
        if llm_client is not None:
            self.llm = llm_client
        else:
            try:
                self.llm = RealLLMClient()
                logger.info("RealLLMClient initialized with model=%s", self.llm._model)
            except Exception as exc:
                logger.warning("RealLLMClient unavailable (%s); falling back to MockLLMClient", exc)
                self.llm = MockLLMClient()
        self.prompts_dir = prompts_dir or Path(__file__).parent.parent / "prompts"

    def _load_prompt(self, name: str) -> str:
        path = self.prompts_dir / f"{name}.md"
        if path.exists():
            return path.read_text(encoding="utf-8")
        return ""

    async def understand_intent(self, user_message: str, history: list[dict] | None = None) -> dict:
        """阶段1：意图理解"""
        prompt = self._load_prompt("intent_understanding")
        context = ""
        if history:
            for msg in history[-6:]:
                context += f"{msg.get('role', 'user')}: {msg.get('content', '')}\n"
            context += f"user: {user_message}"
        else:
            context = user_message

        response = await self.llm.chat(system_prompt=prompt, user_message=context)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {"raw_response": response, "confidence": 0.0}

    async def expand_dimensions(
        self,
        intent: dict,
        existing_dimensions: list | None = None,
        conversation_summary: str = "",
    ) -> dict:
        """阶段2：5W1H+D 维度展开（支持增量）

        Args:
            intent: 意图理解结果
            existing_dimensions: 已有的维度列表（首次展开传空列表或 None）
            conversation_summary: 历史对话摘要（用于增量追问避免重复）
        """
        prompt = self._load_prompt("dimension_expansion")

        input_data = {
            "domain_name": intent.get("domain_name", ""),
            "business_context": intent.get("business_context", ""),
            "decision_purpose": intent.get("decision_purpose", ""),
            "key_terms": intent.get("key_terms", []),
            "existing_dimensions": existing_dimensions or [],
            "missing_dimensions": intent.get("missing_dimensions", []),
            "user_supplement": intent.get("user_supplement", ""),
            "conversation_summary": conversation_summary or "",
        }

        user_msg = json.dumps(input_data, ensure_ascii=False)
        response = await self.llm.chat(system_prompt=prompt, user_message=user_msg)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {"raw_response": response}

    async def build_requirement_tree(
        self, intent: dict, dimensions_data: dict
    ) -> tuple[DecisionDomain, list[Decision], list[InfoDimension], list[CollectionPoint], list[Field], list[Source]]:
        """基于意图和维度数据，构建完整的需求树"""
        now = datetime.now().isoformat()

        # 创建决策域
        domain = DecisionDomain(
            id=str(uuid.uuid4()),
            name=intent.get("domain_name", "未命名决策域"),
            business_context=intent.get("business_context", ""),
            owner="",
            status="draft",
            version="1.0.0",
            created_at=now,
            updated_at=now,
        )

        decisions: list[Decision] = []
        info_dims: list[InfoDimension] = []
        collection_points: list[CollectionPoint] = []
        fields: list[Field] = []
        sources: list[Source] = []

        # 为每个维度创建决策和信息维度
        dim_list = dimensions_data.get("dimensions", [])
        for i, dim in enumerate(dim_list):
            dim_name = dim.get("name", f"维度_{i}")
            dim_source_type = dim.get("source_type", "MANUAL")

            # 创建决策节点
            decision = Decision(
                id=str(uuid.uuid4()),
                domain_id=domain.id,
                name=f"{dim_name}决策",
                decision_type=DecisionType.SEMI,
                trigger_condition="",
                output_type="approval",
                created_at=now,
                updated_at=now,
            )
            decisions.append(decision)

            # 创建信息维度
            info_dim = InfoDimension(
                id=str(uuid.uuid4()),
                decision_id=decision.id,
                name=dim_name,
                description=dim.get("description", ""),
                completeness_score=dim.get("completeness_score", 0.5),
                source_type=SourceType(dim_source_type),
                created_at=now,
                updated_at=now,
            )
            info_dims.append(info_dim)

            # 创建采集点
            cp = CollectionPoint(
                id=str(uuid.uuid4()),
                dimension_id=info_dim.id,
                name=f"{dim_name}采集",
                collection_type=CollectionType.FORM,
                ui_spec=UiSpec(widget="form", label=dim_name),
                created_at=now,
            )
            collection_points.append(cp)

            # 创建字段和来源
            for f_data in dim.get("fields", []):
                source_type_map = {
                    "ERP": SourceType.ERP_FIELD,
                    "EXTERNAL_API": SourceType.EXTERNAL_API,
                    "MANUAL_INPUT": SourceType.MANUAL_INPUT,
                    "AI": SourceType.AI_INFERENCE,
                }
                src_type = source_type_map.get(f_data.get("source", ""), SourceType.MANUAL_INPUT)

                source = Source(
                    id=str(uuid.uuid4()),
                    type=src_type,
                    config={"reference": f_data.get("source", "")},
                    sla={"availability": 0.99},
                )
                sources.append(source)

                dtype_map = {"string": DataType.STRING, "number": DataType.NUMBER, "boolean": DataType.BOOLEAN}
                field = Field(
                    id=str(uuid.uuid4()),
                    collection_point_id=cp.id,
                    name=f_data.get("name", ""),
                    data_type=dtype_map.get(f_data.get("data_type", "string"), DataType.STRING),
                    validation_rules=FieldValidationRules(required=f_data.get("required", False)),
                    erp_mapping=f_data.get("source", "") if src_type == SourceType.ERP_FIELD else None,
                    source_id=source.id,
                    created_at=now,
                )
                fields.append(field)

        return domain, decisions, info_dims, collection_points, fields, sources
