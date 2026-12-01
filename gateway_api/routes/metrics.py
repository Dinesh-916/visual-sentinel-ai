from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session
from storage.database import get_db
from storage.models import ScanRecord
from gateway_api.schemas import MetricsSummary

router = APIRouter(prefix="/api/v1/metrics", tags=["Operate Telemetry"])


@router.get("", response_model=MetricsSummary)
def get_operational_metrics(db: Session = Depends(get_db)):
    total_scans = db.query(ScanRecord).count()
    anomalies = db.query(ScanRecord).filter(ScanRecord.is_anomaly.is_(True)).count()
    llm_calls = db.query(ScanRecord).filter(ScanRecord.llm_invoked.is_(True)).count()
    skipped_calls = max(total_scans - llm_calls, 0)

    savings_pct = round((skipped_calls / total_scans) * 100, 1) if total_scans > 0 else 0.0

    totals = db.query(
        func.coalesce(func.sum(ScanRecord.tokens_used), 0),
        func.coalesce(func.sum(ScanRecord.estimated_cost_usd), 0.0),
        func.coalesce(func.avg(ScanRecord.page_load_ms), 0.0),
    ).first()

    return MetricsSummary(
        total_scans=total_scans,
        anomalies_detected=anomalies,
        llm_calls_made=llm_calls,
        llm_calls_skipped_by_ml_gate=skipped_calls,
        ml_gate_savings_percent=savings_pct,
        total_tokens_used=int(totals[0]),
        total_cost_usd=round(float(totals[1]), 6),
        avg_load_ms=round(float(totals[2]), 2),
    )
