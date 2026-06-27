"""Pydantic models aligned with schemas/requirement-v1.json."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated, Any, Optional

from pydantic import BaseModel, Field as PydanticField, field_validator


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class DecisionType(str, Enum):
    AUTO = "auto"
    SEMI = "semi"
    MANUAL = "manual"


class DecisionCategory(str, Enum):
    """V1: 决策的领域类别（决策做什么）"""
    APPROVAL = "approval"
    SELECTION = "selection"
    ASSIGNMENT = "assignment"
    STATUS_ASSESSMENT = "status_assessment"
    EXCEPTION_HANDLING = "exception_handling"


class DomainStatus(str, Enum):
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    ARCHIVED = "archived"


class SourceType(str, Enum):
    ERP = "ERP"
    MANUAL = "MANUAL"
    API = "API"
    AI = "AI"
    ERP_FIELD = "ERP_FIELD"
    EXTERNAL_API = "EXTERNAL_API"
    MANUAL_INPUT = "MANUAL_INPUT"
    AI_INFERENCE = "AI_INFERENCE"


class CollectionType(str, Enum):
    FORM = "form"
    API = "api"
    IOT = "iot"
    COMPUTE = "compute"


class DataType(str, Enum):
    STRING = "string"
    NUMBER = "number"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    ENUM = "enum"
    OBJECT = "object"
    ARRAY = "array"


class HttpMethod(str, Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"


class RelationType(str, Enum):
    DEPENDS_ON = "depends_on"
    CONFLICTS_WITH = "conflicts_with"
    REFINES = "refines"
    REUSES = "reuses"
    DERIVES_FROM = "derives_from"


class EntityType(str, Enum):
    DECISION_DOMAIN = "DecisionDomain"
    DECISION = "Decision"
    INFO_DIMENSION = "InfoDimension"
    COLLECTION_POINT = "CollectionPoint"
    FIELD = "Field"
    SOURCE = "Source"


class ClosureFlagCode(str, Enum):
    DECISION_WITHOUT_INFO = "DECISION_WITHOUT_INFO"
    INFO_WITHOUT_SOURCE = "INFO_WITHOUT_SOURCE"
    ACTION_WITHOUT_DECISION = "ACTION_WITHOUT_DECISION"
    FEEDBACK_LOOP_BREAK = "FEEDBACK_LOOP_BREAK"
    ORPHAN_INFO = "ORPHAN_INFO"
    DEPENDENCY_INCOMPLETE = "DEPENDENCY_INCOMPLETE"
    TRIGGER_CONDITION_MISSING = "TRIGGER_CONDITION_MISSING"


# ---------------------------------------------------------------------------
# Shared datetime parser
# ---------------------------------------------------------------------------


def _parse_datetime(v: Any) -> datetime | None:
    if isinstance(v, datetime):
        return v
    if isinstance(v, str):
        try:
            return datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


# ---------------------------------------------------------------------------
# Field  (smallest unit — equivalent to Sub-task)
# ---------------------------------------------------------------------------


class FieldValidationRules(BaseModel):
    """Validation rules for a field. Aliased as FieldValidationRules for compat."""
    required: bool = False
    min_length: int | None = None
    max_length: int | None = None
    min_value: float | None = None
    max_value: float | None = None
    pattern: str | None = None
    enum_values: list[str] | None = None


# Backward-compatible alias
ValidationRules = FieldValidationRules


class Field(BaseModel):
    id: str
    collection_point_id: str
    name: str
    data_type: DataType
    validation_rules: FieldValidationRules | None = None
    erp_mapping: str | None = None
    source_id: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("created_at", "updated_at", mode="before")
    @classmethod
    def _dt(cls, v: Any) -> datetime | None:
        return _parse_datetime(v)


# ---------------------------------------------------------------------------
# CollectionPoint  (equivalent to Task)
# ---------------------------------------------------------------------------


class UiSpec(BaseModel):
    widget: str | None = None
    label: str | None = None
    form_name: str | None = None
    fields: list[str] = PydanticField(default_factory=list)
    layout: str | None = None


class ApiSpec(BaseModel):
    endpoint: str | None = None
    method: HttpMethod | None = None
    auth_type: str | None = None


class CollectionPoint(BaseModel):
    id: str
    dimension_id: str
    name: str
    collection_type: CollectionType
    ui_spec: UiSpec | None = None
    api_spec: ApiSpec | None = None
    fields: list[Field] = PydanticField(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("created_at", "updated_at", mode="before")
    @classmethod
    def _dt(cls, v: Any) -> datetime | None:
        return _parse_datetime(v)


# ---------------------------------------------------------------------------
# InfoDimension  (equivalent to Story)
# ---------------------------------------------------------------------------


class InfoDimension(BaseModel):
    id: str
    decision_id: str
    name: str
    completeness_score: Annotated[float, PydanticField(ge=0, le=1)] = 0.0
    source_type: SourceType
    description: str | None = None
    collection_points: list[CollectionPoint] = PydanticField(default_factory=list)
    gaps: list[str] = PydanticField(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("created_at", "updated_at", mode="before")
    @classmethod
    def _dt(cls, v: Any) -> datetime | None:
        return _parse_datetime(v)


# ---------------------------------------------------------------------------
# Decision  (equivalent to Feature)
# ---------------------------------------------------------------------------


class Decision(BaseModel):
    id: str
    domain_id: str
    name: str
    # MVP: execution automation level (auto / semi / manual)
    decision_type: DecisionType
    # MVP: natural-language trigger condition
    trigger_condition: str
    output_type: str | None = None
    # V1: domain category of the decision
    decision_category: DecisionCategory = DecisionCategory.APPROVAL
    # V1: dependency graph {from_decision_id: prerequisite_status}
    dependency_graph: dict[str, str] = PydanticField(default_factory=dict)
    # V1: confidence threshold (0.0-1.0) for auto-approval
    confidence_threshold: Annotated[float, PydanticField(ge=0, le=1)] = 0.8
    # V1: fallback action when confidence < threshold
    fallback_action: str = ""
    # V1: stakeholders involved in the decision
    stakeholders: list[str] = PydanticField(default_factory=list)
    info_dimensions: list[InfoDimension] = PydanticField(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("created_at", "updated_at", mode="before")
    @classmethod
    def _dt(cls, v: Any) -> datetime | None:
        return _parse_datetime(v)


# ---------------------------------------------------------------------------
# DecisionDomain  (equivalent to Epic)
# ---------------------------------------------------------------------------


class DecisionDomain(BaseModel):
    id: str
    name: str
    business_context: str
    owner: str | None = None
    status: DomainStatus = DomainStatus.DRAFT
    version: str = "1.0"
    decisions: list[Decision] = PydanticField(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("version")
    @classmethod
    def _version(cls, v: str) -> str:
        import re

        if not re.match(r"^\d+\.\d+(\.\d+)?$", v):
            raise ValueError(f"Invalid semantic version: {v}")
        return v

    @field_validator("created_at", "updated_at", mode="before")
    @classmethod
    def _dt(cls, v: Any) -> datetime | None:
        return _parse_datetime(v)


# ---------------------------------------------------------------------------
# Source
# ---------------------------------------------------------------------------


class SourceConfig(BaseModel):
    endpoint: str | None = None
    auth_method: str | None = None
    headers: dict[str, Any] | None = None
    mapping: dict[str, Any] | None = None
    reference: str | None = None


class SourceSla(BaseModel):
    response_time_ms: int | None = None
    availability: float | None = None
    refresh_interval: str | None = None


class Source(BaseModel):
    id: str
    name: str = ""
    type: SourceType
    config: SourceConfig | None = None
    sla: SourceSla | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("created_at", "updated_at", mode="before")
    @classmethod
    def _dt(cls, v: Any) -> datetime | None:
        return _parse_datetime(v)


# ---------------------------------------------------------------------------
# Relation
# ---------------------------------------------------------------------------


class Relation(BaseModel):
    id: str
    from_id: str
    from_type: EntityType
    to_id: str
    to_type: EntityType
    relation_type: RelationType
    metadata: dict[str, Any] | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("created_at", "updated_at", mode="before")
    @classmethod
    def _dt(cls, v: Any) -> datetime | None:
        return _parse_datetime(v)


# ---------------------------------------------------------------------------
# ClosureCheck  (result of completeness checking)
# ---------------------------------------------------------------------------


class ClosureFlag(BaseModel):
    code: ClosureFlagCode
    message: str
    affected_entities: list[str] = PydanticField(default_factory=list)


class ClosureCheck(BaseModel):
    decision_id: str
    completeness_score: Annotated[float, PydanticField(ge=0, le=1)]
    flags: list[ClosureFlag] = PydanticField(default_factory=list)
    passed: bool
    checked_at: datetime | None = None

    @field_validator("checked_at", mode="before")
    @classmethod
    def _dt(cls, v: Any) -> datetime | None:
        return _parse_datetime(v)

    def to_dict(self) -> dict:
        return self.model_dump(mode="json")


# ---------------------------------------------------------------------------
# Root document envelope
# ---------------------------------------------------------------------------


class RequirementDocument(BaseModel):
    version: str = "1.0.0"
    DecisionDomain: Optional[DecisionDomain] = None
    Decision: Optional[Decision] = None
    InfoDimension: Optional[InfoDimension] = None
    CollectionPoint: Optional[CollectionPoint] = None
    Field: Optional[Field] = None
    Source: Optional[Source] = None
    Relation: Optional[Relation] = None
    ClosureCheck: Optional[ClosureCheck] = None