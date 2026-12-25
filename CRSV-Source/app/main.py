"""Local teacher console. Never expose this single-operator service through a proxy."""

import os
import secrets
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.integration.api import router as integration_router
from app.verification.api import router

DASH = Path(__file__).parent / "dashboard"
app = FastAPI(title="CRSV · PS12", docs_url=None, redoc_url=None)


@app.middleware("http")
async def local_only(request: Request, call_next):
    # Require a local peer AND a loopback Host. Never trust proxy headers here.
    local = {"127.0.0.1", "localhost", "::1"}
    origin = request.headers.get("origin")
    if (
        not request.client
        or request.client.host not in local
        or request.url.hostname not in local
        or (origin and origin != str(request.base_url).rstrip("/"))
        or request.headers.get("sec-fetch-site") == "cross-site"
    ):
        return JSONResponse({"detail": "Use the local console."}, 403)
    if request.method not in {"GET", "HEAD"}:
        token = os.getenv("CRSV_TEACHER_TOKEN", "")
        sent = request.headers.get("x-teacher-token", "")
        if len(token) < 16 or not secrets.compare_digest(sent.encode(), token.encode()):
            return JSONResponse({"detail": "Enter the operator code from your terminal."}, 401)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; base-uri 'none'; object-src 'none'; frame-ancestors 'none'; "
        "form-action 'self'; img-src 'self' data:"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(DASH / "index.html")


app.mount("/assets", StaticFiles(directory=DASH), name="assets")
app.include_router(router)
app.include_router(integration_router)
