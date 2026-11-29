from io import BytesIO
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer


def _format_inline_text(text: str) -> str:
    """Escape XML special characters and convert simple **bold** markers."""
    escaped = escape(text)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)


def generate_report_pdf(
    topic: str,
    depth: str,
    report_text: str,
    sources: list[dict] | None = None,
    created_at: str = "",
) -> BytesIO:
    """Generate a formatted PDF report in memory using ReportLab."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=0.8 * inch,
        rightMargin=0.8 * inch,
        topMargin=0.8 * inch,
        bottomMargin=0.8 * inch,
        title=f"ResearchMate Report - {topic}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "RMTitle",
        parent=styles["Title"],
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#111827"),
        spaceAfter=6,
    )
    meta_style = ParagraphStyle(
        "RMMeta",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#4b5563"),
        spaceAfter=12,
    )
    heading_style = ParagraphStyle(
        "RMHeading",
        parent=styles["Heading2"],
        fontSize=13,
        leading=17,
        textColor=colors.HexColor("#1e3a8a"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "RMBody",
        parent=styles["Normal"],
        fontSize=10.5,
        leading=15,
        textColor=colors.HexColor("#1f2937"),
        spaceAfter=6,
    )
    bullet_style = ParagraphStyle(
        "RMBullet",
        parent=body_style,
        leftIndent=16,
        spaceAfter=4,
    )

    story = [
        Paragraph("ResearchMate — AI Research Report", title_style),
        Paragraph(
            f"<b>Topic:</b> {escape(topic)} &nbsp;|&nbsp; "
            f"<b>Depth:</b> {escape(depth.capitalize())}"
            + (f" &nbsp;|&nbsp; <b>Created:</b> {escape(created_at[:19].replace('T', ' '))} UTC" if created_at else ""),
            meta_style,
        ),
        HRFlowable(width="100%", thickness=1, color=colors.HexColor("#d1d5db")),
        Spacer(1, 10),
    ]

    for raw_line in (report_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            story.append(Spacer(1, 4))
            continue

        if line.startswith("#"):
            heading_text = line.lstrip("#").strip()
            story.append(Paragraph(_format_inline_text(heading_text), heading_style))
        elif line.startswith(("- ", "* ")):
            bullet_text = line[2:].strip()
            story.append(Paragraph(f"&bull; {_format_inline_text(bullet_text)}", bullet_style))
        else:
            story.append(Paragraph(_format_inline_text(line), body_style))

    # Ensure source references are included if not already listed
    if sources and "http" not in (report_text or "").lower():
        story.append(Spacer(1, 8))
        story.append(Paragraph("References", heading_style))
        for idx, src in enumerate(sources, start=1):
            title = escape(src.get("title", "Untitled Source"))
            url = escape(src.get("url", ""))
            story.append(Paragraph(f"[{idx}] {title} — {url}", bullet_style))

    doc.build(story)
    buffer.seek(0)
    return buffer
