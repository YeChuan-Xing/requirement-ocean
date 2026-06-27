# Phase 1: PostgreSQL Session Persistence - 完成报告

**时间**: 2026-06-23

## 变更概要

### 目标
将 InfoLoom 后端从纯内存/JSON文件存储迁移到 PostgreSQL，MVP 阶段优先处理**会话持久化**（让 Server 重启后能恢复会话）。

### 设计决策
- **领域实体**（DecisionDomain, Decision, InfoDimension 等）→ 保持 JSON 文件存储（PRD 明确 MVP 阶段这样做）
- **会话状态**（DialogState）→ PostgreSQL 持久化
- 同步 SQLAlchemy（psycopg2-binary）而非异步 —— MVP 够用，单次查询 <5ms
- 遵循 `from __future__ import annotations` 风格，兼容 Python 3.10

### 变更文件

| 文件 | 变更类型 | 说明 |
|------|----------|------|
| `backend/requirements.txt` | 更新 | 新增 sqlalchemy[asyncio]>=2.0.30, psycopg2-binary>=2.9.0 |
| `backend/app/database/__init__.py` | **新建** | SQLAlchemy 引擎、SessionLocal、db_session 上下文管理器、init_db/close_db 生命周期 |
| `backend/app/database/models.py` | **新建** | 所有 ORM 模型：SessionModel, DecisionDomainModel, DecisionModel, InfoDimensionModel, CollectionPointModel, FieldModel, SourceModel, RelationModel, ClosureCheckModel |
| `backend/app/config.py` | 编辑 | 新增 `database_url` 字段（默认 `postgresql://postgres:xiyanchuan@localhost:5432/infoloom`）|
| `backend/app/main.py` | 编辑 | 新增 FastAPI `lifespan`，启动时 init_db() 建表，关闭时 close_db() 释放连接池。版本号 v0.1.0 → v0.2.0 |
| `backend/app/services/requirement_store.py` | 编辑 | 从 git 恢复原始 JSON 文件版本，追加 5 个 PostgreSQL 会话函数（save_session, load_session, list_sessions_db, delete_session, count_sessions）|
| `backend/app/services/dialog_engine.py` | 编辑 | 新增 `save_session(state.to_dict())` 调用，每次 process_message 后自动持久化。新增 logging。 |
| `backend/app/routers/dialog.py` | 编辑 | 新增 `GET /api/dialog/sessions` 端点 |

### 新增/变更数据库表

PostgreSQL `infoloom` 库，所有表通过 `Base.metadata.create_all()` 自动创建（幂等）：

- `sessions` — 会话持久化（session_id PK, stage, history JSON, intent_data JSON, dimensions_data JSON, closure_result JSON, domain_id, timestamps）
- `decision_domains`, `decisions`, `info_dimensions`, `collection_points`, `fields`, `sources`, `relations`, `closure_checks` — 预留表（当前未使用，领域实体仍存 JSON 文件）

### 数据库连接配置

`.env`:
```
DATABASE_URL=postgresql://postgres:xiyanchuan@localhost:5432/infoloom
```

池配置：pool_size=5, max_overflow=10, pool_pre_ping=True, pool_recycle=3600

### 测试结果

- ✅ PostgreSQL 连接正常（密码 xiyanchuan）
- ✅ 8 张表创建成功（`create_all` 幂等）
- ✅ 意图理解 → 维度展开 → 闭环检测 → 文档生成 全链路
- ✅ 每次 process_message 后会话自动持久化（history 完整存储）
- ✅ `GET /api/dialog/sessions` 返回所有持久化会话列表
- ✅ `load_session()` 可恢复会话状态
- ✅ 后端 v0.2.0 正常启动（listen :8000）

### 已知问题

- PowerShell 管道显示中文乱码，但实际 HTTP 响应内容正确（不影响前端）

### 启动方式

```powershell
$ENV:PYTHONPATH = 'D:\workspace\requirement-ocean\backend'
cd D:\workspace\requirement-ocean\backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
