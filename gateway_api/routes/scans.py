from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from storage.database import get_db
from storage.models import ScanRecord
from agents.guardrails import validate_target_url
from gateway_api.schemas import ScanCreateRequest, ScanResponse

router = APIRouter(prefix="/api/v1/scans", tags=["Visual QA Scans"])


@router.post("", response_model=ScanResponse)
def create_scan(payload: ScanCreateRequest, db: Session = Depends(get_db)):
    from vision_ml_worker.tasks import run_visual_qa_scan

    try:
        safe_url = validate_target_url(payload.target_url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    record = ScanRecord(target_url=safe_url, status="queued")
    db.add(record)
    db.commit()
    db.refresh(record)

    run_visual_qa_scan.delay(record.id)
    return record


@router.get("", response_model=List[ScanResponse])
def list_scans(limit: int = 20, db: Session = Depends(get_db)):
    return (
        db.query(ScanRecord)
        .order_by(ScanRecord.created_at.desc())
        .limit(limit)
        .all()
    )


@router.get("/{scan_id}", response_model=ScanResponse)
def get_scan(scan_id: int, db: Session = Depends(get_db)):
    record = db.query(ScanRecord).filter(ScanRecord.id == scan_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Scan record not found")
    return record
