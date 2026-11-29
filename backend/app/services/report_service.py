import io
import csv
import json
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from app.models.claim import Claim, AnalysisResult
from app.models.investigation import Investigation


def generate_report_data(db: Session, claim_id: Optional[str] = None, investigation_id: Optional[str] = None) -> Dict[str, Any]:
    data: Dict[str, Any] = {
        "report_id": str(uuid.uuid4()),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    if claim_id:
        try:
            cid = uuid.UUID(claim_id)
            claim = db.query(Claim).filter(Claim.claim_id == cid).first()
            if claim:
                data["claim"] = {
                    "claim_id": str(claim.claim_id),
                    "claim_text": claim.claim_text,
                    "status": claim.verification_status,
                    "language": claim.language,
                    "created_at": claim.created_at.isoformat(),
                }
                analyses = db.query(AnalysisResult).filter(AnalysisResult.claim_id == claim.claim_id).all()
                data["analyses"] = [
                    {
                        "classification": a.classification,
                        "confidence": a.confidence_score,
                        "model": f"{a.model_name} v{a.model_version}",
                        "sentiment": a.sentiment,
                        "keywords": a.keywords,
                        "explanation": a.explanation,
                    }
                    for a in analyses
                ]
        except ValueError:
            pass
    if investigation_id:
        try:
            iid = uuid.UUID(investigation_id)
            inv = db.query(Investigation).filter(Investigation.investigation_id == iid).first()
            if inv:
                data["investigation"] = {
                    "id": str(inv.investigation_id),
                    "status": inv.status,
                    "priority": inv.priority,
                    "notes": inv.notes,
                }
        except ValueError:
            pass
    return data


def to_csv(data: Dict[str, Any]) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Key", "Value"])
    for k, v in data.items():
        writer.writerow([k, json.dumps(v, default=str) if isinstance(v, (dict, list)) else v])
    return output.getvalue()


def to_json(data: Dict[str, Any]) -> str:
    return json.dumps(data, indent=2, default=str)


def to_pdf(data: Dict[str, Any]) -> bytes:
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    y = height - 50
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, "MisInfo Analyzer - Investigation Report")
    y -= 25
    c.setFont("Helvetica", 10)
    c.drawString(50, y, f"Report ID: {data.get('report_id', 'N/A')}")
    y -= 15
    c.drawString(50, y, f"Generated At: {data.get('generated_at', 'N/A')}")
    y -= 25

    for line in json.dumps(data, indent=2, default=str).splitlines():
        if y < 50:
            c.showPage()
            y = height - 50
            c.setFont("Helvetica", 10)
        c.drawString(50, y, line[:95])
        y -= 14

    c.save()
    buffer.seek(0)
    return buffer.read()
