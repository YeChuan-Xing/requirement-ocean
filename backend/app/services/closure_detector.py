"""Closure detection V1.

Implements the 5 flag types, completeness scoring (threshold 0.85),
and question generation for each flag.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.models.schemas import (
    ClosureCheck,
    ClosureFlag,
    ClosureFlagCode,
    CollectionPoint,
    Decision,
    InfoDimension,
    Relation,
    Source,
)
from app.models.decision_graph import DecisionGraph

# ---------------------------------------------------------------------------
# Completeness threshold
# ---------------------------------------------------------------------------

COMPLETENESS_THRESHOLD = 0.85


# ---------------------------------------------------------------------------
# Question templates per flag code
# ---------------------------------------------------------------------------

_QUESTION_TEMPLATES: dict[ClosureFlagCode, str] = {
    ClosureFlagCode.DECISION_WITHOUT_INFO: (
        "What information dimensions does this decision depend on? "
        "Please specify the data needed to make the decision reliably."
    ),
    ClosureFlagCode.INFO_WITHOUT_SOURCE: (
        "Where does the information for '{dimension}' come from? "
        "Please specify a source (ERP field, external API, manual input, or AI inference)."
    ),
    ClosureFlagCode.ACTION_WITHOUT_DECISION: (
        "What decision does the collection action '{action}' support? "
        "Please trace it back to the parent decision."
    ),
    ClosureFlagCode.FEEDBACK_LOOP_BREAK: (
        "How does the output of decision '{decision}' feed back into the system? "
        "Please specify the feedback loop to ensure the decision remains valid over time."
    ),
    ClosureFlagCode.ORPHAN_INFO: (
        "The information dimension '{dimension}' is not referenced by any decision. "
        "Should it be removed, or does it need to be connected to a decision?"
    ),
    ClosureFlagCode.DEPENDENCY_INCOMPLETE: (
        "Decision '{decision}' has incomplete dependency prerequisites. "
        "The following prerequisite decisions are missing or not yet completed: {missing}. "
        "Please define or complete them first."
    ),
    ClosureFlagCode.TRIGGER_CONDITION_MISSING: (
        "Decision '{decision}' has no clear trigger condition. "
        "Please specify when this decision should be triggered "
        "(e.g., 'when supplier score >= 80')."
    ),
}


# ---------------------------------------------------------------------------
# Internal flag result
# ---------------------------------------------------------------------------

@dataclass
class FlagResult:
    code: ClosureFlagCode
    message: str
    affected_entities: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Flag detection helpers
# ---------------------------------------------------------------------------

def _check_decision_without_info(
    decision: Decision,
    dimensions: list[InfoDimension],
) -> FlagResult | None:
    """DECISION_WITHOUT_INFO: Decision has no info_dimensions at all."""
    if not decision.info_dimensions and not dimensions:
        return FlagResult(
            code=ClosureFlagCode.DECISION_WITHOUT_INFO,
            message=f"Decision '{decision.name}' ({decision.id}) has no information dimensions defined.",
            affected_entities=[decision.id],
        )
    return None


def _check_info_without_source(
    dimension: InfoDimension,
    collection_points: list[CollectionPoint],
    sources: dict[str, Source],
) -> FlagResult | None:
    """INFO_WITHOUT_SOURCE: InfoDimension has no collection points, or fields lack a source."""
    affected: list[str] = []
    for cp in collection_points:
        for fld in cp.fields:
            if not fld.source_id:
                affected.append(fld.name)

    if not collection_points or affected:
        return FlagResult(
            code=ClosureFlagCode.INFO_WITHOUT_SOURCE,
            message=(
                f"InfoDimension '{dimension.name}' ({dimension.id}) "
                f"has fields without a data source: {affected}"
                if affected
                else f"InfoDimension '{dimension.name}' has no collection points defined."
            ),
            affected_entities=[dimension.id] + affected[:3],
        )
    return None


def _check_action_without_decision(
    decision: Decision,
    all_decisions: dict[str, Decision],
) -> FlagResult | None:
    """ACTION_WITHOUT_DECISION: A decision references a non-existent parent decision."""
    # domain_id should reference a DecisionDomain — only flag if it looks like a Decision ID
    if decision.domain_id in all_decisions and decision.domain_id != decision.id:
        return FlagResult(
            code=ClosureFlagCode.ACTION_WITHOUT_DECISION,
            message=(
                f"Decision '{decision.name}' references a non-existent parent decision "
                f"'{decision.domain_id}'."
            ),
            affected_entities=[decision.id, decision.domain_id],
        )
    return None


def _check_feedback_loop_break(
    decision: Decision,
    relations: list[Relation],
    all_decisions: dict[str, Decision],
) -> FlagResult | None:
    """FEEDBACK_LOOP_BREAK: Decision has no outgoing relations indicating outcome tracking."""
    outgoing = [r for r in relations if r.from_id == decision.id]
    if not outgoing:
        return FlagResult(
            code=ClosureFlagCode.FEEDBACK_LOOP_BREAK,
            message=(
                f"Decision '{decision.name}' ({decision.id}) has no outgoing relations. "
                "Consider adding a feedback loop or conflict relation to track decision outcomes."
            ),
            affected_entities=[decision.id],
        )
    return None


def _check_orphan_info(
    dimension: InfoDimension,
    relations: list[Relation],
) -> FlagResult | None:
    """ORPHAN_INFO: InfoDimension is not the target of any 'depends_on' relation."""
    referenced = {r.to_id for r in relations if r.relation_type.value == "depends_on"}
    if dimension.id not in referenced:
        return FlagResult(
            code=ClosureFlagCode.ORPHAN_INFO,
            message=(
                f"InfoDimension '{dimension.name}' ({dimension.id}) is not referenced "
                "by any decision via a 'depends_on' relation."
            ),
            affected_entities=[dimension.id],
        )
    return None


def _check_dependency_incomplete(
    decision: Decision,
    all_decisions: dict[str, Decision],
) -> FlagResult | None:
    """DEPENDENCY_INCOMPLETE (Rule 6):
    检查当前决策的所有前置依赖是否已定义（在图中有对应决策节点）。
    """
    dep_ids = list(decision.dependency_graph.keys())
    if not dep_ids:
        return None

    missing: list[str] = []
    for dep_id in dep_ids:
        if dep_id not in all_decisions:
            missing.append(dep_id)

    if missing:
        return FlagResult(
            code=ClosureFlagCode.DEPENDENCY_INCOMPLETE,
            message=(
                f"Decision '{decision.name}' ({decision.id}) has missing dependency "
                f"prerequisites: {missing}. These decisions are not defined in the system."
            ),
            affected_entities=[decision.id] + missing,
        )
    return None


def _check_trigger_condition_missing(
    decision: Decision,
) -> FlagResult | None:
    """TRIGGER_CONDITION_MISSING (Rule 7):
    每个决策应有明确的触发条件描述。
    空字符串或仅空白视为缺失。
    """
    if not decision.trigger_condition or not decision.trigger_condition.strip():
        return FlagResult(
            code=ClosureFlagCode.TRIGGER_CONDITION_MISSING,
            message=(
                f"Decision '{decision.name}' ({decision.id}) has no trigger condition. "
                "Define when this decision should be triggered (e.g., 'on supplier registration')."
            ),
            affected_entities=[decision.id],
        )
    return None


# ---------------------------------------------------------------------------
# Completeness scoring
# ---------------------------------------------------------------------------

def _score_dimension(dimension: InfoDimension) -> float:
    """Score a single InfoDimension from 0.0 to 1.0."""
    score = 0.0

    # Base: has a name and source_type
    score += 0.1

    # Has collection points
    if dimension.collection_points:
        score += 0.3
        total_fields = sum(len(cp.fields) for cp in dimension.collection_points)
        if total_fields > 0:
            score += 0.2
            sourced_fields = sum(
                1 for cp in dimension.collection_points
                for fld in cp.fields if fld.source_id
            )
            score += 0.3 * (sourced_fields / total_fields)
    else:
        # Penalise based on declared gaps
        score += 0.1 * max(0.0, 1.0 - len(dimension.gaps) * 0.1)

    # Blend with model's own completeness_score if present
    if dimension.completeness_score > 0:
        score = 0.5 * score + 0.5 * dimension.completeness_score

    return min(1.0, score)


def score_decision(decision: Decision) -> float:
    """Overall completeness score for a decision (0.0 to 1.0)."""
    if not decision.info_dimensions:
        return 0.0

    dim_scores = [_score_dimension(d) for d in decision.info_dimensions]
    return sum(dim_scores) / len(dim_scores) if dim_scores else 0.0


# ---------------------------------------------------------------------------
# Main closure check
# ---------------------------------------------------------------------------

def detect_closure(
    decision: Decision,
    dimensions: list[InfoDimension],
    collection_points: list[CollectionPoint],
    relations: list[Relation],
    sources: dict[str, Source],
    all_decisions: dict[str, Decision] | None = None,
) -> ClosureCheck:
    """
    Run a full closure check on a decision.

    Args:
        decision: The decision to check.
        dimensions: All InfoDimensions for this decision.
        collection_points: All CollectionPoints for all dimensions.
        relations: All relations in the system.
        sources: Map of source_id -> Source.
        all_decisions: Map of decision_id -> Decision for cross-reference.
    """
    flags: list[ClosureFlag] = []
    all_decisions = all_decisions or {}

    # 1. DECISION_WITHOUT_INFO
    flag = _check_decision_without_info(decision, dimensions)
    if flag:
        flags.append(ClosureFlag(
            code=flag.code, message=flag.message, affected_entities=flag.affected_entities
        ))

    # 2. Per-dimension: INFO_WITHOUT_SOURCE
    dim_cps: dict[str, list[CollectionPoint]] = {}
    for cp in collection_points:
        dim_cps.setdefault(cp.dimension_id, []).append(cp)

    for dim in dimensions:
        cps = dim_cps.get(dim.id, [])
        flag = _check_info_without_source(dim, cps, sources)
        if flag:
            flags.append(ClosureFlag(
                code=flag.code, message=flag.message, affected_entities=flag.affected_entities
            ))

    # 3. ACTION_WITHOUT_DECISION
    flag = _check_action_without_decision(decision, all_decisions)
    if flag:
        flags.append(ClosureFlag(
            code=flag.code, message=flag.message, affected_entities=flag.affected_entities
        ))

    # 4. FEEDBACK_LOOP_BREAK
    dec_relations = [r for r in relations if r.from_id == decision.id]
    flag = _check_feedback_loop_break(decision, dec_relations, all_decisions)
    if flag:
        flags.append(ClosureFlag(
            code=flag.code, message=flag.message, affected_entities=flag.affected_entities
        ))

    # 5. ORPHAN_INFO
    for dim in dimensions:
        flag = _check_orphan_info(dim, relations)
        if flag:
            flags.append(ClosureFlag(
                code=flag.code, message=flag.message, affected_entities=flag.affected_entities
            ))

    # 6. DEPENDENCY_INCOMPLETE — 决策依赖完整性
    dep_flag = _check_dependency_incomplete(decision, all_decisions)
    if dep_flag:
        flags.append(ClosureFlag(
            code=dep_flag.code, message=dep_flag.message, affected_entities=dep_flag.affected_entities
        ))

    # 7. TRIGGER_CONDITION_MISSING — 触发条件明确性
    trig_flag = _check_trigger_condition_missing(decision)
    if trig_flag:
        flags.append(ClosureFlag(
            code=trig_flag.code, message=trig_flag.message, affected_entities=trig_flag.affected_entities
        ))

    completeness_score = score_decision(decision)
    passed = completeness_score >= COMPLETENESS_THRESHOLD

    return ClosureCheck(
        decision_id=decision.id,
        completeness_score=round(completeness_score, 4),
        flags=flags,
        passed=passed,
        checked_at=datetime.now(timezone.utc),
    )


def generate_follow_up_questions(check: ClosureCheck) -> list[str]:
    """Generate human-readable questions to resolve each flag."""
    questions: list[str] = []
    for flag in check.flags:
        template = _QUESTION_TEMPLATES.get(flag.code, "")
        entity = flag.affected_entities[0] if flag.affected_entities else ""
        for placeholder in ("{dimension}", "{action}", "{decision}"):
            if placeholder in template:
                template = template.replace(placeholder, entity)
                break
        if template:
            questions.append(template)
    return questions


# ---------------------------------------------------------------------------
# Router-facing helpers
# ---------------------------------------------------------------------------

def run_closure_check(decision_id: str) -> ClosureCheck | None:
    """Run closure check for a decision by ID. Returns None if decision not found."""
    from app.services.requirement_store import (
        get_decision,
        list_info_dimensions,
        list_collection_points,
        list_relations,
        list_sources,
        list_decisions,
        save_closure_check as _save,
    )

    decision = get_decision(decision_id)
    if decision is None:
        return None

    dimensions = list_info_dimensions(decision_id=decision.id)
    # Collect all collection points across all dimensions of this decision
    cps = []
    for dim in dimensions:
        cps.extend(list_collection_points(dimension_id=dim.id))
    relations = list_relations()
    sources = {s.id: s for s in list_sources()}
    all_decisions = {d.id: d for d in list_decisions()}

    check = detect_closure(
        decision=decision,
        dimensions=dimensions,
        collection_points=cps,
        relations=relations,
        sources=sources,
        all_decisions=all_decisions,
    )
    _save(check)
    return check


def check_all_decisions() -> list[ClosureCheck]:
    """Run closure check on every decision in the store."""
    from app.services.requirement_store import (
        list_decisions,
        list_info_dimensions,
        list_collection_points,
        list_relations,
        list_sources,
        save_closure_check as _save,
    )

    results: list[ClosureCheck] = []
    for decision in list_decisions():
        dimensions = list_info_dimensions(decision_id=decision.id)
        cps = []
        for dim in dimensions:
            cps.extend(list_collection_points(dimension_id=dim.id))
        relations = list_relations()
        sources = {s.id: s for s in list_sources()}
        all_decisions = {d.id: d for d in list_decisions()}

        check = detect_closure(
            decision=decision,
            dimensions=dimensions,
            collection_points=cps,
            relations=relations,
            sources=sources,
            all_decisions=all_decisions,
        )
        _save(check)
        results.append(check)
    return results