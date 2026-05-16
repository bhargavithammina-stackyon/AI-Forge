from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.dataframe_agent import router as dataframe_agent_router
from app.api.research import router as research_router
from app.api.research_mcp import router as research_mcp_router
from app.api.sql_assistant import router as sql_assistant_router
from app.api.tictactoe import router as tictactoe_router
from app.api import mcp
from app.core.config import settings
from app.db.bootstrap import ensure_auth_tables
from app.db.session import close_pool

app = FastAPI(title="Stackyon Mail - AI Email Assistant", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.on_event("startup")
async def startup_init() -> None:
    await ensure_auth_tables()


@app.on_event("shutdown")
async def shutdown_cleanup() -> None:
    await close_pool()

app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(sql_assistant_router)
app.include_router(dataframe_agent_router)
app.include_router(research_router)
app.include_router(research_mcp_router)
app.include_router(tictactoe_router)
app.include_router(mcp.router)
