from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Dict

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import PROJECT_ROOT, settings
from app.engine.portfolio_db import build_copilot_universe, execute_safe_sql
from app.models import NLQueryRequest, RawSQLRequest
from app.services.nl2sql_service import translate_nl_to_sql, verify_access_code
from app.store import get_quota, hash_client, init_db, record_usage
from evals.run_evals import run_eval_suite

FRONTEND_DIR = PROJECT_ROOT / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(title="Portfolio Co-Pilot (NL-to-Quant Engine)", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response: Response = await call_next(request)
    response.headers["X-Data-Retention"] = "zero"
    response.headers["X-SQL-Sandbox"] = "read-only"
    return response


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "service": "portfolio-copilot-nl-quant"}


@app.get("/api/universe")
def get_universe() -> Dict[str, Any]:
    uni = build_copilot_universe()
    uni["evals"] = run_eval_suite()
    return uni


@app.post("/api/sql")
def run_sql(req: RawSQLRequest) -> Dict[str, Any]:
    res = execute_safe_sql(req.sql)
    if not res["allowed"]:
        raise HTTPException(status_code=400, detail=res["blocked_reason"])
    return res


@app.post("/api/query")
def run_nl_query(req: NLQueryRequest, request: Request) -> Dict[str, Any]:
    if not verify_access_code(req.access_code):
        raise HTTPException(status_code=403, detail="Invalid access code.")

    client_ip = request.client.host if request.client else "unknown"
    ua = request.headers.get("user-agent", "unknown")
    c_hash = hash_client(client_ip, ua)
    quota = get_quota(c_hash)
    if quota["user_remaining"] <= 0:
        raise HTTPException(status_code=429, detail="Per-user query limit reached (2 queries max).")
    if quota["global_remaining"] <= 0:
        raise HTTPException(status_code=429, detail="Daily global query cap reached (20/day).")

    sql = translate_nl_to_sql(req.question)
    res = execute_safe_sql(sql)
    record_usage(c_hash)
    return {
        "question": req.question,
        "execution": res,
        "quota": get_quota(c_hash),
    }


if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
