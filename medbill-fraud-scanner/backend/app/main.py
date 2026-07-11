from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import analyze, upload

app = FastAPI(
    title="MedBill Guard API",
    description="OCR + AI + real pricing-database analysis of medical bills for anomaly flagging.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router)
app.include_router(analyze.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok"}
