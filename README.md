# VisualSentinel AI — Autonomous Visual QA & Release Sentinel

> **Live Deployed App:** https://visual-sentinel-ai-dev.infriqa.ai  
> **GitHub Repository:** https://github.com/Dinesh-916/visual-sentinel-ai  
> **Hackathon Track:** AI-Powered SaaS & Developer Tools (*Infriqa: Design. Build. Operate. Challenge*)
                        VisualSentinel-AI-README.pdf
---

## 1. What Is VisualSentinel AI?
**VisualSentinel AI** is a cloud-native, multimodal Quality Assurance (QA) and release monitoring platform that watches live web applications the way a human engineer does—combining **Live Computer Vision**, **Hands-Free Voice Control**, **Classic Anomaly-Detection ML**, and a **Stateful LangGraph Agent**.

---

## 2. Why We Use It
Modern engineering teams ship code multiple times a day, yet traditional unit and API tests cannot see the rendered user interface. At the same time, running heavy multimodal LLMs on every staging build is too slow and expensive. VisualSentinel AI bridges this gap by using fast local Computer Vision and Machine Learning to verify healthy builds at zero LLM cost, invoking the AI reasoning agent only when a real visual or latency regression is detected.

---

## 3. Problem & Solution Overview
### The Problem
* **Visual Regressions Slip Into Production:** Broken image assets, collapsed/blank renders, and horizontal viewport overflows pass code-only CI checks and reach end users.
* **High FinOps & Token Waste:** Calling large multimodal LLMs on every single build wastes 70%+ of inference budget on routine, healthy deployments.
* **Slow Manual Triage:** Engineers spend valuable time reproducing UI bugs, inspecting DOM trees, and writing CSS/JS hotfixes.

### Our Solution
1. **Live Visual Inspection:** Renders target staging or production URLs in sandboxed headless Chromium and runs OpenCV computer vision checks to draw real-time bounding boxes around broken assets and layout defects.
2. **ML-Gated Cost Optimization:** Filters healthy releases locally using an `IsolationForest` anomaly scorer trained on historical load-time and DOM baselines, skipping LLM calls on clean builds.
3. **Automated Root-Cause & Patch Generation:** Triggers a LangGraph agent on flagged regressions (`ML Risk Score >= 0.65`) to correlate defects with historical patterns and output ready-to-apply CSS/JS patches.
4. **Hands-Free Voice Copilot:** Allows QA engineers and developers to trigger scans and hear live status reports using natural voice commands.

---

## 4. System Architecture (`Design — 25%`)

```mermaid
flowchart LR
    User[Developer / QA Browser] -->|HTTPS & Web Speech| API[FastAPI Gateway :8000]
    API -->|Enqueue / Async Task| Worker[Vision & ML Worker]
    Worker -->|Headless Chromium| Browser[Playwright Live Capture]
    Browser -->|PNG Frame + DOM| CV[OpenCV Defect Detector]
    CV -->|Metrics & Bounding Boxes| ML[IsolationForest ML Gate]
    ML -->|Score < 0.65: Skip LLM| DB[(PostgreSQL + pgvector)]
    ML -->|Score >= 0.65: Anomaly| Agent[LangGraph Root-Cause Agent]
    Agent -->|Historical Lookup| DB
    Agent -->|Diagnosis & CSS/JS Patch| DB
```

### Architecture Layers Explained
* **API & Live Voice Gateway (`gateway_api/`):** FastAPI service exposing `/api/v1/scans`, `/api/v1/voice/command` (Web Speech + Whisper STT), `/api/v1/metrics`, and `/health` probes.
* **Live Vision & Classic ML Worker (`vision_ml_worker/`):**
  * **Playwright Capture (`browser_stream.py`):** Launches sandboxed Chromium to record load latency, DOM node count, console errors, and live PNG screenshots.
  * **OpenCV Detector (`vision_detector.py`):** Identifies broken images (`BROKEN_IMG`), blank/stalled renders via Canny edge density, and right-edge horizontal overflow.
  * **Classic ML Gate (`regression_ml.py`):** `IsolationForest` model that scores telemetry drift against historical release baselines.
* **Stateful Multi-Agent Engine (`agents/`):** LangGraph workflow (`graph.py`) protected by DNS-resolved SSRF IP guardrails and HTML token caps (`guardrails.py`).
* **Live & Historical Persistence (`storage/`):** PostgreSQL + `pgvector` (with resilient SQLite fallback) storing scan history, annotated frames, and FinOps metrics.

Detailed architecture breakdown: [`docs/architecture.md`](docs/architecture.md)

---

## 5. How It Works (Step-by-Step Workflow)
1. **Trigger a Scan:** Enter any staging/live URL on the dashboard (or click a preset like `Broken Images Defect Demo`), or click **Speak Command** and say *"Scan https://example.com"*.
2. **Capture & Analyze:** Headless Chromium renders the page while OpenCV inspects the frame for missing images, blank screens, and layout clipping.
3. **ML Gate Evaluation:** The `IsolationForest` scorer compares load latency, DOM count, and defect count against historical baselines.
4. **Smart Agent Routing:**
   * **Healthy Build (`Score < 0.65`):** Marked `COMPLETED` immediately with `LLM AGENT: SKIPPED` (0 tokens spent).
   * **Regression Detected (`Score >= 0.65`):** Invokes the LangGraph agent to generate a root-cause diagnosis and CSS/JS fix patch.

---

## 6. Production Operations & FinOps Benchmarks (`Operate — 30%`)

| Metric | Before Optimization | After Optimization | Improvement |
| :--- | :--- | :--- | :--- |
| **LLM Calls per 10 Healthy Builds** | 10 calls | 0 calls | **100% token savings on healthy builds** |
| **Container Startup to `/health`** | ~11.4 seconds | **0.45 seconds** | **96% faster boot** |
| **Context Token Footprint per Anomaly** | ~4,200 tokens (raw DOM) | **~450 tokens** (sanitized snippet) | **89% context reduction** |

Full diagnostics and optimization report: [`docs/operations-report.md`](docs/operations-report.md)

---

## 7. Who Is This Best For?
* **Frontend & Full-Stack Developers:** Catch CSS overflows and broken asset links immediately after deploying preview builds.
* **QA & Release Engineers:** Automate visual smoke testing across staging URLs without maintaining brittle selector scripts.
* **DevOps & SRE Teams:** Monitor live production endpoints for visual degradation, stalled renders, and latency spikes while keeping AI inference costs predictable.

---

## 8. Quick Start & Local Setup
```bash
git clone https://github.com/Dinesh-916/visual-sentinel-ai.git
cd visual-sentinel-ai
cp .env.example .env
# Optional: add your OPENAI_API_KEY in .env (built-in fallback works even without a key)
docker compose up --build
```
Open `http://localhost:8000` for the Live Vision & Voice Dashboard, or `http://localhost:8000/docs` for interactive Swagger API documentation.
