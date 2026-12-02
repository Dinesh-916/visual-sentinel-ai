import os
import re
from fastapi import APIRouter, BackgroundTasks, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from openai import OpenAI
from storage.database import get_db
from storage.models import ScanRecord
from agents.guardrails import validate_target_url
from gateway_api.schemas import VoiceCommandRequest
from gateway_api.routes.scans import _dispatch_scan

router = APIRouter(prefix="/api/v1/voice", tags=["Live Voice Copilot"])


def _process_voice_intent(transcript: str, background_tasks: BackgroundTasks, db: Session) -> dict:
    url_match = re.search(r"(https?://[^\s]+)", transcript)
    if url_match:
        raw_url = url_match.group(1).rstrip(".,!?")
        try:
            safe_url = validate_target_url(raw_url)
        except ValueError as exc:
            return {"transcript": transcript, "spoken_reply": f"Blocked by security guardrail: {exc}"}

        record = ScanRecord(target_url=safe_url, status="queued")
        db.add(record)
        db.commit()
        db.refresh(record)
        _dispatch_scan(record.id, background_tasks)
        return {
            "transcript": transcript,
            "action": "scan_started",
            "scan_id": record.id,
            "spoken_reply": f"Starting live visual QA scan for {safe_url}. Scan ID is {record.id}.",
        }

    latest = db.query(ScanRecord).order_by(ScanRecord.created_at.desc()).first()
    if not latest:
        return {
            "transcript": transcript,
            "action": "none",
            "spoken_reply": "No visual scans have been run yet. Say scan followed by a website URL to begin.",
        }

    status_msg = (
        f"Latest scan for {latest.target_url} is {latest.status}. "
        f"Machine learning risk score is {latest.ml_anomaly_score:.2f} with {latest.visual_defect_count} visual defects. "
        f"{latest.agent_diagnosis or ''}"
    )
    return {
        "transcript": transcript,
        "action": "status_report",
        "scan_id": latest.id,
        "spoken_reply": status_msg.strip(),
    }


@router.post("/command")
def voice_text_command(
    payload: VoiceCommandRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return _process_voice_intent(payload.command_text, background_tasks, db)


@router.post("/audio")
async def voice_audio_upload(
    background_tasks: BackgroundTasks,
    audio: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    api_key = os.getenv("OPENAI_API_KEY", "")
    if not api_key or api_key == "your_openai_api_key_here":
        raise HTTPException(
            status_code=400,
            detail="OPENAI_API_KEY not configured for Whisper STT. Use browser speech recognition via /command.",
        )

    client = OpenAI(api_key=api_key)
    audio_bytes = await audio.read()
    transcription = client.audio.transcriptions.create(
        model="whisper-1",
        file=(audio.filename or "command.webm", audio_bytes, audio.content_type or "audio/webm"),
    )
    return _process_voice_intent(transcription.text, background_tasks, db)
