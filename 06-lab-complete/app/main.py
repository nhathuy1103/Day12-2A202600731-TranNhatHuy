"""Production-ready FastAPI agent for the Day 12 final project."""
import json
import logging
import os
import socket
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

from app.auth import verify_api_key
from app.config import settings
from app.cost_guard import check_budget, record_usage
from app.rate_limiter import check_rate_limit
from app.storage import append_history, get_history, redis_available, storage_backend
from utils.mock_llm import ask as llm_ask


logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format='{"ts":"%(asctime)s","level":"%(levelname)s","message":"%(message)s"}',
)
logger = logging.getLogger(__name__)

START_TIME = time.time()
_is_ready = False
_request_count = 0
_error_count = 0
INSTANCE_ID = os.getenv("INSTANCE_ID", socket.gethostname())


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global _is_ready
    logger.info(json.dumps({"event": "startup", "storage": storage_backend()}))
    _is_ready = True
    yield
    _is_ready = False
    logger.info(json.dumps({"event": "graceful_shutdown"}))


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)


@app.middleware("http")
async def request_middleware(request: Request, call_next):
    global _request_count, _error_count
    started = time.time()
    _request_count += 1
    try:
        response: Response = await call_next(request)
    except Exception:
        _error_count += 1
        raise
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    logger.info(json.dumps({
        "event": "request",
        "method": request.method,
        "path": request.url.path,
        "status": response.status_code,
        "duration_ms": round((time.time() - started) * 1000, 1),
    }))
    return response


class AskRequest(BaseModel):
    user_id: str = Field(default="default-user", min_length=1, max_length=100)
    question: str = Field(..., min_length=1, max_length=2000)


class AskResponse(BaseModel):
    user_id: str
    question: str
    answer: str
    history_count: int
    storage: str
    served_by: str
    timestamp: str


@app.get("/")
def root():
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
    }


@app.post("/ask", response_model=AskResponse)
def ask_agent(body: AskRequest, _api_key: str = Depends(verify_api_key)):
    check_rate_limit(body.user_id)
    check_budget(body.user_id, settings.estimated_request_cost_usd)

    append_history(body.user_id, "user", body.question)
    answer = llm_ask(body.question)
    history = append_history(body.user_id, "assistant", answer)
    record_usage(body.user_id, settings.estimated_request_cost_usd)

    return AskResponse(
        user_id=body.user_id,
        question=body.question,
        answer=answer,
        history_count=len(history),
        storage=storage_backend(),
        served_by=INSTANCE_ID,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@app.get("/history/{user_id}")
def history(user_id: str, _api_key: str = Depends(verify_api_key)):
    return {"user_id": user_id, "messages": get_history(user_id)}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "uptime_seconds": round(time.time() - START_TIME, 1),
        "requests": _request_count,
        "errors": _error_count,
        "instance_id": INSTANCE_ID,
    }


@app.get("/ready")
def ready():
    if not _is_ready:
        raise HTTPException(status_code=503, detail="Application is starting or stopping")
    if settings.require_redis and not redis_available():
        raise HTTPException(status_code=503, detail="Redis is unavailable")
    return {"ready": True, "storage": storage_backend(), "instance_id": INSTANCE_ID}


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        timeout_graceful_shutdown=30,
    )
