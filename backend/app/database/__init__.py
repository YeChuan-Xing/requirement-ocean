"""InfoLoom 数据库配置（SQLAlchemy + asyncpg）

DATABASE_URL 从 config.settings 读取，优先使用环境变量，
.env 中的配置兜底。

Usage:
    from app.database import SessionLocal, engine, get_db
    from app.database import init_db, close_db

    # 在 FastAPI lifespan 中调用 init_db/close_db
    # 在路由 / 服务中通过 sessionmaker 获取 sync session
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

logger = logging.getLogger(__name__)

# ── 同步引擎（MVP 够用，阻塞~5ms 无感） ──────────────────────────────

engine: Engine = create_engine(
    settings.database_url,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,          # 每次取连接前检查是否有效
    pool_recycle=3600,           # 1 小时回收一次
    echo=False,                  # 生产环境关闭 SQL 日志
)


@event.listens_for(engine, "connect")
def _set_encoding(dbapi_connection, connection_record):
    """连接建立后设置 UTF-8 编码"""
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("SET client_encoding TO 'UTF8'")
        cursor.close()
    except Exception:
        pass


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI Depends 用法：一条请求一个 session，用完自动关闭。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def db_session() -> Generator[Session, None, None]:
    """服务层手动管理 session 的上下文管理器。"""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


# ── 生命周期管理 ──────────────────────────────────────────────────

def init_db() -> None:
    """建表（幂等 —— CREATE TABLE IF NOT EXISTS）。"""
    from app.database.models import Base  # noqa: F401  —— 确保所有 model 注册

    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created (if not existed).")


def close_db() -> None:
    """关闭连接池。"""
    engine.dispose()
    logger.info("Database engine disposed.")
