from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class ScanCreateRequest(BaseModel):
    target_url: str = Field(..., examples=["https://example.com"])


class ScanResponse(BaseModel):
    id: int
    target_url: str
    status: str
    page_load_ms: float
    console_error_count: int
    dom_node_count: int
    visual_defect_count: int
    ml_anomaly_score: float
    is_anomaly: bool
    llm_invoked: bool
    tokens_used: int
    estimated_cost_usd: float
    defects_json: List[Dict[str, Any]]
    agent_diagnosis: Optional[str] = None
    suggested_patch: Optional[str] = None
    annotated_image_b64: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class VoiceCommandRequest(BaseModel):
    command_text: str = Field(..., examples=["Scan https://example.com and check for UI issues"])


class MetricsSummary(BaseModel):
    total_scans: int
    anomalies_detected: int
    llm_calls_made: int
    llm_calls_skipped_by_ml_gate: int
    ml_gate_savings_percent: float
    total_tokens_used: int
    total_cost_usd: float
    avg_load_ms: float
