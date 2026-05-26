from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import init_db
from logging_config import setup_logging
from routers import conversations, documents, messages, models
from routers.settings import router as settings_router
from services.app_settings import get_app_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    await init_db()
    get_app_settings()
    yield


app = FastAPI(
    title="LLM Branch",
    description="Chat IA avec branches et multi-providers",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(models.router)
app.include_router(conversations.router)
app.include_router(messages.router)
app.include_router(documents.router)
app.include_router(settings_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
