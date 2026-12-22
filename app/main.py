from fastapi import FastAPI

from app.verification.api import router

app = FastAPI(title="PS12")
app.include_router(router)
