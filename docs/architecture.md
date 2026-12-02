# System Architecture — VisualSentinel AI

## 1. Architecture Overview
VisualSentinel AI is a cloud-native, multimodal QA and release monitoring platform combining live browser computer vision, hands-free voice control, classic anomaly-detection ML, and a LangGraph reasoning agent.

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

## 2. Core Components & Responsibilities
* **API & Voice Gateway (`gateway_api/`):** Exposes `/api/v1/scans`, `/api/v1/voice/command`, `/api/v1/metrics`, and `/health` probes.
* **Live Vision & ML Pipeline (`vision_ml_worker/`):**
  * **Playwright Capture:** Renders target URLs in sandboxed headless Chromium, measuring load latency, DOM node counts, and console errors.
  * **OpenCV Detector:** Detects broken images, blank/stalled renders via Canny edge density, and right-edge horizontal overflow, drawing annotated bounding boxes.
  * **Classic ML Gate (`IsolationForest`):** Evaluates drift against historical baselines to filter healthy releases locally.
* **Stateful Multi-Agent Engine (`agents/`):** LangGraph agent invoked only on ML-flagged anomalies to correlate visual defects with past incidents and generate CSS/JS fixes.
* **Guardrails (`agents/guardrails.py`):** Enforces SSRF protection (blocking localhost/private IP ranges) and HTML context truncation.
