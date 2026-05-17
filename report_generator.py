from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib.enums import TA_CENTER

from models import EnrichedCompanyProfile, LeadSubmission


REPORTS_DIR = Path(__file__).resolve().parent / "generated_reports"
REPORTS_DIR.mkdir(exist_ok=True)


def _styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="HeroTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=26,
            leading=32,
            textColor=colors.HexColor("#1e3a8a"),
            spaceAfter=6,
            alignment=TA_CENTER
        )
    )
    styles.add(
        ParagraphStyle(
            name="HeroSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#4b5563"),
            spaceAfter=20,
            alignment=TA_CENTER
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionTitle",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=18,
            textColor=colors.HexColor("#1e3a8a"),
            spaceBefore=16,
            spaceAfter=10,
            borderPadding=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SubsectionTitle",
            parent=styles["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#2563eb"),
            spaceBefore=10,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="HighlightText",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=11.5,
            leading=17,
            textColor=colors.HexColor("#1e293b"),
            backColor=colors.HexColor("#f8fafc"),
            borderPadding=12,
            spaceAfter=14
        )
    )
    styles["BodyText"].fontName = "Helvetica"
    styles["BodyText"].fontSize = 11
    styles["BodyText"].leading = 16.5
    styles["BodyText"].textColor = colors.HexColor("#334155")
    return styles


def _bullet_lines(items: list[str]) -> list[Paragraph]:
    styles = _styles()
    return [Paragraph(f"<bullet>•</bullet> {item}", styles["BodyText"]) for item in items]


def generate_outreach_email(lead: LeadSubmission, profile: EnrichedCompanyProfile) -> str:
    subject = getattr(lead, "email_subject_custom", "") or f"Personalized Growth Audit for {lead.company_name}"
    body = getattr(lead, "email_body_custom", "")
    
    if not body:
        first_industry = profile.inferred_industries[0] if profile.inferred_industries else "your industry"
        first_opportunity = profile.opportunities[0] if profile.opportunities else "optimizing your workflows"
        body = (
            f"Hi {lead.full_name},\n\n"
            f"Thanks for sharing details about {lead.company_name}. I reviewed your public positioning "
            f"and noted strong signals around {', '.join(profile.observed_keywords[:2]) or first_industry}.\n\n"
            f"Based on your notes about '{lead.pain_points}', one immediate opportunity stood out:\n"
            f"{first_opportunity}\n\n"
            f"I've attached a customized audit PDF with a quick company summary, friction points, and suggested next steps.\n\n"
            f"Best,\nAuditFlow AI Team"
        )
    
    formatted_body = body.replace("\n", "<br/>")
    return f"<b>Subject:</b> {subject}<br/><br/>{formatted_body}"


def build_pdf_report(lead_id: int, lead: LeadSubmission, profile: EnrichedCompanyProfile) -> tuple[str, str]:
    styles = _styles()
    safe_company = "".join(c if c.isalnum() else "_" for c in lead.company_name).strip("_")
    report_path = REPORTS_DIR / f"AuditFlow_AI_Growth_Audit_{safe_company}.pdf"
    outreach_email = generate_outreach_email(lead, profile)

    doc = SimpleDocTemplate(
        str(report_path),
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title=f"AuditFlow AI Growth Audit - {lead.company_name}",
        author="AuditFlow AI",
    )
    
    story = [
        Paragraph("AuditFlow AI - Growth Audit Report", styles["HeroTitle"]),
        Paragraph(f"Prepared exclusively for {lead.company_name} | Use Case: {lead.use_case}", styles["HeroSubtitle"]),
        Spacer(1, 4),
    ]

    snapshot_rows = [
        ["Key Signal", "Observation / Data"],
        ["Primary Domain", profile.normalized_website],
        ["Positioning", profile.page_title[:60] + ("..." if len(profile.page_title) > 60 else "")],
        ["Industry Focus", ", ".join(profile.inferred_industries).title()],
        ["Data Source", profile.source_status.replace("_", " ").title()],
    ]
    
    snapshot = Table(snapshot_rows, colWidths=[45 * mm, 125 * mm])
    snapshot.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#ffffff"), colors.HexColor("#f8fafc")])
            ]
        )
    )
    
    story.extend([
        Paragraph("Company Snapshot", styles["SectionTitle"]),
        snapshot,
        Spacer(1, 8),
    ])
    
    # 1. Executive Summary
    story.extend([
        Paragraph("1. Executive Summary", styles["SectionTitle"]),
        Paragraph(profile.executive_summary or profile.summary, styles["HighlightText"]),
        Spacer(1, 4),
    ])
    
    # 2. Business Understanding
    if profile.business_understanding:
        story.extend([
            Paragraph("2. Business Understanding", styles["SectionTitle"]),
            Paragraph(profile.business_understanding, styles["BodyText"]),
            Spacer(1, 4),
        ])
        
    # 3. Digital Presence Analysis
    if profile.digital_presence:
        story.extend([
            Paragraph("3. Digital Presence Analysis", styles["SectionTitle"]),
            Paragraph(profile.digital_presence, styles["BodyText"]),
            Spacer(1, 4),
        ])
        
    # 4. Key Gaps & Opportunities
    story.extend([
        Paragraph("4. Key Gaps & Opportunities", styles["SectionTitle"]),
        Paragraph("High-Impact Opportunities:", styles["SubsectionTitle"]),
    ])
    story.extend(_bullet_lines(profile.opportunities or ["No immediate opportunities detected"]))
    
    if profile.risks:
        story.extend([
            Paragraph("Observed Risks & Friction Points:", styles["SubsectionTitle"]),
        ])
        story.extend(_bullet_lines(profile.risks))
    story.append(Spacer(1, 4))
        
    # 5. Strategic Recommendations
    if profile.strategic_recommendations:
        story.extend([
            Paragraph("5. Strategic Recommendations", styles["SectionTitle"]),
        ])
        story.extend(_bullet_lines(profile.strategic_recommendations))
        story.append(Spacer(1, 4))
        
    # 6. Quick Wins
    if profile.quick_wins:
        story.extend([
            Paragraph("6. Quick Wins (Immediate Execution)", styles["SectionTitle"]),
        ])
        story.extend(_bullet_lines(profile.quick_wins))
        story.append(Spacer(1, 4))
        
    # 7. Growth Opportunities
    if profile.growth_opportunities:
        story.extend([
            Paragraph("7. Long-Term Growth Opportunities", styles["SectionTitle"]),
        ])
        story.extend(_bullet_lines(profile.growth_opportunities))
        story.append(Spacer(1, 4))
        
    # 8. Draft Outreach Email
    story.extend([
        Paragraph("Appendix: Draft Outreach Email", styles["SectionTitle"]),
        Paragraph(outreach_email, styles["BodyText"]),
    ])

    doc.build(story)
    
    plain_email = outreach_email.replace("<br/>", "\n").replace("<br>", "\n").replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", "")
    return str(report_path), plain_email
