from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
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


@app.get("/demo/broken-ui", response_class=HTMLResponse, include_in_schema=False)
def demo_broken_ui():
    return """
    <!DOCTYPE html>
    <html>
    <head><title>Staging Release v2.4 — Broken UI Test</title></head>
    <body style="font-family: sans-serif; padding: 32px; background: #f8fafc;">
      <h1>Staging Checkout Portal (v2.4 Regression)</h1>
      <p>Testing broken asset rendering and layout overflow detection:</p>
      <div style="display: flex; gap: 24px; margin-top: 20px;">
        <img src="https://example.com" width="240" height="160" alt="Missing Banner" />
        <img src="https://example.com" width="240" height="160" alt="Missing Badge" />
      </div>
      <div style="width: 1600px; background: #fee2e2; padding: 16px; margin-top: 24px;">
        Wide overflowing container triggering horizontal viewport clipping alert.
      </div>
    </body>
    </html>
    """
