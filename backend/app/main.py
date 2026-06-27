"""InfoLoom Backend - FastAPI Main App"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import close_db, init_db
from .routers import closure, dialog, requirement


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动时建表，关闭时释放连接池。"""
    init_db()
    yield
    close_db()


app = FastAPI(
    title="InfoLoom - 需求拆解工具",
    description="基于5W1H+D框架的企业级需求拆解与闭环检测工具",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dialog.router)
app.include_router(requirement.router)
app.include_router(closure.router)


@app.get("/")
async def root():
    return {"name": "InfoLoom", "version": "0.2.0", "status": "running"}


@app.get("/health")
async def health():
    return {"status": "ok"}
