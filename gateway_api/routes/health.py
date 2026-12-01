from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from storage.database import get_db

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check():
    return {"status": "healthy", "service": "visual-sentinel-gateway"}


@router.get("/ready")
def readiness_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ready", "database": "connected"}
