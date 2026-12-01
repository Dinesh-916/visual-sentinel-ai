from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from storage.database import init_db, SessionLocal
from storage.seed_baselines import seed_initial_baselines
from gateway_api.routes import health, scans, voice, metrics


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_initial_baselines(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="VisualSentinel AI — Autonomous Visual QA & Release Sentinel",
    description="Multimodal Live Vision + Live Voice + Classic ML Gate + LangGraph Agent on Infriqa Cloud.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(scans.router)
app.include_router(voice.router)
app.include_router(metrics.router)


@app.get("/", include_in_schema=False)
def serve_dashboard():
    index_path = Path("frontend/index.html")
    if index_path.exists():
        return FileResponse(index_path)
    return {"message": "VisualSentinel AI API is running. Visit /docs for Swagger UI."}
