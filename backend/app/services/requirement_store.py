"""JSON file storage service for requirements.

All entities are stored as individual JSON files inside data/requirements/<entity_type>/.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from app.models.schemas import (
    CollectionPoint,
    Decision,
    DecisionDomain,
    Field,
    InfoDimension,
    Relation,
    RequirementDocument,
    Source,
)

from app.models.schemas import ClosureCheck

_ROOT = Path(__file__).parent.parent.parent.parent / "data" / "requirements"


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------------------
# DecisionDomain
# ---------------------------------------------------------------------------

def create_domain(domain: DecisionDomain) -> DecisionDomain:
    path = _ROOT / "decision_domains" / f"{domain.id}.json"
    _save_json(path, domain.model_dump(mode="json"))
    return domain


def get_domain(domain_id: str) -> DecisionDomain:
    path = _ROOT / "decision_domains" / f"{domain_id}.json"
    return DecisionDomain(**_load_json(path))


def list_domains() -> list[DecisionDomain]:
    d = _ROOT / "decision_domains"
    if not d.exists():
        return []
    return [DecisionDomain(**_load_json(p)) for p in d.glob("*.json")]


def update_domain(domain: DecisionDomain) -> DecisionDomain:
    if not (_ROOT / "decision_domains" / f"{domain.id}.json").exists():
        raise FileNotFoundError(f"Domain not found: {domain.id}")
    return create_domain(domain)


def delete_domain(domain_id: str) -> None:
    path = _ROOT / "decision_domains" / f"{domain_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Domain not found: {domain_id}")
    path.unlink()


# Aliases used by dialog_engine and routers
def save_decision_domain(domain: DecisionDomain) -> DecisionDomain:
    return create_domain(domain)


def get_decision_domain(domain_id: str) -> DecisionDomain | None:
    try:
        return get_domain(domain_id)
    except FileNotFoundError:
        return None


def list_decision_domains() -> list[DecisionDomain]:
    return list_domains()


# ---------------------------------------------------------------------------
# Decision
# ---------------------------------------------------------------------------

def create_decision(decision: Decision) -> Decision:
    path = _ROOT / "decisions" / f"{decision.id}.json"
    _save_json(path, decision.model_dump(mode="json"))
    return decision


def _get_decision(decision_id: str) -> Decision:
    path = _ROOT / "decisions" / f"{decision_id}.json"
    return Decision(**_load_json(path))


def get_decision(decision_id: str) -> Decision | None:
    try:
        return _get_decision(decision_id)
    except FileNotFoundError:
        return None


def list_decisions(domain_id: str | None = None) -> list[Decision]:
    d = _ROOT / "decisions"
    if not d.exists():
        return []
    decisions = [Decision(**_load_json(p)) for p in d.glob("*.json")]
    if domain_id is not None:
        decisions = [dec for dec in decisions if dec.domain_id == domain_id]
    return decisions


def update_decision(decision: Decision) -> Decision:
    if not (_ROOT / "decisions" / f"{decision.id}.json").exists():
        raise FileNotFoundError(f"Decision not found: {decision.id}")
    return create_decision(decision)


def delete_decision(decision_id: str) -> None:
    path = _ROOT / "decisions" / f"{decision_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Decision not found: {decision_id}")
    path.unlink()


# Alias
def save_decision(decision: Decision) -> Decision:
    return create_decision(decision)


# ---------------------------------------------------------------------------
# InfoDimension
# ---------------------------------------------------------------------------

def create_info_dimension(dimension: InfoDimension) -> InfoDimension:
    path = _ROOT / "info_dimensions" / f"{dimension.id}.json"
    _save_json(path, dimension.model_dump(mode="json"))
    return dimension


def get_info_dimension(dimension_id: str) -> InfoDimension:
    path = _ROOT / "info_dimensions" / f"{dimension_id}.json"
    return InfoDimension(**_load_json(path))


def list_info_dimensions(decision_id: str | None = None) -> list[InfoDimension]:
    d = _ROOT / "info_dimensions"
    if not d.exists():
        return []
    dims = [InfoDimension(**_load_json(p)) for p in d.glob("*.json")]
    if decision_id is not None:
        dims = [dim for dim in dims if dim.decision_id == decision_id]
    return dims


def update_info_dimension(dimension: InfoDimension) -> InfoDimension:
    if not (_ROOT / "info_dimensions" / f"{dimension.id}.json").exists():
        raise FileNotFoundError(f"InfoDimension not found: {dimension.id}")
    return create_info_dimension(dimension)


def delete_info_dimension(dimension_id: str) -> None:
    path = _ROOT / "info_dimensions" / f"{dimension_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"InfoDimension not found: {dimension_id}")
    path.unlink()


# Alias
def save_info_dimension(dimension: InfoDimension) -> InfoDimension:
    return create_info_dimension(dimension)


# ---------------------------------------------------------------------------
# CollectionPoint
# ---------------------------------------------------------------------------

def create_collection_point(cp: CollectionPoint) -> CollectionPoint:
    path = _ROOT / "collection_points" / f"{cp.id}.json"
    _save_json(path, cp.model_dump(mode="json"))
    return cp


def get_collection_point(cp_id: str) -> CollectionPoint:
    path = _ROOT / "collection_points" / f"{cp_id}.json"
    return CollectionPoint(**_load_json(path))


def list_collection_points(dimension_id: str | None = None) -> list[CollectionPoint]:
    d = _ROOT / "collection_points"
    if not d.exists():
        return []
    cps = [CollectionPoint(**_load_json(p)) for p in d.glob("*.json")]
    if dimension_id is not None:
        cps = [c for c in cps if c.dimension_id == dimension_id]
    return cps


def update_collection_point(cp: CollectionPoint) -> CollectionPoint:
    if not (_ROOT / "collection_points" / f"{cp.id}.json").exists():
        raise FileNotFoundError(f"CollectionPoint not found: {cp.id}")
    return create_collection_point(cp)


def delete_collection_point(cp_id: str) -> None:
    path = _ROOT / "collection_points" / f"{cp_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"CollectionPoint not found: {cp_id}")
    path.unlink()


# Alias
def save_collection_point(cp: CollectionPoint) -> CollectionPoint:
    return create_collection_point(cp)


# ---------------------------------------------------------------------------
# Field
# ---------------------------------------------------------------------------

def create_field(field: Field) -> Field:
    path = _ROOT / "fields" / f"{field.id}.json"
    _save_json(path, field.model_dump(mode="json"))
    return field


def get_field(field_id: str) -> Field:
    path = _ROOT / "fields" / f"{field_id}.json"
    return Field(**_load_json(path))


def list_fields(collection_point_id: str | None = None) -> list[Field]:
    d = _ROOT / "fields"
    if not d.exists():
        return []
    fields = [Field(**_load_json(p)) for p in d.glob("*.json")]
    if collection_point_id is not None:
        fields = [f for f in fields if f.collection_point_id == collection_point_id]
    return fields


def update_field(field: Field) -> Field:
    if not (_ROOT / "fields" / f"{field.id}.json").exists():
        raise FileNotFoundError(f"Field not found: {field.id}")
    return create_field(field)


def delete_field(field_id: str) -> None:
    path = _ROOT / "fields" / f"{field_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Field not found: {field_id}")
    path.unlink()


# Alias
def save_field(field: Field) -> Field:
    return create_field(field)


# ---------------------------------------------------------------------------
# Source
# ---------------------------------------------------------------------------

def create_source(source: Source) -> Source:
    path = _ROOT / "sources" / f"{source.id}.json"
    _save_json(path, source.model_dump(mode="json"))
    return source


def get_source(source_id: str) -> Source:
    path = _ROOT / "sources" / f"{source_id}.json"
    return Source(**_load_json(path))


def list_sources() -> list[Source]:
    d = _ROOT / "sources"
    if not d.exists():
        return []
    return [Source(**_load_json(p)) for p in d.glob("*.json")]


def update_source(source: Source) -> Source:
    if not (_ROOT / "sources" / f"{source.id}.json").exists():
        raise FileNotFoundError(f"Source not found: {source.id}")
    return create_source(source)


def delete_source(source_id: str) -> None:
    path = _ROOT / "sources" / f"{source_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Source not found: {source_id}")
    path.unlink()


# Alias
def save_source(source: Source) -> Source:
    return create_source(source)


# ---------------------------------------------------------------------------
# Relation
# ---------------------------------------------------------------------------

def create_relation(relation: Relation) -> Relation:
    path = _ROOT / "relations" / f"{relation.id}.json"
    _save_json(path, relation.model_dump(mode="json"))
    return relation


def get_relation(relation_id: str) -> Relation:
    path = _ROOT / "relations" / f"{relation_id}.json"
    return Relation(**_load_json(path))


def list_relations(
    from_id: str | None = None,
    to_id: str | None = None,
) -> list[Relation]:
    d = _ROOT / "relations"
    if not d.exists():
        return []
    relations = [Relation(**_load_json(p)) for p in d.glob("*.json")]
    if from_id is not None:
        relations = [r for r in relations if r.from_id == from_id]
    if to_id is not None:
        relations = [r for r in relations if r.to_id == to_id]
    return relations


def update_relation(relation: Relation) -> Relation:
    if not (_ROOT / "relations" / f"{relation.id}.json").exists():
        raise FileNotFoundError(f"Relation not found: {relation.id}")
    return create_relation(relation)


def delete_relation(relation_id: str) -> None:
    path = _ROOT / "relations" / f"{relation_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Relation not found: {relation_id}")
    path.unlink()


# Alias
def save_relation(relation: Relation) -> Relation:
    return create_relation(relation)


# ---------------------------------------------------------------------------
# ClosureCheck
# ---------------------------------------------------------------------------

def save_closure_check(check: ClosureCheck) -> ClosureCheck:
    path = _ROOT / "decisions" / check.decision_id / "closure_check.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    _save_json(path, check.model_dump(mode="json"))
    return check


def get_closure_check(decision_id: str) -> ClosureCheck | None:
    path = _ROOT / "decisions" / decision_id / "closure_check.json"
    if not path.exists():
        return None
    return ClosureCheck(**_load_json(path))


def list_all_relations() -> list[Relation]:
    return list_relations()


# ---------------------------------------------------------------------------
# PostgreSQL Session persistence (added in Phase 1)
# ---------------------------------------------------------------------------

def save_session(state_dict: dict) -> None:
    """Persist session state to PostgreSQL (survives server restart)."""
    from app.database import db_session
    from app.database.models import SessionModel

    with db_session() as db:
        orm = db.get(SessionModel, state_dict["session_id"])
        if orm:
            orm.stage = state_dict.get("stage", "intent_understanding")
            orm.history = state_dict.get("history", [])
            orm.intent_data = state_dict.get("intent_data", {})
            orm.dimensions_data = state_dict.get("dimensions_data", {})
            orm.closure_result = state_dict.get("closure_result", {})
            orm.domain_id = state_dict.get("domain_id", "")
        else:
            orm = SessionModel(
                session_id=state_dict["session_id"],
                stage=state_dict.get("stage", "intent_understanding"),
                history=state_dict.get("history", []),
                intent_data=state_dict.get("intent_data", {}),
                dimensions_data=state_dict.get("dimensions_data", {}),
                closure_result=state_dict.get("closure_result", {}),
                domain_id=state_dict.get("domain_id", ""),
            )
            db.add(orm)


def load_session(session_id: str) -> dict | None:
    """Load session state from PostgreSQL."""
    from app.database import db_session
    from app.database.models import SessionModel

    with db_session() as db:
        orm = db.get(SessionModel, session_id)
        if not orm:
            return None
        return {
            "session_id": orm.session_id,
            "stage": orm.stage,
            "history": orm.history or [],
            "intent_data": orm.intent_data or {},
            "dimensions_data": orm.dimensions_data or {},
            "closure_result": orm.closure_result or {},
            "domain_id": orm.domain_id or "",
            "created_at": orm.created_at.isoformat() if orm.created_at else "",
            "updated_at": orm.updated_at.isoformat() if orm.updated_at else "",
        }


def list_sessions_db(limit: int = 20) -> list[dict]:
    """List recent sessions from PostgreSQL (for session list UI)."""
    from app.database import db_session
    from app.database.models import SessionModel

    with db_session() as db:
        orms = (
            db.query(SessionModel)
            .order_by(SessionModel.updated_at.desc())
            .limit(limit)
            .all()
        )
        return [o.to_dict() for o in orms]


def delete_session(session_id: str) -> None:
    from app.database import db_session
    from app.database.models import SessionModel

    with db_session() as db:
        orm = db.get(SessionModel, session_id)
        if orm:
            db.delete(orm)


def count_sessions() -> int:
    from sqlalchemy import func
    from app.database import db_session
    from app.database.models import SessionModel

    with db_session() as db:
        return db.query(func.count(SessionModel.session_id)).scalar() or 0