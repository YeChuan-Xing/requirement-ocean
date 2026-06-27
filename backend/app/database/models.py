"""InfoLoom —— SQLAlchemy ORM 数据模型

对应 PRD 6.1 实体关系：

    DecisionDomain (1) ──contains── (N) Decision
    Decision (1) ──depends_on── (N) InfoDimension
    InfoDimension (1) ──collected_by── (N) CollectionPoint
    CollectionPoint (1) ──has── (N) Field
    Field (N) ──sourced_from── (1) Source

附加：Session（会话持久化）、ClosureCheck（闭环检测结果）、Relation（通用关系）
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, JSON, String, Text
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


# ── DecisionDomain ──────────────────────────────────────────────

class DecisionDomainModel(Base):
    __tablename__ = "decision_domains"

    id = Column(String(64), primary_key=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    decisions = relationship("DecisionModel", back_populates="domain", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else "",
            "updated_at": self.updated_at.isoformat() if self.updated_at else "",
        }


# ── Decision ────────────────────────────────────────────────────

class DecisionModel(Base):
    __tablename__ = "decisions"

    id = Column(String(64), primary_key=True)
    title = Column(String(200), nullable=False)
    domain_id = Column(String(64), ForeignKey("decision_domains.id", ondelete="CASCADE"), nullable=False)
    description = Column(Text, default="")
    decision_type = Column(String(50), default="")
    intent_data = Column(JSON, default=dict)
    dimensions_data = Column(JSON, default=dict)
    closure_result = Column(JSON, default=dict)
    status = Column(String(20), default="draft")  # draft | closed | completed
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    domain = relationship("DecisionDomainModel", back_populates="decisions")
    info_dimensions = relationship("InfoDimensionModel", back_populates="decision", cascade="all, delete-orphan")
    closure_checks = relationship("ClosureCheckModel", back_populates="decision", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "domain_id": self.domain_id,
            "description": self.description,
            "decision_type": self.decision_type,
            "intent_data": self.intent_data or {},
            "dimensions_data": self.dimensions_data or {},
            "closure_result": self.closure_result or {},
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else "",
            "updated_at": self.updated_at.isoformat() if self.updated_at else "",
        }


# ── InfoDimension ───────────────────────────────────────────────

class InfoDimensionModel(Base):
    __tablename__ = "info_dimensions"

    id = Column(String(64), primary_key=True)
    name = Column(String(200), nullable=False)
    decision_id = Column(String(64), ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False)
    code = Column(String(20), default="")         # Who / What / Where / Why / When / How / Decision
    description = Column(Text, default="")
    questions = Column(JSON, default=list)
    source_type = Column(String(20), default="MANUAL")
    completeness_score = Column(Float, default=0.0)
    fields = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    decision = relationship("DecisionModel", back_populates="info_dimensions")
    collection_points = relationship("CollectionPointModel", back_populates="dimension", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "decision_id": self.decision_id,
            "code": self.code,
            "description": self.description,
            "questions": self.questions or [],
            "source_type": self.source_type,
            "completeness_score": self.completeness_score,
            "fields": self.fields or [],
            "created_at": self.created_at.isoformat() if self.created_at else "",
        }


# ── CollectionPoint ─────────────────────────────────────────────

class CollectionPointModel(Base):
    __tablename__ = "collection_points"

    id = Column(String(64), primary_key=True)
    name = Column(String(200), nullable=False)
    dimension_id = Column(String(64), ForeignKey("info_dimensions.id", ondelete="CASCADE"), nullable=False)
    description = Column(Text, default="")
    collector_type = Column(String(20), default="MANUAL")  # MANUAL | API | AI | ERP
    config = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    dimension = relationship("InfoDimensionModel", back_populates="collection_points")
    fields = relationship("FieldModel", back_populates="collection_point", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "dimension_id": self.dimension_id,
            "description": self.description,
            "collector_type": self.collector_type,
            "config": self.config or {},
            "created_at": self.created_at.isoformat() if self.created_at else "",
        }


# ── Field ───────────────────────────────────────────────────────

class FieldModel(Base):
    __tablename__ = "fields"

    id = Column(String(64), primary_key=True)
    name = Column(String(200), nullable=False)
    collection_point_id = Column(String(64), ForeignKey("collection_points.id", ondelete="CASCADE"), nullable=False)
    data_type = Column(String(20), default="string")
    required = Column(Boolean, default=False)
    source = Column(String(20), default="MANUAL_INPUT")
    description = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    collection_point = relationship("CollectionPointModel", back_populates="fields")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "collection_point_id": self.collection_point_id,
            "data_type": self.data_type,
            "required": self.required,
            "source": self.source,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else "",
        }


# ── Source ──────────────────────────────────────────────────────

class SourceModel(Base):
    __tablename__ = "sources"

    id = Column(String(64), primary_key=True)
    name = Column(String(200), nullable=False)
    source_type = Column(String(20), default="MANUAL")  # MANUAL | API | ERP | AI | EXTERNAL
    config = Column(JSON, default=dict)
    description = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "source_type": self.source_type,
            "config": self.config or {},
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else "",
        }


# ── Relation ────────────────────────────────────────────────────

class RelationModel(Base):
    __tablename__ = "relations"

    id = Column(String(64), primary_key=True)
    from_id = Column(String(64), nullable=False)
    from_type = Column(String(50), nullable=False)
    to_id = Column(String(64), nullable=False)
    to_type = Column(String(50), nullable=False)
    relation_type = Column(String(50), default="depends_on")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "from_id": self.from_id,
            "from_type": self.from_type,
            "to_id": self.to_id,
            "to_type": self.to_type,
            "relation_type": self.relation_type,
            "created_at": self.created_at.isoformat() if self.created_at else "",
        }


# ── Session ─────────────────────────────────────────────────────

class SessionModel(Base):
    __tablename__ = "sessions"

    session_id = Column(String(64), primary_key=True)
    stage = Column(String(50), default="intent_understanding", nullable=False)
    history = Column(JSON, default=list)
    intent_data = Column(JSON, default=dict)
    dimensions_data = Column(JSON, default=dict)
    closure_result = Column(JSON, default=dict)
    domain_id = Column(String(64), default="")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "session_id": self.session_id,
            "stage": self.stage,
            "history": self.history or [],
            "intent_data": self.intent_data or {},
            "dimensions_data": self.dimensions_data or {},
            "closure_result": self.closure_result or {},
            "domain_id": self.domain_id,
            "created_at": self.created_at.isoformat() if self.created_at else "",
            "updated_at": self.updated_at.isoformat() if self.updated_at else "",
        }


# ── ClosureCheck ────────────────────────────────────────────────

class ClosureCheckModel(Base):
    __tablename__ = "closure_checks"

    id = Column(String(64), primary_key=True)
    decision_id = Column(String(64), ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False)
    completeness_score = Column(Float, default=0.0)
    flags = Column(JSON, default=list)
    suggestions = Column(JSON, default=list)
    notifications = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    decision = relationship("DecisionModel", back_populates="closure_checks")

    def to_dict(self):
        return {
            "id": self.id,
            "decision_id": self.decision_id,
            "completeness_score": self.completeness_score,
            "flags": self.flags or [],
            "suggestions": self.suggestions or [],
            "notifications": self.notifications or [],
            "created_at": self.created_at.isoformat() if self.created_at else "",
            "updated_at": self.updated_at.isoformat() if self.updated_at else "",
        }
