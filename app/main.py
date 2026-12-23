from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from app.integration.api import router as integration_router  # noqa: E402
from app.verification.api import router  # noqa: E402

app = FastAPI(title="PS12")
app.include_router(router)
app.include_router(integration_router)
