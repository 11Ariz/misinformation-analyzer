import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.auth_deps import get_current_active_user
from app.models.user import User
from app.models.report import Report
from app.services.report_service import generate_report_data, to_csv, to_json, to_pdf
from app.services.audit_service import log_action

router = APIRouter()


@router.post("", status_code=201)
async def create_report(
    claim_id: Optional[str] = None,
    investigation_id: Optional[str] = None,
    format: str = "json",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    data = generate_report_data(db, claim_id=claim_id, investigation_id=investigation_id)
    report = Report(
        claim_id=uuid.UUID(claim_id) if claim_id else None,
        investigation_id=uuid.UUID(investigation_id) if investigation_id else None,
        generated_by=current_user.user_id,
        report_type="investigation",
        format=format,
        report_data=data,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    log_action(db, "report_generated", user_id=current_user.user_id, resource_type="report", resource_id=report.report_id)
    return {"report_id": str(report.report_id), "message": "Report generated"}


@router.get("")
async def list_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    reports = db.query(Report).filter(Report.generated_by == current_user.user_id).order_by(Report.created_at.desc()).all()
    return [{"report_id": str(r.report_id), "format": r.format, "created_at": r.created_at.isoformat()} for r in reports]


@router.get("/{report_id}/download")
async def download_report(
    report_id: str,
    format: str = "json",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        rid = uuid.UUID(report_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid report ID")
    report = db.query(Report).filter(Report.report_id == rid).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    data = report.report_data or {}
    if format == "csv":
        content = to_csv(data)
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=report_{report_id}.csv"},
        )
    if format == "pdf":
        pdf_bytes = to_pdf(data)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=report_{report_id}.pdf"},
        )
    content = to_json(data)
    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename=report_{report_id}.json"},
    )
