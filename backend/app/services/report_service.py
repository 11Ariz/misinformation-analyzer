import io
import csv
import json
import uuid
from datetime import datetime, timezone
from html import escape
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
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
                        "signal_breakdown": a.signal_breakdown,
                        "evidence_items": a.evidence_items,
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


def _fmt_label(val: Any) -> str:
    return str(val or "N/A").replace("_", " ").title()


def to_pdf(data: Dict[str, Any]) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title="MisInfo Analyzer - Investigation Report",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "ReportSub",
        parent=styles["Normal"],
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#475569"),
        spaceAfter=14,
    )
    section_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#0284C7"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#1E293B"),
    )
    small_style = ParagraphStyle(
        "Small",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#475569"),
    )

    story = [
        Paragraph("MisInfo Analyzer — Investigation Report", title_style),
        Paragraph(
            f"Report ID: {escape(str(data.get('report_id', 'N/A')))} &nbsp;|&nbsp; "
            f"Generated: {escape(str(data.get('generated_at', 'N/A'))[:19].replace('T', ' '))} UTC",
            subtitle_style,
        ),
    ]

    claim = data.get("claim")
    if claim:
        story.append(Paragraph("Claim Summary", section_style))
        claim_rows = [
            ["Claim Text", Paragraph(escape(str(claim.get("claim_text", ""))), body_style)],
            ["Current Verdict", _fmt_label(claim.get("status"))],
            ["Language", str(claim.get("language", "en")).upper()],
            ["Submitted At", str(claim.get("created_at", ""))[:19].replace("T", " ") + " UTC"],
            ["Claim ID", str(claim.get("claim_id", ""))],
        ]
        t = Table(claim_rows, colWidths=[1.4 * inch, 5.7 * inch])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
            ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#334155")),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9.5),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(t)

    analyses = data.get("analyses") or []
    for idx, a in enumerate(analyses, start=1):
        heading = "Verification Analysis" if len(analyses) == 1 else f"Verification Analysis #{idx}"
        story.append(Paragraph(heading, section_style))
        conf_pct = f"{float(a.get('confidence', 0)) * 100:.1f}%"
        kws = ", ".join(a.get("keywords") or []) or "None"
        analysis_rows = [
            ["Verdict", _fmt_label(a.get("classification"))],
            ["Evidence Alignment", conf_pct],
            ["Sentiment", _fmt_label(a.get("sentiment"))],
            ["Keywords", Paragraph(escape(kws), body_style)],
            ["Model Pipeline", Paragraph(escape(str(a.get("model", ""))), small_style)],
            ["Explanation", Paragraph(escape(str(a.get("explanation", ""))), body_style)],
        ]
        sb = a.get("signal_breakdown") or {}
        if sb:
            sb_text = (
                f"NLI Support: {sb.get('nli_support_score', 0):.2f} | "
                f"NLI Contradiction: {sb.get('nli_contradict_score', 0):.2f} | "
                f"Relevant Sources: {sb.get('relevant_evidence_count', 0)} | "
                f"ML Misinfo Prob: {float(sb.get('calibrated_ml_misinfo_prob') or 0) * 100:.0f}%"
            )
            analysis_rows.append(["Signal Breakdown", Paragraph(escape(sb_text), small_style)])

        at = Table(analysis_rows, colWidths=[1.4 * inch, 5.7 * inch])
        at.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
            ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#334155")),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9.5),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(at)

        evidence = a.get("evidence_items") or []
        if evidence:
            story.append(Paragraph("Retrieved External Evidence", section_style))
            for e_idx, ev in enumerate(evidence[:8], start=1):
                stance = _fmt_label(ev.get("stance", "neutral"))
                title = escape(str(ev.get("title") or "Untitled Source"))
                src = escape(str(ev.get("source_name") or ev.get("source_tier") or "Web"))
                url = escape(str(ev.get("url") or ""))
                story.append(Paragraph(f"<b>{e_idx}. [{stance}] {title}</b> ({src})", body_style))
                if url:
                    story.append(Paragraph(f"<font color='#0284C7'>{url}</font>", small_style))
                story.append(Spacer(1, 4))

    inv = data.get("investigation")
    if inv:
        story.append(Paragraph("Investigation Record", section_style))
        inv_rows = [
            ["Investigation ID", str(inv.get("id", ""))],
            ["Status", _fmt_label(inv.get("status"))],
            ["Priority", _fmt_label(inv.get("priority"))],
            ["Notes", Paragraph(escape(str(inv.get("notes") or "No notes added.")), body_style)],
        ]
        it = Table(inv_rows, colWidths=[1.4 * inch, 5.7 * inch])
        it.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
            ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#334155")),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9.5),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(it)

    if not claim and not inv:
        story.append(Paragraph("No claim or investigation data found for this report.", body_style))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()
