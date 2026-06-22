"""InfoLoom Backend - FastAPI Main App"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import dialog, requirement, closure

app = FastAPI(
    title="InfoLoom - 需求拆解工具",
    description="基于5W1H+D框架的企业级需求拆解与闭环检测工具",
    version="0.1.0",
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
    return {"name": "InfoLoom", "version": "0.1.0", "status": "running"}


@app.get("/health")
async def health():
    return {"status": "ok"}
