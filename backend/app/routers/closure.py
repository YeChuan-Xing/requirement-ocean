"""Closure Router - 闭环检测接口"""

from __future__ import annotations
from fastapi import APIRouter, HTTPException

from ..services.closure_detector import run_closure_check, check_all_decisions
from ..services.requirement_store import get_closure_check

router = APIRouter(prefix="/api/closure", tags=["closure"])


@router.post("/check/{decision_id}")
async def check_closure(decision_id: str):
    result = run_closure_check(decision_id)
    if not result:
        raise HTTPException(404, "Decision not found")
    return result.model_dump()


@router.get("/result/{decision_id}")
async def get_closure_result(decision_id: str):
    result = get_closure_check(decision_id)
    if not result:
        raise HTTPException(404, "No closure check result found")
    return result.model_dump()


@router.post("/check-all")
async def check_all():
    results = check_all_decisions()
    return {"results": [r.model_dump() for r in results], "count": len(results)}
