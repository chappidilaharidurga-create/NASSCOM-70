from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.core.config import get_settings
from app.models.entities import AnalysisRecord


def generate_analysis_pdf(record: AnalysisRecord) -> tuple[str, Path, int]:
    """Generate a factual PDF report strictly from persisted database records."""
    report_dir = get_settings().report_path
    storage_key = f"report_{record.id}_{uuid.uuid4().hex[:8]}.pdf"
    output_path = (report_dir / storage_key).resolve()

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"TRUTHGUARD AI Report — {record.title}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TGTitle", parent=styles["Heading1"], fontSize=18, textColor=colors.HexColor("#0A0A0A"), spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        "TGSubtitle", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#4B5563"), spaceAfter=10
    )
    h2_style = ParagraphStyle(
        "TGH2", parent=styles["Heading2"], fontSize=12, textColor=colors.HexColor("#111827"), spaceBefore=12, spaceAfter=6
    )
    body_style = ParagraphStyle(
        "TGBody", parent=styles["Normal"], fontSize=9.5, leading=13, textColor=colors.HexColor("#1F2937")
    )
    small_style = ParagraphStyle(
        "TGSmall", parent=styles["Normal"], fontSize=8.5, leading=11, textColor=colors.HexColor("#4B5563")
    )

    story = []
    story.append(Paragraph("TRUTHGUARD AI — Verification Report", title_style))
    story.append(
        Paragraph(
            f"Report ID: {escape(record.id)} &nbsp;|&nbsp; Generated: {datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')}",
            subtitle_style,
        )
    )
    if record.is_sample_data:
        story.append(
            Paragraph(
                "<b>NOTICE: SAMPLE DATA — NOT A REAL ANALYSIS</b>",
                ParagraphStyle("SampleWarn", parent=body_style, textColor=colors.HexColor("#B45309")),
            )
        )
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E5E7EB")))
    story.append(Spacer(1, 8))

    confidence_display = (
        f"{round(record.model_confidence * 100, 1)}%"
        if record.model_confidence is not None
        else "Not provided"
    )
    meta_rows = [
        ["Title", escape(record.title)],
        ["Modality", escape(record.modality.upper())],
        ["Status", escape(record.status)],
        ["Final Verdict", escape(record.verdict or "UNVERIFIED")],
        ["Evidence Strength", escape(record.evidence_strength)],
        ["Model Confidence", escape(confidence_display)],
        ["Analysis Date", record.created_at.strftime("%Y-%m-%d %H:%M UTC")],
        [
            "Processing Duration",
            f"{record.processing_duration_ms} ms" if record.processing_duration_ms is not None else "Not recorded",
        ],
    ]
    tbl = Table(meta_rows, colWidths=[45 * mm, 130 * mm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F3F4F6")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#111827")),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(tbl)

    story.append(Paragraph("Executive Summary", h2_style))
    story.append(Paragraph(escape(record.summary or "No summary recorded."), body_style))
    if record.explanation:
        story.append(Spacer(1, 4))
        story.append(Paragraph(escape(record.explanation), small_style))

    # Claims & Evidence
    story.append(Paragraph("Extracted Claims & Evidence", h2_style))
    if not record.claims:
        story.append(Paragraph("No verifiable claims were extracted for this record.", small_style))
    else:
        for claim in sorted(record.claims, key=lambda c: c.claim_index):
            verdict = claim.verification.verdict if claim.verification else "UNVERIFIED"
            strength = claim.verification.evidence_strength if claim.verification else "INSUFFICIENT"
            rationale = claim.verification.rationale if claim.verification else "No evaluation recorded."
            story.append(
                Paragraph(
                    f"<b>Claim {claim.claim_index + 1} [{escape(verdict)} | Evidence: {escape(strength)}]</b>: "
                    f"{escape(claim.original_text)}",
                    body_style,
                )
            )
            story.append(Paragraph(f"<i>Rationale:</i> {escape(rationale)}", small_style))
            if not claim.evidence_sources:
                story.append(Paragraph("No reliable sources found.", small_style))
            else:
                for src in claim.evidence_sources:
                    safe_url = escape(src.url)
                    link_html = f'<a href="{safe_url}" color="#0284C7">{safe_url}</a>'
                    story.append(
                        Paragraph(
                            f"&bull; <b>[{escape(src.stance)} | {escape(src.source_type)}]</b> "
                            f"{escape(src.title)} ({escape(src.publisher or 'Unknown publisher')}) — {link_html}",
                            small_style,
                        )
                    )
            story.append(Spacer(1, 6))

    # Services run
    story.append(Paragraph("Services Run & Availability", h2_style))
    if record.service_runs:
        svc_rows = [["Service", "Provider", "Status", "Detail"]]
        for run in record.service_runs:
            svc_rows.append(
                [
                    escape(run.service_name),
                    escape(run.provider_name),
                    escape(run.status),
                    escape((run.detail or "")[:140]),
                ]
            )
        stbl = Table(svc_rows, colWidths=[38 * mm, 38 * mm, 24 * mm, 75 * mm])
        stbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111827")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.append(stbl)

    # Limitations & disclaimer
    story.append(Paragraph("Limitations & Disclaimer", h2_style))
    for lim in record.limitations_json or []:
        story.append(Paragraph(f"&bull; {escape(lim)}", small_style))
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "<b>Disclaimer:</b> Automated analysis assists investigation and is not a substitute "
            "for independent human verification. Model confidence, evidence strength, source "
            "credibility, and final verdicts are reported separately and never fabricated.",
            small_style,
        )
    )

    doc.build(story)
    return storage_key, output_path, output_path.stat().st_size
