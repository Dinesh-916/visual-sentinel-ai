from storage.database import SessionLocal
from storage.models import ScanRecord, HistoricalBaseline
from vision_ml_worker.celery_app import celery_app
from vision_ml_worker.browser_stream import capture_live_page
from vision_ml_worker.vision_detector import analyze_visual_frame
from vision_ml_worker.regression_ml import score_release_regression
from agents.graph import agent_executor


@celery_app.task(name="run_visual_qa_scan")
def run_visual_qa_scan(scan_id: int) -> dict:
    db = SessionLocal()
    try:
        scan = db.query(ScanRecord).filter(ScanRecord.id == scan_id).first()
        if not scan:
            return {"error": f"Scan {scan_id} not found"}

        scan.status = "running"
        db.commit()

        # 1. Live Headless Browser Capture
        capture = capture_live_page(scan.target_url)

        # 2. Computer Vision Defect Detection (OpenCV)
        vision = analyze_visual_frame(capture["screenshot_bytes"], capture["broken_images"])
        defects = vision["defects"]

        # 3. Fetch Historical Baseline from Database
        baseline = (
            db.query(HistoricalBaseline)
            .filter(HistoricalBaseline.target_url == scan.target_url)
            .first()
        )
        if not baseline:
            baseline = (
                db.query(HistoricalBaseline)
                .filter(HistoricalBaseline.target_url == "default")
                .first()
            )

        base_load = baseline.avg_load_ms if baseline else 750.0
        base_dom = baseline.avg_dom_nodes if baseline else 250

        # 4. Classic ML Gate (IsolationForest Regression Scorer)
        ml_result = score_release_regression(
            page_load_ms=capture["page_load_ms"],
            console_error_count=capture["console_error_count"],
            dom_node_count=capture["dom_node_count"],
            visual_defect_count=len(defects),
            baseline_load_ms=base_load,
            baseline_dom_nodes=base_dom,
        )

        scan.page_load_ms = capture["page_load_ms"]
        scan.console_error_count = capture["console_error_count"]
        scan.dom_node_count = capture["dom_node_count"]
        scan.visual_defect_count = len(defects)
        scan.ml_anomaly_score = ml_result["ml_anomaly_score"]
        scan.is_anomaly = ml_result["is_anomaly"]
        scan.defects_json = defects
        scan.annotated_image_b64 = vision["annotated_image_b64"]

        # 5. Invoke LangGraph LLM Agent ONLY if Classic ML Gate flags an anomaly
        if ml_result["is_anomaly"]:
            agent_out = agent_executor.invoke({
                "target_url": scan.target_url,
                "defects": defects,
                "console_errors": capture["console_errors"],
                "page_load_ms": capture["page_load_ms"],
                "ml_anomaly_score": ml_result["ml_anomaly_score"],
                "past_issue_summary": baseline.known_issue_summary if baseline else "General UI regression.",
                "past_fix_patch": baseline.past_fix_patch if baseline else "/* Review layout CSS */",
                "html_snippet": capture["html_snippet"],
                "diagnosis": "",
                "suggested_patch": "",
                "tokens_used": 0,
                "estimated_cost_usd": 0.0,
            })
            scan.llm_invoked = True
            scan.agent_diagnosis = agent_out["diagnosis"]
            scan.suggested_patch = agent_out["suggested_patch"]
            scan.tokens_used = agent_out["tokens_used"]
            scan.estimated_cost_usd = agent_out["estimated_cost_usd"]
        else:
            scan.llm_invoked = False
            scan.agent_diagnosis = "Healthy build verified by Vision + ML Gate. LLM skipped to save tokens."
            scan.suggested_patch = "/* No patch required */"
            scan.tokens_used = 0
            scan.estimated_cost_usd = 0.0

        scan.status = "completed"
        db.commit()
        return {"scan_id": scan.id, "status": "completed", "is_anomaly": scan.is_anomaly}

    except Exception as exc:
        scan = db.query(ScanRecord).filter(ScanRecord.id == scan_id).first()
        if scan:
            scan.status = "failed"
            scan.agent_diagnosis = f"Scan failed: {str(exc)}"
            db.commit()
        return {"error": str(exc)}
    finally:
        db.close()
