"""Requirement Router - 需求 CRUD 接口"""

from __future__ import annotations
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import PlainTextResponse, JSONResponse

from ..models.schemas import (
    DecisionDomain,
    Decision,
    InfoDimension,
    CollectionPoint,
    Field,
    Source,
    Relation,
)
from ..services.requirement_store import (
    save_decision_domain,
    get_decision_domain,
    list_decision_domains,
    save_decision,
    get_decision,
    list_decisions,
    save_info_dimension,
    get_info_dimension,
    list_info_dimensions,
    save_collection_point,
    get_collection_point,
    list_collection_points,
    save_field,
    get_field,
    list_fields,
    save_source,
    get_source,
    list_sources,
    save_relation,
    list_relations,
)
from ..services.doc_generator import generate_document, ExportFormat

router = APIRouter(prefix="/api/requirements", tags=["requirements"])


# --- DecisionDomain ---
@router.post("/domains", response_model=DecisionDomain)
async def create_domain(domain: DecisionDomain):
    save_decision_domain(domain)
    return domain


@router.get("/domains", response_model=list[DecisionDomain])
async def get_domains():
    return list_decision_domains()


@router.get("/domains/{domain_id}", response_model=DecisionDomain)
async def get_domain(domain_id: str):
    result = get_decision_domain(domain_id)
    if not result:
        raise HTTPException(404, "Domain not found")
    return result


# --- Decision ---
@router.post("/decisions", response_model=Decision)
async def create_decision(decision: Decision):
    save_decision(decision)
    return decision


@router.get("/decisions", response_model=list[Decision])
async def get_decisions(domain_id: str | None = None):
    return list_decisions(domain_id)


@router.get("/decisions/{decision_id}", response_model=Decision)
async def get_decision_by_id(decision_id: str):
    result = get_decision(decision_id)
    if not result:
        raise HTTPException(404, "Decision not found")
    return result


# --- InfoDimension ---
@router.post("/dimensions", response_model=InfoDimension)
async def create_dimension(dimension: InfoDimension):
    save_info_dimension(dimension)
    return dimension


@router.get("/dimensions", response_model=list[InfoDimension])
async def get_dimensions(decision_id: str | None = None):
    return list_info_dimensions(decision_id)


# --- CollectionPoint ---
@router.post("/collection-points", response_model=CollectionPoint)
async def create_collection_point(cp: CollectionPoint):
    save_collection_point(cp)
    return cp


@router.get("/collection-points", response_model=list[CollectionPoint])
async def get_collection_points(dimension_id: str | None = None):
    return list_collection_points(dimension_id)


# --- Field ---
@router.post("/fields", response_model=Field)
async def create_field(field: Field):
    save_field(field)
    return field


@router.get("/fields", response_model=list[Field])
async def get_fields(collection_point_id: str | None = None):
    return list_fields(collection_point_id)


# --- Source ---
@router.post("/sources", response_model=Source)
async def create_source(source: Source):
    save_source(source)
    return source


@router.get("/sources", response_model=list[Source])
async def get_sources():
    return list_sources()


# --- Relation ---
@router.post("/relations", response_model=Relation)
async def create_relation(relation: Relation):
    save_relation(relation)
    return relation


@router.get("/relations", response_model=list[Relation])
async def get_relations():
    return list_relations()


# --- Export ---
@router.get("/{requirement_id}/export")
async def export_requirement(
    requirement_id: str,
    format: ExportFormat = Query(ExportFormat.MARKDOWN, description="导出格式")
):
    """导出需求文档为指定格式"""
    # 获取需求数据
    domain = get_decision_domain(requirement_id)
    if not domain:
        raise HTTPException(404, "Requirement not found")
    
    # 构造 generate_document 所需的参数
    # 注意：这里需要根据实际数据结构进行调整
    intent = {
        "domain_name": getattr(domain, 'name', str(domain)),
        "business_context": getattr(domain, 'business_context', ''),
        "decision_purpose": getattr(domain, 'decision_purpose', ''),
        "key_terms": getattr(domain, 'key_terms', [])
    }
    
    # 获取关联的 dimensions
    dimensions_list = list_info_dimensions(requirement_id)
    dimensions = {
        "dimensions": [dim.dict() if hasattr(dim, 'dict') else vars(dim) for dim in dimensions_list]
    }
    
    # 获取闭环检测结果（这里需要从 closure 服务获取）
    closure = {
        "flags": [],
        "completeness_score": 0,
        "checked_at": ""
    }
    
    # 生成文档
    content = generate_document(intent, dimensions, closure, format=format)
    
    # 根据格式返回响应
    if format == ExportFormat.JSON:
        import json
        return JSONResponse(content=json.loads(content), media_type="application/json")
    else:
        return PlainTextResponse(content=content, media_type="text/plain")
