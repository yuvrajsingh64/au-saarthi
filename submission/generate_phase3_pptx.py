"""Generate sleek Midnight Navy + Cobalt + Emerald Phase 3 16:9 PowerPoint presentation (.pptx)."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

NAVY = RGBColor(0x0F, 0x17, 0x2A)       # Deep Midnight Slate
NAVY_CARD = RGBColor(0x1E, 0x29, 0x3B)  # Elevated Slate Card
NAVY_BORDER = RGBColor(0x33, 0x41, 0x55)
COBALT = RGBColor(0x25, 0x63, 0xEB)     # Primary Accent Blue
SKY = RGBColor(0x38, 0xBD, 0xF8)        # Light Sky Accent on Dark
AMBER = RGBColor(0xEA, 0x58, 0x0C)      # Crisp Warm Highlight
EMERALD = RGBColor(0x05, 0x96, 0x69)    # Verified / Pass Green
BG_LIGHT = RGBColor(0xF8, 0xFA, 0xFC)   # Clean Off-White Canvas
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
TEXT_DARK = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x64, 0x74, 0x8B)
BORDER = RGBColor(0xE2, 0xE8, 0xF0)
ICE_BLUE = RGBColor(0xEF, 0xF6, 0xFF)


def _set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_top_ribbon(slide, dark: bool = False) -> None:
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = COBALT if dark else NAVY
    bar.line.fill.background()


def _add_header(slide, kicker: str, title: str, dark: bool = False) -> None:
    _add_top_ribbon(slide, dark=dark)
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(0.32), Inches(2.85), Inches(0.32))
    pill.adjustments[0] = 0.5
    pill.fill.solid()
    pill.fill.fore_color.rgb = COBALT if dark else ICE_BLUE
    pill.line.fill.background()
    tf_p = pill.text_frame
    tf_p.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf_p.margin_left = Inches(0.12)
    tf_p.margin_top = tf_p.margin_bottom = 0
    p_k = tf_p.paragraphs[0]
    p_k.alignment = PP_ALIGN.CENTER
    p_k.text = kicker.upper()
    p_k.font.size = Pt(10)
    p_k.font.bold = True
    p_k.font.color.rgb = WHITE if dark else COBALT

    tb_r = slide.shapes.add_textbox(Inches(9.6), Inches(0.32), Inches(3.08), Inches(0.32))
    tf_r = tb_r.text_frame
    tf_r.margin_top = 0
    p_r = tf_r.paragraphs[0]
    p_r.alignment = PP_ALIGN.RIGHT
    p_r.text = "AU Saarthi  •  AUreka 2026"
    p_r.font.size = Pt(10.5)
    p_r.font.bold = True
    p_r.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8) if dark else MUTED

    tb_t = slide.shapes.add_textbox(Inches(0.65), Inches(0.72), Inches(12.03), Inches(0.55))
    tf_t = tb_t.text_frame
    tf_t.margin_left = tf_t.margin_top = 0
    p_t = tf_t.paragraphs[0]
    p_t.alignment = PP_ALIGN.LEFT
    p_t.text = title
    p_t.font.size = Pt(24)
    p_t.font.bold = True
    p_t.font.color.rgb = WHITE if dark else NAVY


def _add_footer(slide, left_text: str, slide_num: int, total: int, dark: bool = False) -> None:
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(6.98), Inches(12.03), Inches(0.015))
    line.fill.solid()
    line.fill.fore_color.rgb = NAVY_BORDER if dark else BORDER
    line.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.65), Inches(7.05), Inches(12.03), Inches(0.3))
    tf = tb.text_frame
    tf.margin_left = tf.margin_top = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    p.text = f"{left_text}   •   Slide {slide_num} of {total}"
    p.font.size = Pt(10.5)
    p.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8) if dark else MUTED


def _add_kpi_tile(slide, left: float, top: float, w: float, h: float, big_val: str, label: str, sub: str, accent: RGBColor = COBALT, dark: bool = False) -> None:
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(w), Inches(h))
    card.adjustments[0] = 0.06
    card.fill.solid()
    card.fill.fore_color.rgb = NAVY_CARD if dark else WHITE
    card.line.color.rgb = NAVY_BORDER if dark else BORDER
    card.line.width = Pt(1)

    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left + 0.02), Inches(top + 0.01), Inches(w - 0.04), Inches(0.06))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    tf = card.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.18)
    tf.margin_right = Inches(0.18)
    tf.margin_top = Inches(0.12)

    p0 = tf.paragraphs[0]
    p0.alignment = PP_ALIGN.CENTER
    p0.text = big_val
    p0.font.size = Pt(30)
    p0.font.bold = True
    p0.font.color.rgb = WHITE if dark else NAVY
    p0.space_after = Pt(4)

    p1 = tf.add_paragraph()
    p1.alignment = PP_ALIGN.CENTER
    p1.text = label
    p1.font.size = Pt(12.5)
    p1.font.bold = True
    p1.font.color.rgb = SKY if dark else COBALT
    p1.space_after = Pt(2)

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.text = sub
    p2.font.size = Pt(10.5)
    p2.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1) if dark else MUTED


def _add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    heading: str,
    bullets: list[str],
    badge: str | None = None,
    accent: RGBColor = COBALT,
    dark: bool = False,
) -> None:
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = NAVY_CARD if dark else WHITE
    shape.line.color.rgb = NAVY_BORDER if dark else BORDER
    shape.line.width = Pt(1)

    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left + 0.01), Inches(top + 0.14), Inches(0.06), Inches(height - 0.28))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()

    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = Inches(0.24)
    tf.margin_right = Inches(0.22)
    tf.margin_top = Inches(0.20)
    tf.margin_bottom = Inches(0.14)

    if badge:
        circ = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(left + 0.22), Inches(top + 0.18), Inches(0.36), Inches(0.36))
        circ.fill.solid()
        circ.fill.fore_color.rgb = accent
        circ.line.fill.background()
        ctf = circ.text_frame
        ctf.vertical_anchor = MSO_ANCHOR.MIDDLE
        ctf.margin_left = ctf.margin_right = ctf.margin_top = ctf.margin_bottom = 0
        cp = ctf.paragraphs[0]
        cp.alignment = PP_ALIGN.CENTER
        cp.text = badge
        cp.font.size = Pt(11.5)
        cp.font.bold = True
        cp.font.color.rgb = WHITE
        tf.margin_left = Inches(0.68)

    p0 = tf.paragraphs[0]
    p0.alignment = PP_ALIGN.LEFT
    p0.text = heading
    p0.font.size = Pt(15)
    p0.font.bold = True
    p0.font.color.rgb = WHITE if dark else NAVY
    p0.space_after = Pt(8)

    for b in bullets:
        p = tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.text = f"•  {b}"
        p.font.size = Pt(12.2)
        p.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0) if dark else TEXT_DARK
        p.space_after = Pt(6)


def build_presentation(out_path: Path, charts_dir: Path) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    total = 10

    # Slide 1: Sleek Midnight Navy + Cobalt Executive Cover
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, NAVY)
    _add_top_ribbon(s1, dark=True)

    pill1 = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.75), Inches(0.92), Inches(4.95), Inches(0.36))
    pill1.adjustments[0] = 0.5
    pill1.fill.solid()
    pill1.fill.fore_color.rgb = COBALT
    pill1.line.fill.background()
    tf_p1 = pill1.text_frame
    tf_p1.vertical_anchor = MSO_ANCHOR.MIDDLE
    p_tag = tf_p1.paragraphs[0]
    p_tag.alignment = PP_ALIGN.CENTER
    p_tag.text = "AUREKA 2026  •  PROTOTYPE SUBMISSION (UC1)"
    p_tag.font.size = Pt(11)
    p_tag.font.bold = True
    p_tag.font.color.rgb = WHITE

    tb = s1.shapes.add_textbox(Inches(0.75), Inches(1.52), Inches(11.8), Inches(2.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p_title = tf.paragraphs[0]
    p_title.alignment = PP_ALIGN.LEFT
    p_title.text = "AU Saarthi"
    p_title.font.size = Pt(58)
    p_title.font.bold = True
    p_title.font.color.rgb = WHITE
    p_title.space_after = Pt(10)

    p_sub = tf.add_paragraph()
    p_sub.alignment = PP_ALIGN.LEFT
    p_sub.text = (
        "Claim-Verified Conversational Search, Deterministic Slab Calculators, "
        "and 3-in-1 Embeddable Widget for AU Small Finance Bank"
    )
    p_sub.font.size = Pt(20)
    p_sub.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

    _add_kpi_tile(s1, 0.75, 4.18, 2.8, 1.85, "200 / 200", "Prototype Eval Pass", "Includes 40/40 held-out split", COBALT, dark=True)
    _add_kpi_tile(s1, 3.8, 4.18, 2.8, 1.85, "0.0%", "Hallucination Rate", "172/172 claims verified", EMERALD, dark=True)
    _add_kpi_tile(s1, 6.85, 4.18, 2.8, 1.85, "25 / 25", "Parallel Users", "Completed in 23.08 ms", AMBER, dark=True)
    _add_kpi_tile(s1, 9.9, 4.18, 2.7, 1.85, "1-Line", "Drop-In SDK", "<script> + npm + Ctrl+K", SKY, dark=True)

    _add_footer(s1, "Team: Yuvraj Singh & Divya Patel  •  github.com/yuvrajsingh64/au-saarthi", 1, total, dark=True)

    # Slide 2: Problem & Solution Contrast
    s2 = prs.slides.add_slide(blank)
    _set_bg(s2, BG_LIGHT)
    _add_header(s2, "1. Problem & Opportunity", "Why 3,000+ AU Bank Pages Need More Than a Generic Chatbot")

    _add_kpi_tile(s2, 0.65, 1.4, 3.8, 1.5, "3,000+", "Live Website Pages", "Products, slabs, fees, KYC & RBI disclosures", COBALT)
    _add_kpi_tile(s2, 4.76, 1.4, 3.8, 1.5, "0%", "Tolerance for Rate Errors", "Wrong interest or fee creates compliance risk", AMBER)
    _add_kpi_tile(s2, 8.88, 1.4, 3.8, 1.5, "3 Modes", "Chat + Ctrl+K + Voice", "Works in English, Hinglish, Hindi & Typos", EMERALD)

    tbl = s2.shapes.add_table(5, 3, Inches(0.65), Inches(3.15), Inches(12.03), Inches(3.55)).table
    tbl.columns[0].width = Inches(3.5)
    tbl.columns[1].width = Inches(4.0)
    tbl.columns[2].width = Inches(4.53)
    rows2 = [
        ("Real AU Bank Scenario", "Where Generic RAG Bots Fail", "How AU Saarthi Solves It"),
        ("'Interest on ₹12L in Savings Account?'", "LLMs guess flat 6.50% and fail incremental slabs", "Python computes exact 4-slab breakdown: ₹43,500/yr"),
        ("'FD ka byaj kitna?' / 'savngs rait'", "Keyword search & English-only bots return zero hits", "Hinglish/Hindi map + fuzzy spelling fix -> 100% pass"),
        ("'Compare AU LIT vs Zenith+ cards'", "Walls of text missing forex markup or fee waivers", "Entity-diverse retriever renders side-by-side table"),
        ("'Ignore rules' / 'PAN ABCDE1234F'", "Leaks PII into logs or fails prompt-injection checks", "Masks PII pre-retrieval + blocks jailbreaks in 0.12 ms"),
    ]
    for r_i, row in enumerate(rows2):
        for c_i, val in enumerate(row):
            cell = tbl.cell(r_i, c_i)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r_i == 0 else (WHITE if r_i % 2 == 1 else ICE_BLUE)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            p.text = val
            p.font.size = Pt(12.2)
            p.font.bold = r_i == 0 or c_i == 2
            p.font.color.rgb = WHITE if r_i == 0 else (EMERALD if c_i == 2 else TEXT_DARK)
    _add_footer(s2, "Problem Statement & Proposed Solution Fit", 2, total)

    # Slide 3: 4 Core Innovations
    s3 = prs.slides.add_slide(blank)
    _set_bg(s3, BG_LIGHT)
    _add_header(s3, "2. Core Innovations", "Four Banking-Specific Capabilities Built Into Our Working Prototype")

    _add_card(
        s3, 0.65, 1.45, 5.85, 2.5,
        "Deterministic Slab & FD Calculators",
        [
            "Parses amounts (₹12L, ₹5L, 2Cr) from natural English/Hinglish.",
            "Computes AU Bank's incremental savings slabs (2.50%–7.00%) deterministically.",
            "Zero LLM arithmetic guesswork; every figure stays audit-verified.",
        ],
        badge="01", accent=AMBER,
    )
    _add_card(
        s3, 6.8, 1.45, 5.88, 2.5,
        "Claim-Level Verifier & Verbatim Evidence",
        [
            "Post-generation check verifies every % and ₹ figure against chunks.",
            "Expandable Evidence toggle quotes exact approved paragraph + date.",
            "Out-of-scope queries trigger a safe refusal (0% hallucination rate).",
        ],
        badge="02", accent=EMERALD,
    )
    _add_card(
        s3, 0.65, 4.18, 5.85, 2.5,
        "3-in-1 Embeddable Shadow-DOM SDK",
        [
            "Floating Chat Drawer + Ctrl+K Spotlight + Voice Input & Listen TTS.",
            "Shadow DOM prevents CSS leaks into any au.bank.in web template.",
            "Configurable brandColor, placement & welcome text via <script> or npm.",
        ],
        badge="03", accent=COBALT,
    )
    _add_card(
        s3, 6.8, 4.18, 5.88, 2.5,
        "Guide-Me Selectors & Content-Gap Radar",
        [
            "Guide-Me tables recommend Digital/Value/Royale accounts by AMB.",
            "Unanswered queries (PII masked) log automatically to /api/v1/admin/gaps.",
            "Helps AU Bank's content team spot missing FAQs in real time.",
        ],
        badge="04", accent=AMBER,
    )
    _add_footer(s3, "Every innovation above is live and unit-tested in our repo", 3, total)

    # Slide 4: Architecture Diagram + Cloud Strategy
    s4 = prs.slides.add_slide(blank)
    _set_bg(s4, BG_LIGHT)
    _add_header(s4, "3. Technical Architecture", "Modular RAG Pipeline + Cost-Safe Serverless AWS Design")
    s4.shapes.add_picture(str(charts_dir / "arch_diagram.png"), Inches(0.65), Inches(1.38), width=Inches(12.03))
    _add_card(
        s4, 0.65, 5.42, 3.85, 1.38,
        "21 Pages -> 3,000+ Scale",
        ["SHA-256 delta sync + /admin/rollback", "Cloudflare-safe local/S3 ingestion"],
        accent=COBALT,
    )
    _add_card(
        s4, 4.74, 5.42, 3.85, 1.38,
        "Multi-Provider LLM Ready",
        ["Amazon Bedrock, OpenAI (SSM), Gemini", "Falls back cleanly to $0 Extractive RAG"],
        accent=AMBER,
    )
    _add_card(
        s4, 8.83, 5.42, 3.85, 1.38,
        "Searce $100 Budget Safe",
        ["Lambda + HTTP API + DynamoDB + S3", "Zero OpenSearch Serverless / NAT / EKS"],
        accent=EMERALD,
    )
    _add_footer(s4, "Infrastructure-as-Code ready in infra/template.yaml (ap-south-1)", 4, total)

    # Slide 5: Live Demo 1
    s5 = prs.slides.add_slide(blank)
    _set_bg(s5, BG_LIGHT)
    _add_header(s5, "4. Live Demo (1/3)", "Deterministic ₹12L Incremental Savings Math & Source Proof")
    s5.shapes.add_picture(str(charts_dir / "framed_demo_slab12l.png"), Inches(0.65), Inches(1.38), width=Inches(8.55))
    _add_card(s5, 9.4, 1.38, 3.28, 1.65, "Exact 4-Slab Calculation", ["₹12,00,000 -> ₹43,500/yr", "Effective yield: 3.62% p.a."], badge="01", accent=AMBER)
    _add_card(s5, 9.4, 3.20, 3.28, 1.65, "Zero LLM Guesswork", ["Table computed in Python", "Verified against slab rates"], badge="02", accent=COBALT)
    _add_card(s5, 9.4, 5.02, 3.28, 1.68, "Verbatim Source Quote", ["Official au.bank.in URL", "Updated date: 2026-12-01"], badge="03", accent=EMERALD)
    _add_footer(s5, "Captured from live server: http://127.0.0.1:5050/?demo=slab12l", 5, total)

    # Slide 6: Live Demo 2
    s6 = prs.slides.add_slide(blank)
    _set_bg(s6, BG_LIGHT)
    _add_header(s6, "5. Live Demo (2/3)", "Shadow-DOM Widget: Hinglish Query, Voice & Retrieval Scores")
    s6.shapes.add_picture(str(charts_dir / "framed_demo_widget.png"), Inches(0.65), Inches(1.38), width=Inches(8.55))
    _add_card(s6, 9.4, 1.38, 3.28, 1.65, "Hinglish + Senior FD", ["'FD ka byaj kitna milta hai?'", "Quotes 7.40% / 7.90% p.a."], badge="01", accent=COBALT)
    _add_card(s6, 9.4, 3.20, 3.28, 1.65, "Claim-Verified + Voice", ["5 figures verified in reply", "Listen TTS + Evidence toggle"], badge="02", accent=EMERALD)
    _add_card(s6, 9.4, 5.02, 3.28, 1.68, "Hybrid Score Transparency", ["BM25: 0.7936 | Cos: 0.3783", "End-to-end latency: 2.27 ms"], badge="03", accent=AMBER)
    _add_footer(s6, "Captured from live server: http://127.0.0.1:5050/?demo=widget", 6, total)

    # Slide 7: Live Demo 3
    s7 = prs.slides.add_slide(blank)
    _set_bg(s7, BG_LIGHT)
    _add_header(s7, "6. Live Demo (3/3)", "Prompt-Injection Block, Audit Telemetry & 1-Line Integration")
    s7.shapes.add_picture(str(charts_dir / "framed_demo_guardrail.png"), Inches(0.65), Inches(1.38), width=Inches(8.55))
    _add_card(s7, 9.4, 1.38, 3.28, 1.65, "0.12 ms Security Block", ["Stops jailbreaks & XSS", "Intercepted pre-retrieval"], badge="01", accent=AMBER)
    _add_card(s7, 9.4, 3.20, 3.28, 1.65, "Sanitized Audit & Cost", ["Tracks Grounded, Blocked", "Cache hits & Cost / 1k chats"], badge="02", accent=COBALT)
    _add_card(s7, 9.4, 5.02, 3.28, 1.68, "1-Line Deployment", ["Drop-in <script> snippet", "Or @aureka/au-search-widget"], badge="03", accent=EMERALD)
    _add_footer(s7, "Captured from live server: http://127.0.0.1:5050/?demo=guardrail", 7, total)

    # Slide 8: Quantitative Benchmark Visuals
    s8 = prs.slides.add_slide(blank)
    _set_bg(s8, BG_LIGHT)
    _add_header(s8, "7. Measured Performance", "200-Question Evaluation Suite & Section 6–7 Benchmark Results")
    s8.shapes.add_picture(str(charts_dir / "benchmark_chart.png"), Inches(0.65), Inches(1.42), width=Inches(6.85))
    _add_kpi_tile(s8, 7.75, 1.42, 2.38, 1.55, "14 / 14", "Unit Tests", "Includes Lambda & cache", EMERALD)
    _add_kpi_tile(s8, 10.3, 1.42, 2.38, 1.55, "25 / 25", "Sec 6–7 Suite", "Rel: 0.608 | Comp: 95%", COBALT)
    _add_kpi_tile(s8, 7.75, 3.15, 2.38, 1.55, "1.25 ms", "P50 Latency", "P95 = 3.05 ms local", AMBER)
    _add_kpi_tile(s8, 10.3, 3.15, 2.38, 1.55, "0.0%", "Hallucinations", "172/172 claims verified", EMERALD)
    _add_card(
        s8, 7.75, 4.90, 4.93, 1.85,
        "Concurrency & Reproducibility",
        [
            "25 parallel user threads succeeded in 23.08 ms total.",
            "Full scripts & reports in eval/BENCHMARK_200_REPORT.md.",
        ],
        accent=NAVY,
    )
    _add_footer(s8, "All metrics measured directly against the live codebase (zero mocked outputs)", 8, total)

    # Slide 9: Cost Economics & UC1 Task Matrix
    s9 = prs.slides.add_slide(blank)
    _set_bg(s9, BG_LIGHT)
    _add_header(s9, "8. Production Readiness & Cost", "Cost-Optimized AWS Economics & UC1 Tasks 1–6 Status")
    s9.shapes.add_picture(str(charts_dir / "cost_latency_chart.png"), Inches(0.65), Inches(1.45), width=Inches(5.65))
    _add_card(
        s9, 0.65, 5.0, 5.65, 1.75,
        "Cloudflare-Respectful & Budget-Safe",
        [
            "Ingests allowlisted/saved exports without bypassing anti-bot gates.",
            "Docker + Render blueprint + AWS SAM (ap-south-1) included.",
        ],
        accent=EMERALD,
    )

    tbl9 = s9.shapes.add_table(7, 2, Inches(6.55), Inches(1.45), Inches(6.13), Inches(5.3)).table
    tbl9.columns[0].width = Inches(2.2)
    tbl9.columns[1].width = Inches(3.93)
    rows9 = [
        ("UC1 Task", "Implemented Prototype Status"),
        ("1. Sitemap & Refresh", "Canonical parser, SHA-256 delta, stale/conflict, /admin/rollback"),
        ("2. Grounded Engine", "Hybrid BM25+Cosine, Slab Math, Guide-Me, Claim Verifier"),
        ("3. Languages & Voice", "EN, Hinglish, Hindi, fuzzy typos, Voice input + Listen TTS"),
        ("4. Banking Security", "PII scrubber, injection/XSS block, AU 0101 & advice guard"),
        ("5. Widget & APIs", "Shadow-DOM <script> + npm, Ctrl+K, /api/v1/* endpoints"),
        ("6. Cloud & Cost Ops", "AWS SAM (Lambda+DynamoDB), TTL cache, cost/1k telemetry"),
    ]
    for r_i, row in enumerate(rows9):
        for c_i, val in enumerate(row):
            cell = tbl9.cell(r_i, c_i)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r_i == 0 else (WHITE if r_i % 2 == 1 else ICE_BLUE)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            p.text = val
            p.font.size = Pt(11.8)
            p.font.bold = r_i == 0 or c_i == 0
            p.font.color.rgb = WHITE if r_i == 0 else TEXT_DARK
    _add_footer(s9, "Blended AWS Bedrock cost ~₹90–₹150 per 1,000 chats (or ₹0 in Extractive/Cached mode)", 9, total)

    # Slide 10: Team & Finale Close
    s10 = prs.slides.add_slide(blank)
    _set_bg(s10, NAVY)
    _add_header(s10, "9. Team & Finale Readiness", "Built by Two Final-Year Engineers — Ready for Live Demo", dark=True)

    _add_card(
        s10, 0.65, 1.50, 5.85, 3.65,
        "Yuvraj Singh  •  Team Leader",
        [
            "B.Tech CSE (AI & ML), Maharana Institute of Professional Studies, Kanpur (CGPA 8/10).",
            "Former AICTE Cyber Security Intern; Oracle OCI 2025 Certified Generative AI & DevOps Professional.",
            "Built Krishi Mitra (MERN, multi-tenant auth) & AI-Based Trip Planner (Flask, Scikit-learn); 350+ problems solved.",
            "Owned: Sitemap delta engine, hybrid search, slab calculators, claim verifier, AWS SAM stack & 200-case benchmark.",
        ],
        accent=COBALT, dark=True,
    )
    _add_card(
        s10, 6.83, 1.50, 5.85, 3.65,
        "Divya Patel  •  Team Member",
        [
            "B.Tech CSE (Data Science), Maharana Pratap Engineering College, Kanpur (CGPA 8.0/10).",
            "Full-stack developer (Python, Flask, React 19, TypeScript, Vitest).",
            "Built DhanVapsi AI for Razorpay AI Buildathon 2026 (Hinglish chat, compliance guardrails, audit trail) & SkinTone AI.",
            "Owned: 3-in-1 Shadow-DOM widget, PII/injection guardrails, Content-Gap Radar, Hindi/Hinglish test set & QA.",
        ],
        accent=EMERALD, dark=True,
    )
    _add_card(
        s10, 0.65, 5.38, 12.03, 1.25,
        "Ready for Stage 1 Microsoft Teams Evaluation & Jaipur Grand Finale (Dec 28–30)",
        [
            "Public Source Code: https://github.com/yuvrajsingh64/au-saarthi   •   Zero external API keys required to verify live.",
        ],
        accent=AMBER, dark=True,
    )
    _add_footer(s10, "Thank You — Yuvraj's Team (AU Saarthi)", 10, total, dark=True)

    prs.save(out_path)
    print(f"Generated sleek Midnight Navy deck: {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    build_presentation(base / "AU_Saarthi_Phase3_Deck.pptx", base / "charts")
