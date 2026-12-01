from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, JSON
from pgvector.sqlalchemy import Vector
from storage.database import Base


class ScanRecord(Base):
    __tablename__ = "scan_records"

    id = Column(Integer, primary_key=True, index=True)
    target_url = Column(String(500), nullable=False, index=True)
    status = Column(String(50), default="queued")
    page_load_ms = Column(Float, default=0.0)
    console_error_count = Column(Integer, default=0)
    dom_node_count = Column(Integer, default=0)
    visual_defect_count = Column(Integer, default=0)
    ml_anomaly_score = Column(Float, default=0.0)
    is_anomaly = Column(Boolean, default=False)
    llm_invoked = Column(Boolean, default=False)
    tokens_used = Column(Integer, default=0)
    estimated_cost_usd = Column(Float, default=0.0)
    defects_json = Column(JSON, default=list)
    agent_diagnosis = Column(Text, nullable=True)
    suggested_patch = Column(Text, nullable=True)
    annotated_image_b64 = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class HistoricalBaseline(Base):
    __tablename__ = "historical_baselines"

    id = Column(Integer, primary_key=True, index=True)
    target_url = Column(String(500), nullable=False, index=True)
    avg_load_ms = Column(Float, nullable=False)
    avg_dom_nodes = Column(Integer, nullable=False)
    known_issue_summary = Column(Text, nullable=False)
    past_fix_patch = Column(Text, nullable=False)
    embedding = Column(Vector(1536), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
