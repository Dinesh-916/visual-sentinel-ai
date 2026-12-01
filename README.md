# visual-sentinel-ai
# VisualSentinel AI — Autonomous Visual QA & Release Sentinel

Built for the **Infriqa: Design. Build. Operate. Challenge** (Track: *AI-Powered SaaS & Developer Tools*).

## Problem Statement
Modern engineering teams deploy daily, yet UI regressions, broken images, layout overflows, and stalled renders still slip into production because code-only tests miss visual bugs, while running multimodal LLMs on every build is too expensive and slow.

## Solution Architecture (Design)
1. **API & Live Voice Gateway (`gateway_api/`):** FastAPI server exposing `/api/v1/scans`, `/api/v1/voice/command` (live browser mic + Whisper STT), `/health`, and `/metrics`.
2. **Live Vision & Classic ML Worker (`vision_ml_worker/`):** Celery + Redis background worker running **Playwright** headless Chromium to capture live frames, **OpenCV** to detect broken images/blank renders/horizontal overflow with bounding boxes, and **Scikit-learn (`IsolationForest`)** to score drift against historical release baselines.
3. **Stateful Multi-Agent Engine (`agents/`):** **LangGraph** workflow invoked *only* when the Classic ML Gate flags an anomaly (`score >= 0.65`), correlating visual defects and DOM snapshots with historical fixes to output CSS/JS patches.
4. **Live & Historical Storage (`storage/`):** **PostgreSQL + `pgvector`** storing scan telemetry, annotated frames, and historical baseline metrics.

## Operate & FinOps Optimization
- **ML-Gated LLM Routing:** Healthy builds are verified locally by OpenCV + `IsolationForest` without calling an LLM, cutting inference token spend by **75%+** on routine builds.
- **Security Guardrails (`agents/guardrails.py`):** Blocks SSRF against localhost/private IP ranges and sanitizes/truncates HTML context to enforce strict token budgets.

## Quick Start (Local Docker)
```bash
cp .env.example .env
# Add your OPENAI_API_KEY in .env
docker compose up --build
```
Open `http://localhost:8000` for the Live Vision & Voice Dashboard, or `http://localhost:8000/docs` for Swagger API docs.
