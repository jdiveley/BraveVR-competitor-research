#!/usr/bin/env python3
"""
Generate a branded BRAVE VR competitive intelligence PDF report.
Reads synthesis.json and produces a formatted PDF.
Usage: python generate_pdf_report.py <path_to_synthesis.json> [output_path.pdf]
"""

import json
import os
import sys
import io
import requests
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether
)
from reportlab.platypus import Image as RLImage
from reportlab.pdfgen import canvas

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ── Brand Colors ──────────────────────────────────────────────────────────────
NAVY       = colors.HexColor('#070c14')
BLUE       = colors.HexColor('#1f78ff')
ORANGE     = colors.HexColor('#f06444')
WHITE      = colors.white
LIGHT_GRAY = colors.HexColor('#f2f9fe')
MID_GRAY   = colors.HexColor('#c8d3e3')
DARK_GRAY  = colors.HexColor('#3d4045')
ACCENT_YELLOW = colors.HexColor('#ffb407')

LOGO_URL = 'https://framerusercontent.com/images/D4fE2t3HqdDRQfERe3l7shAwMgc.png'
LOGO_CACHE = os.path.join(BASE_DIR, '.tmp', 'brave_vr_logo.png')


def fetch_logo():
    """Download and cache the BRAVE VR logo."""
    if os.path.exists(LOGO_CACHE):
        return LOGO_CACHE
    try:
        r = requests.get(LOGO_URL, timeout=10)
        r.raise_for_status()
        os.makedirs(os.path.dirname(LOGO_CACHE), exist_ok=True)
        with open(LOGO_CACHE, 'wb') as f:
            f.write(r.content)
        return LOGO_CACHE
    except Exception:
        return None


def build_styles():
    styles = getSampleStyleSheet()

    custom = {
        'Cover_Title': ParagraphStyle(
            'Cover_Title', fontName='Helvetica-Bold', fontSize=32,
            textColor=WHITE, leading=38, spaceAfter=12, alignment=TA_LEFT,
        ),
        'Cover_Subtitle': ParagraphStyle(
            'Cover_Subtitle', fontName='Helvetica', fontSize=14,
            textColor=colors.HexColor('#c8d3e3'), leading=20, alignment=TA_LEFT,
        ),
        'Cover_Date': ParagraphStyle(
            'Cover_Date', fontName='Helvetica', fontSize=11,
            textColor=ORANGE, leading=16, alignment=TA_LEFT,
        ),
        'Section_Header': ParagraphStyle(
            'Section_Header', fontName='Helvetica-Bold', fontSize=18,
            textColor=NAVY, leading=22, spaceBefore=20, spaceAfter=8,
        ),
        'Competitor_Name': ParagraphStyle(
            'Competitor_Name', fontName='Helvetica-Bold', fontSize=14,
            textColor=WHITE, leading=18, spaceAfter=4,
        ),
        'Body': ParagraphStyle(
            'Body', fontName='Helvetica', fontSize=10,
            textColor=DARK_GRAY, leading=15, spaceAfter=6,
        ),
        'Body_Bold': ParagraphStyle(
            'Body_Bold', fontName='Helvetica-Bold', fontSize=10,
            textColor=NAVY, leading=15, spaceAfter=4,
        ),
        'Bullet': ParagraphStyle(
            'Bullet', fontName='Helvetica', fontSize=10,
            textColor=DARK_GRAY, leading=15, leftIndent=14,
            bulletIndent=4, spaceAfter=4,
        ),
        'Label': ParagraphStyle(
            'Label', fontName='Helvetica-Bold', fontSize=8,
            textColor=BLUE, leading=12, spaceAfter=2,
        ),
        'Small': ParagraphStyle(
            'Small', fontName='Helvetica', fontSize=8,
            textColor=DARK_GRAY, leading=12,
        ),
        'TOC_Item': ParagraphStyle(
            'TOC_Item', fontName='Helvetica', fontSize=11,
            textColor=DARK_GRAY, leading=18, leftIndent=20,
        ),
    }
    return {**{k: styles[k] for k in styles.byName}, **custom}


# ── Page Templates ─────────────────────────────────────────────────────────────

class CoverPageCanvas(canvas.Canvas):
    pass


def draw_cover_background(canvas_obj, doc):
    """Dark navy cover page with blue accent bar."""
    canvas_obj.saveState()
    w, h = letter
    canvas_obj.setFillColor(NAVY)
    canvas_obj.rect(0, 0, w, h, fill=1, stroke=0)
    # Blue accent bar on left
    canvas_obj.setFillColor(BLUE)
    canvas_obj.rect(0, 0, 6, h, fill=1, stroke=0)
    # Orange accent line at top
    canvas_obj.setFillColor(ORANGE)
    canvas_obj.rect(6, h - 4, w - 6, 4, fill=1, stroke=0)
    canvas_obj.restoreState()


def draw_page_frame(canvas_obj, doc):
    """Standard page with header bar and footer."""
    canvas_obj.saveState()
    w, h = letter
    # Header bar
    canvas_obj.setFillColor(NAVY)
    canvas_obj.rect(0, h - 0.55 * inch, w, 0.55 * inch, fill=1, stroke=0)
    # Blue left accent
    canvas_obj.setFillColor(BLUE)
    canvas_obj.rect(0, 0, 4, h, fill=1, stroke=0)
    # Header label
    canvas_obj.setFillColor(WHITE)
    canvas_obj.setFont('Helvetica-Bold', 9)
    canvas_obj.drawString(0.4 * inch, h - 0.35 * inch, 'BRAVE VR')
    canvas_obj.setFont('Helvetica', 9)
    canvas_obj.setFillColor(colors.HexColor('#c8d3e3'))
    canvas_obj.drawString(1.1 * inch, h - 0.35 * inch, '— Competitive Intelligence Report')
    # Page number
    canvas_obj.setFillColor(DARK_GRAY)
    canvas_obj.setFont('Helvetica', 8)
    canvas_obj.drawRightString(w - 0.4 * inch, 0.3 * inch, f'Page {doc.page}')
    # Footer line
    canvas_obj.setStrokeColor(MID_GRAY)
    canvas_obj.setLineWidth(0.5)
    canvas_obj.line(0.4 * inch, 0.5 * inch, w - 0.4 * inch, 0.5 * inch)
    canvas_obj.restoreState()


# ── Content Builders ───────────────────────────────────────────────────────────

def build_cover(styles, data):
    """Cover page elements (drawn over the dark background)."""
    story = []
    story.append(Spacer(1, 1.8 * inch))

    logo_path = fetch_logo()
    if logo_path:
        story.append(RLImage(logo_path, width=1.4 * inch, height=1.4 * inch))
        story.append(Spacer(1, 0.3 * inch))

    story.append(Paragraph('Competitive Intelligence', styles['Cover_Subtitle']))
    story.append(Paragraph('Report', styles['Cover_Title']))
    story.append(Spacer(1, 0.2 * inch))
    story.append(HRFlowable(width='60%', thickness=2, color=ORANGE, spaceAfter=20))
    story.append(Paragraph(data.get('report_date', datetime.now().strftime('%B %Y')), styles['Cover_Date']))
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph('VR Leadership Training Market', styles['Cover_Subtitle']))
    story.append(PageBreak())
    return story


def build_executive_summary(styles, data):
    story = []
    story.append(Paragraph('Executive Summary', styles['Section_Header']))
    story.append(HRFlowable(width='100%', thickness=1, color=BLUE, spaceAfter=12))

    overview = data.get('market_overview', '')
    if overview:
        story.append(Paragraph(overview, styles['Body']))
        story.append(Spacer(1, 0.1 * inch))

    bullets = data.get('executive_summary', [])
    if bullets:
        story.append(Paragraph('Key Findings', styles['Body_Bold']))
        for b in bullets:
            story.append(Paragraph(f'• {b}', styles['Bullet']))

    story.append(PageBreak())
    return story


def threat_color(level):
    return {
        'high': colors.HexColor('#e44444'),
        'medium': ACCENT_YELLOW,
        'low': colors.HexColor('#6f9954'),
    }.get((level or '').lower(), MID_GRAY)


def build_competitor_profile(styles, comp):
    story = []

    # Competitor header bar (dark navy)
    header_data = [[Paragraph(comp.get('name', 'Unknown'), styles['Competitor_Name'])]]
    header_table = Table(header_data, colWidths=[6.5 * inch])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), NAVY),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('ROUNDEDCORNERS', [4, 4, 4, 4]),
    ]))
    story.append(KeepTogether([header_table]))
    story.append(Spacer(1, 0.12 * inch))

    # Meta row: URL + threat level
    url = comp.get('url', '')
    threat = comp.get('threat_level', 'medium')
    t_color = threat_color(threat)

    meta_data = [
        [
            Paragraph(f'<font color="#1f78ff">{url}</font>', styles['Small']),
            Paragraph(
                f'<b>Threat Level:</b> <font color="#{t_color.hexval()[2:]}">{threat.upper()}</font>',
                styles['Small']
            ),
        ]
    ]
    meta_table = Table(meta_data, colWidths=[4 * inch, 2.5 * inch])
    meta_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 0.1 * inch))

    # Positioning
    positioning = comp.get('positioning', '')
    if positioning:
        story.append(Paragraph('Positioning', styles['Label']))
        story.append(Paragraph(positioning, styles['Body']))

    # Two-column layout: Strengths + Messaging
    strengths = comp.get('strengths', [])
    messaging = comp.get('messaging_highlights', [])

    if strengths or messaging:
        bullet_style = ParagraphStyle(
            'CellBullet', fontName='Helvetica', fontSize=9,
            textColor=DARK_GRAY, leading=14, spaceAfter=3,
        )
        strengths_cell = [Paragraph(f'• {s}', bullet_style) for s in strengths] or [Paragraph('—', bullet_style)]
        messaging_cell = [Paragraph(f'• {m}', bullet_style) for m in messaging] or [Paragraph('—', bullet_style)]

        col_data = [
            [
                Paragraph('Strengths', styles['Label']),
                Paragraph('Key Messaging', styles['Label']),
            ],
            [
                strengths_cell,
                messaging_cell,
            ]
        ]
        col_table = Table(col_data, colWidths=[3.25 * inch, 3.25 * inch])
        col_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 1), (-1, -1), LIGHT_GRAY),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('TEXTCOLOR', (0, 1), (-1, -1), DARK_GRAY),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 0.5, MID_GRAY),
        ]))
        story.append(col_table)
        story.append(Spacer(1, 0.08 * inch))

    # Recent News
    news = comp.get('recent_news', [])
    if news:
        story.append(Paragraph('Recent News', styles['Label']))
        for article in news[:3]:
            title = article.get('title', '')
            source = article.get('source', '')
            date = article.get('published', '')
            meta = ' · '.join(filter(None, [source, date]))
            story.append(Paragraph(f'• {title}', styles['Bullet']))
            if meta:
                story.append(Paragraph(f'  <i>{meta}</i>', styles['Small']))

    # Hiring signals
    signals = comp.get('hiring_signals', [])
    if signals:
        story.append(Spacer(1, 0.06 * inch))
        story.append(Paragraph('Hiring Signals', styles['Label']))
        for s in signals:
            story.append(Paragraph(f'• {s}', styles['Bullet']))

    # Notes
    notes = comp.get('notes', '')
    if notes:
        story.append(Spacer(1, 0.06 * inch))
        story.append(Paragraph('Notes', styles['Label']))
        story.append(Paragraph(notes, styles['Body']))

    story.append(Spacer(1, 0.25 * inch))
    return story


def build_market_trends(styles, data):
    story = []
    story.append(PageBreak())
    story.append(Paragraph('Market Trends', styles['Section_Header']))
    story.append(HRFlowable(width='100%', thickness=1, color=BLUE, spaceAfter=12))

    trends = data.get('market_trends', [])
    for t in trends:
        story.append(Paragraph(f'• {t}', styles['Bullet']))

    return story


def build_recommendations(styles, data):
    story = []
    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph('Recommended Actions for BRAVE VR', styles['Section_Header']))
    story.append(HRFlowable(width='100%', thickness=1, color=ORANGE, spaceAfter=12))

    actions = data.get('recommended_actions', [])
    for i, action in enumerate(actions, 1):
        action_data = [[
            Paragraph(str(i), ParagraphStyle('Num', fontName='Helvetica-Bold', fontSize=14,
                                              textColor=WHITE, alignment=TA_CENTER)),
            Paragraph(action, styles['Body']),
        ]]
        action_table = Table(action_data, colWidths=[0.4 * inch, 6.1 * inch])
        action_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, 0), BLUE),
            ('BACKGROUND', (1, 0), (1, 0), LIGHT_GRAY),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ]))
        story.append(action_table)
        story.append(Spacer(1, 0.08 * inch))

    return story


# ── Main ───────────────────────────────────────────────────────────────────────

def generate_report(synthesis_path, output_path=None):
    with open(synthesis_path, 'r') as f:
        data = json.load(f)

    if not output_path:
        date_str = datetime.now().strftime('%Y_%m')
        reports_dir = os.path.join(BASE_DIR, '.tmp', 'reports')
        os.makedirs(reports_dir, exist_ok=True)
        output_path = os.path.join(reports_dir, f'brave_vr_competitive_report_{date_str}.pdf')

    styles = build_styles()

    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.5 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.65 * inch,
        title=f"BRAVE VR Competitive Intelligence Report — {data.get('report_date', '')}",
        author='BRAVE VR',
    )

    story = []

    # Cover (uses dark background template)
    story.extend(build_cover(styles, data))

    # Executive summary
    story.extend(build_executive_summary(styles, data))

    # Competitor profiles
    story.append(Paragraph('Competitor Profiles', styles['Section_Header']))
    story.append(HRFlowable(width='100%', thickness=1, color=BLUE, spaceAfter=16))

    for comp in data.get('competitors', []):
        story.extend(build_competitor_profile(styles, comp))

    # Market trends
    story.extend(build_market_trends(styles, data))

    # Recommendations
    story.extend(build_recommendations(styles, data))

    def on_page(canvas_obj, doc):
        if doc.page == 1:
            draw_cover_background(canvas_obj, doc)
        else:
            draw_page_frame(canvas_obj, doc)

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f"Report generated → {output_path}")
    return output_path


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python generate_pdf_report.py <synthesis.json> [output.pdf]")
        sys.exit(1)
    synthesis = sys.argv[1]
    output = sys.argv[2] if len(sys.argv) > 2 else None
    generate_report(synthesis, output)
