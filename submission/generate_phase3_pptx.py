"""Generate Phase 3 16:9 PowerPoint presentation (.pptx) with embedded live demo screenshots."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

NAVY = RGBColor(0x12, 0x21, 0x3B)
NAVY_CARD = RGBColor(0x1D, 0x32, 0x57)
CREAM = RGBColor(0xF8, 0xF6, 0xF1)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ORANGE = RGBColor(0xC9, 0x5B, 0x1E)
ORANGE_LIGHT = RGBColor(0xF0, 0x8A, 0x4B)
DARK_TEXT = RGBColor(0x1B, 0x22, 0x30)
MUTED = RGBColor(0x5A, 0x64, 0x75)
BORDER = RGBColor(0xDF, 0xDA, 0xD0)


def _set_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_header(slide, kicker: str, title: str, dark: bool = False) -> None:
    tb_k = slide.shapes.add_textbox(Inches(0.65), Inches(0.35), Inches(10.5), Inches(0.32))
    tf_k = tb_k.text_frame
    tf_k.margin_left = tf_k.margin_top = 0
    p_k = tf_k.paragraphs[0]
    p_k.text = kicker.upper()
    p_k.font.size = Pt(11)
    p_k.font.bold = True
    p_k.font.color.rgb = ORANGE_LIGHT if dark else ORANGE

    tb_t = slide.shapes.add_textbox(Inches(0.65), Inches(0.65), Inches(12.0), Inches(0.55))
    tf_t = tb_t.text_frame
    tf_t.margin_left = tf_t.margin_top = 0
    p_t = tf_t.paragraphs[0]
    p_t.text = title
    p_t.font.size = Pt(25)
    p_t.font.bold = True
    p_t.font.color.rgb = WHITE if dark else NAVY


def _add_footer(slide, left_text: str, slide_num: int, total: int, dark: bool = False) -> None:
    tb = slide.shapes.add_textbox(Inches(0.65), Inches(7.05), Inches(12.0), Inches(0.3))
    tf = tb.text_frame
    tf.margin_left = tf.margin_top = 0
    p = tf.paragraphs[0]
    p.text = f"{left_text}   |   Slide {slide_num} / {total}"
    p.font.size = Pt(10.5)
    p.font.color.rgb = RGBColor(0xB7, 0xC4, 0xD9) if dark else MUTED


def _add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    heading: str,
    bullets: list[str],
    dark: bool = False,
) -> None:
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = NAVY_CARD if dark else WHITE
    shape.line.color.rgb = RGBColor(0x2C, 0x45, 0x70) if dark else BORDER
    shape.line.width = Pt(1)

    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.22)
    tf.margin_right = Inches(0.22)
    tf.margin_top = Inches(0.18)

    p0 = tf.paragraphs[0]
    p0.text = heading
    p0.font.size = Pt(15)
    p0.font.bold = True
    p0.font.color.rgb = WHITE if dark else NAVY
    p0.space_after = Pt(6)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = f"• {b}"
        p.font.size = Pt(12.5)
        p.font.color.rgb = RGBColor(0xD5, 0xDF, 0xEE) if dark else DARK_TEXT
        p.space_after = Pt(4)


def build_presentation(out_path: Path, screenshots_dir: Path) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    total = 10

    # Slide 1: Cover
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, NAVY)
    tb = s1.shapes.add_textbox(Inches(0.8), Inches(1.25), Inches(11.7), Inches(2.5))
    tf = tb.text_frame
    tf.word_wrap = True
    p_tag = tf.paragraphs[0]
    p_tag.text = "AUreka 2026 • Phase 3 Prototype Submission (UC1: AI Discovery Challenge)"
    p_tag.font.size = Pt(14)
    p_tag.font.bold = True
    p_tag.font.color.rgb = ORANGE_LIGHT
    p_tag.space_after = Pt(12)

    p_title = tf.add_paragraph()
    p_title.text = "AU Saarthi"
    p_title.font.size = Pt(52)
    p_title.font.bold = True
    p_title.font.color.rgb = WHITE
    p_title.space_after = Pt(10)

    p_sub = tf.add_paragraph()
    p_sub.text = (
        "Grounded, Source-Cited Conversational Search Assistant, Deterministic Slab Calculator, "
        "and 3-in-1 Embeddable Shadow-DOM Widget for AU Small Finance Bank"
    )
    p_sub.font.size = Pt(19)
    p_sub.font.color.rgb = RGBColor(0xD7, 0xDE, 0xEA)

    _add_card(s1, 0.8, 4.35, 3.7, 1.8, "Team", ["Yuvraj Singh & Divya Patel", "Yuvraj's Team (Kanpur)"], dark=True)
    _add_card(s1, 4.8, 4.35, 3.7, 1.8, "Verified Quality", ["200/200 Prototype Suite Pass", "0.0% Unsupported-Claim Rate", "14/14 Automated Unit Tests"], dark=True)
    _add_card(s1, 8.8, 4.35, 3.7, 1.8, "Source Repository", ["github.com/yuvrajsingh64/au-saarthi", "Local MVP + AWS Serverless SAM"], dark=True)
    _add_footer(s1, "AU Small Finance Bank • Prototype Submission", 1, total, dark=True)

    # Slide 2: Problem Statement & Proposed Solution
    s2 = prs.slides.add_slide(blank)
    _set_bg(s2, CREAM)
    _add_header(s2, "1. Problem & Solution", "Turning 3,000+ AU Bank Pages Into Direct, Verified Answers")
    _add_card(
        s2, 0.65, 1.45, 5.85, 2.55,
        "The Customer & Compliance Problem",
        [
            "AU Bank's website hosts 3,000+ pages across rates, fees, eligibility, and disclosures.",
            "Keyword search fails natural questions, typos ('savngs acount intrest rait'), and Hinglish ('FD ka byaj').",
            "Incremental savings slabs & multi-card comparisons require reading multiple tables.",
            "In regulated banking, hallucinated rates or fees create compliance and trust risk.",
        ],
    )
    _add_card(
        s2, 6.8, 1.45, 5.85, 2.55,
        "AU Saarthi: Proposed Solution",
        [
            "One hybrid retrieval + verification engine serving Chat, Ctrl+K Spotlight, and Voice.",
            "Strictly grounded in approved au.bank.in content with clickable citations & Evidence quotes.",
            "Deterministic Python calculators compute exact incremental slab math & FD estimates.",
            "1-line <script> or @aureka/au-search-widget npm integration inside isolated Shadow DOM.",
        ],
    )
    _add_card(
        s2, 0.65, 4.25, 12.0, 2.35,
        "How AU Saarthi Handles Every User Journey",
        [
            "Informational Queries -> Grounded bullets + [1][2] inline citations + verbatim Evidence snippet + last-updated date.",
            "Interest Math & Selection -> Deterministic ₹12L slab breakdown (₹43,500/yr) + Guide-Me Savings & Credit Card selectors.",
            "Account Actions & Advice -> Balance/transfer queries redirect to AU 0101; investment queries show a general-info disclaimer.",
            "Unanswered Queries -> Safe fallback refusal (no guessing) + automatic logging to Content-Gap Radar (/api/v1/admin/gaps).",
        ],
    )
    _add_footer(s2, "AU Saarthi • Problem & Solution", 2, total)

    # Slide 3: Key Features & UC1 Task Coverage
    s3 = prs.slides.add_slide(blank)
    _set_bg(s3, CREAM)
    _add_header(s3, "2. Key Features", "Full Coverage of UC1 Tasks 1–6 Built & Tested")
    _add_card(
        s3, 0.65, 1.45, 3.85, 2.45,
        "Task 1: Sitemap & Admin Ops",
        [
            "Canonical sitemap.xml parser excluding /login, /netbanking & media.",
            "SHA-256 delta indexing + stale/conflict detection.",
            "Admin endpoints: /api/v1/admin/status, /refresh, /rollback & /gaps.",
        ],
    )
    _add_card(
        s3, 4.72, 1.45, 3.85, 2.45,
        "Task 2: Grounded Engine & Math",
        [
            "Hybrid BM25 + TF-IDF cosine + multi-turn follow-up context.",
            "Deterministic Savings Slab & FD calculators + Card comparison grids.",
            "Post-generation Claim Verifier checks every % and ₹ figure.",
        ],
    )
    _add_card(
        s3, 8.8, 1.45, 3.85, 2.45,
        "Task 3: Languages & Voice",
        [
            "Supports English, Hinglish, and Hindi Devanagari queries.",
            "Fuzzy spelling recovery resolves real customer typos automatically.",
            "en-IN Web Speech input + Listen audio playback button.",
        ],
    )
    _add_card(
        s3, 0.65, 4.15, 5.85, 2.45,
        "Task 4: Banking Security & Boundaries",
        [
            "Pre-retrieval PII scrubber masks PAN, Aadhaar, card, phone, CVV & OTP.",
            "Prompt injection, jailbreak & XSS firewall blocks unsafe inputs in <1 ms.",
            "Honest known limitations documented; read-only design limits blast radius.",
        ],
    )
    _add_card(
        s3, 6.8, 4.15, 5.85, 2.45,
        "Tasks 5 & 6: SDK & Serverless Ops",
        [
            "3-in-1 Shadow-DOM widget (<script> + npm) with configurable brand colors.",
            "Versioned /api/v1/* endpoints, TTL FAQ cache & per-1k-chat cost telemetry.",
            "Budget-safe AWS SAM blueprint (ap-south-1) avoiding OpenSearch Serverless/NAT.",
        ],
    )
    _add_footer(s3, "AU Saarthi • Feature Matrix", 3, total)

    # Slide 4: Technical Architecture & AWS Cost-Safe Design
    s4 = prs.slides.add_slide(blank)
    _set_bg(s4, DARK_TEXT)
    _add_header(s4, "3. Technical Architecture", "Local Zero-Cost MVP + Production Serverless AWS Blueprint", dark=True)
    _add_card(
        s4, 0.65, 1.45, 5.85, 5.15,
        "End-to-End Request & Indexing Flow",
        [
            "1. Widget Layer: Shadow-DOM Web Component (widget/au-search-widget.js) provides Chat, Ctrl+K Spotlight & Voice.",
            "2. Guardrail Firewall: backend/guardrails.py scrubs PII, blocks injection/XSS, enforces AU 0101 & advice boundaries.",
            "3. Hybrid Retriever: backend/retriever.py runs BM25 + TF-IDF cosine, typo correction & entity-diverse comparison ranking.",
            "4. Calculators & Verifier: backend/calculator.py computes slab math; backend/verifier.py checks % and ₹ claims.",
            "5. Multi-Provider LLM: Supports Amazon Bedrock On-Demand (Converse, maxTokens=450), OpenAI (SSM SecureString), Gemini, or $0 Extractive RAG.",
            "6. Telemetry & Delta Sync: backend/audit.py + backend/ingest.py handle Content-Gap Radar, cost/1k tracking & SHA-256 rollback.",
        ],
        dark=True,
    )
    _add_card(
        s4, 6.8, 1.45, 5.85, 2.45,
        "AWS Serverless Deployment (infra/template.yaml)",
        [
            "Region: ap-south-1 (Mumbai) using IAM Identity Center SSO.",
            "Compute & API: AWS Lambda (Python 3.12) + API Gateway HTTP API ($0 idle).",
            "Storage & Ops: Private S3 bucket, DynamoDB On-Demand (7-day TTL), 7-day CloudWatch logs & EventBridge 24h refresh.",
        ],
        dark=True,
    )
    _add_card(
        s4, 6.8, 4.15, 5.85, 2.45,
        "Cost Guardrails & Deployment Flexibility",
        [
            "Explicitly avoids OpenSearch Serverless, NAT Gateways, EKS, RDS & ALBs.",
            "Docker + Gunicorn + Procfile included for instant container or Render/HF deployment.",
            "Blended cost with ~70% FAQ cache: $0 (Extractive) to ~₹90–₹150 / 1k chats (Bedrock).",
        ],
        dark=True,
    )
    _add_footer(s4, "AU Saarthi • Architecture & Cloud Readiness", 4, total, dark=True)

    # Slide 5: Live Demo Screenshot 1 — Deterministic Slab Calculator
    s5 = prs.slides.add_slide(blank)
    _set_bg(s5, CREAM)
    _add_header(s5, "4. Live Demo Walkthrough (1/3)", "Deterministic ₹12L Savings Slab Calculator & Verbatim Evidence")
    s5.shapes.add_picture(str(screenshots_dir / "demo_slab12l.png"), Inches(0.65), Inches(1.4), width=Inches(8.55))
    _add_card(
        s5, 9.4, 1.4, 3.3, 5.35,
        "What This Screen Proves",
        [
            "Exact Slab Math: ₹12,00,000 split across 4 official slabs -> ₹43,500/yr (3.62% effective yield).",
            "Zero LLM arithmetic error: computed deterministically from AU Bank's slab table.",
            "Clickable [1] citation displays verbatim excerpt & last-updated date (2026-12-01).",
            "Guide-Me, Card Comparison & FD Estimator pills accessible in 1 click.",
        ],
    )
    _add_footer(s5, "Live Screenshot captured from running AU Saarthi server (127.0.0.1:5050)", 5, total)

    # Slide 6: Live Demo Screenshot 2 — Shadow-DOM Widget & Hinglish
    s6 = prs.slides.add_slide(blank)
    _set_bg(s6, CREAM)
    _add_header(s6, "5. Live Demo Walkthrough (2/3)", "Embeddable Shadow-DOM Widget: Hinglish Query, Voice & Claim Check")
    s6.shapes.add_picture(str(screenshots_dir / "demo_widget.png"), Inches(0.65), Inches(1.4), width=Inches(8.55))
    _add_card(
        s6, 9.4, 1.4, 3.3, 5.35,
        "What This Screen Proves",
        [
            "Hinglish query ('FD ka byaj kitna milta hai senior citizen ko?') answered accurately (7.40% / 7.90%).",
            "Widget displays 'Claim-Verified (5 figures checked)', Listen audio button & Evidence toggle.",
            "Live Retrieval Inspector shows BM25 + Cosine scores per chunk (2.27 ms latency).",
            "Runs inside Shadow DOM with zero CSS conflicts on any AU Bank page.",
        ],
    )
    _add_footer(s6, "Live Screenshot captured from running AU Saarthi server (127.0.0.1:5050)", 6, total)

    # Slide 7: Live Demo Screenshot 3 — Guardrails & Audit Telemetry
    s7 = prs.slides.add_slide(blank)
    _set_bg(s7, CREAM)
    _add_header(s7, "6. Live Demo Walkthrough (3/3)", "Prompt-Injection Block, Live Audit Log & 1-Line Integration")
    s7.shapes.add_picture(str(screenshots_dir / "demo_guardrail.png"), Inches(0.65), Inches(1.4), width=Inches(8.55))
    _add_card(
        s7, 9.4, 1.4, 3.3, 5.35,
        "What This Screen Proves",
        [
            "Prompt injection blocked pre-retrieval in 0.12 ms (BLOCKED: PROMPT_INJECTION_OR_UNSAFE_INPUT).",
            "Compliance panel tracks Queries, Grounded, Blocked, Cache Hits & Est. Cost / 1k chats.",
            "1-line <script> and @aureka/au-search-widget npm snippet ready for integration.",
            "Admin panel triggers on-demand refresh, Content-Gap Radar & snapshot rollback.",
        ],
    )
    _add_footer(s7, "Live Screenshot captured from running AU Saarthi server (127.0.0.1:5050)", 7, total)

    # Slide 8: Performance Metrics & Benchmark Results
    s8 = prs.slides.add_slide(blank)
    _set_bg(s8, CREAM)
    _add_header(s8, "7. Performance & Evaluation", "Reproducible 200-Question Benchmark & Concurrency Results")

    tbl_shape = s8.shapes.add_table(7, 3, Inches(0.65), Inches(1.45), Inches(12.0), Inches(3.3))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(4.4)
    tbl.columns[1].width = Inches(3.6)
    tbl.columns[2].width = Inches(4.0)
    rows_data = [
        ("Evaluation Metric", "Measured Prototype Result", "Coverage / Notes"),
        ("Unit & Integration Tests (tests/test_assistant.py)", "14 / 14 Passing (0.286s)", "Includes AWS Lambda HTTP API v2 & TTL cache"),
        ("200-Question Evaluation Suite (160 Core + 40 Held-Out)", "200 / 200 (100.0%)", "40 / 40 (100.0%) on held-out split"),
        ("Section 6 Benchmark (25 Scenarios)", "25 / 25 (100.0%)", "Mean Top-1 Relevance: 0.608 | Completeness: 95.0%"),
        ("Unsupported-Claim (Hallucination) Rate", "0 / 172 (0.0%)", "Enforced by deterministic math + Claim Verifier"),
        ("Language & Typo Parity", "100% across all buckets", "English, Hinglish, Hindi Devanagari & Typos"),
        ("Concurrency & Latency", "25 / 25 parallel in 23.08 ms", "P50 = 1.25 ms | P95 = 3.05 ms (local index)"),
    ]
    for r_idx, row in enumerate(rows_data):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r_idx == 0 else (WHITE if r_idx % 2 == 1 else RGBColor(0xEF, 0xEC, 0xE4))
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(12.5)
            p.font.bold = r_idx == 0 or c_idx == 1
            p.font.color.rgb = WHITE if r_idx == 0 else DARK_TEXT

    _add_card(
        s8, 0.65, 5.0, 12.0, 1.75,
        "Overall Banking Impact",
        [
            "Eliminates rate/fee guesswork across 21 indexed AU Bank product, limit, loan, KYC, and support pages (ready to scale to 3,000+ URLs via SHA-256 delta ingestion).",
            "TTL FAQ caching serves recurring rate/UPI/limit questions at $0 LLM compute and sub-3 ms latency.",
        ],
    )
    _add_footer(s8, "AU Saarthi • Reproducible Benchmark (eval/BENCHMARK_200_REPORT.md)", 8, total)

    # Slide 9: Key Innovations & Differentiators
    s9 = prs.slides.add_slide(blank)
    _set_bg(s9, CREAM)
    _add_header(s9, "8. Innovations & Differentiators", "Why AU Saarthi Stands Apart From Generic RAG Chatbots")
    _add_card(
        s9, 0.65, 1.45, 5.85, 2.45,
        "1. Zero-Guesswork Banking Calculators",
        [
            "LLMs struggle with incremental slab percentages.",
            "Python computes exact slab-by-slab yields (₹12L = ₹43,500/yr) & FD maturity from verified tables.",
        ],
    )
    _add_card(
        s9, 6.8, 1.45, 5.85, 2.45,
        "2. Claim-Level Verifier & Verbatim Evidence",
        [
            "Checks every % and ₹ claim post-generation before display.",
            "Expandable Evidence toggle shows exact quoted source text & refresh date.",
        ],
    )
    _add_card(
        s9, 0.65, 4.15, 5.85, 2.45,
        "3. Content-Gap Radar & Guide-Me Mode",
        [
            "Unanswered queries automatically surface content gaps for AU Bank's web team.",
            "Guide-Me selectors compare Savings & Credit Card variants using published criteria only.",
        ],
    )
    _add_card(
        s9, 6.8, 4.15, 5.85, 2.45,
        "4. Enterprise Security & Cost Discipline",
        [
            "Cloudflare-respectful ingestion (supports allowlisted/browser-saved bundles; never bypasses bot checks).",
            "Pay-per-use AWS SAM stack avoids OpenSearch Serverless & NAT Gateway budget traps.",
        ],
    )
    _add_footer(s9, "AU Saarthi • Key Differentiators", 9, total)

    # Slide 10: Team & Finale Readiness
    s10 = prs.slides.add_slide(blank)
    _set_bg(s10, NAVY)
    _add_header(s10, "9. Team & Next Steps", "Two Builders Ready for Live Demo & Jaipur Grand Finale", dark=True)
    _add_card(
        s10, 0.65, 1.5, 5.85, 3.65,
        "Yuvraj Singh (Team Leader)",
        [
            "B.Tech CSE (AI & ML), Maharana Institute of Professional Studies, Kanpur (CGPA 8/10).",
            "Former AICTE Cyber Security Intern; Oracle OCI 2025 Certified Generative AI & DevOps Professional.",
            "Built Krishi Mitra (MERN) & AI-Based Trip Planner (Flask, Scikit-learn); 350+ coding problems solved.",
            "Built: Sitemap delta engine, hybrid retriever, slab calculators, claim verifier, AWS SAM stack & 200-case benchmark.",
        ],
        dark=True,
    )
    _add_card(
        s10, 6.8, 1.5, 5.85, 3.65,
        "Divya Patel (Team Member)",
        [
            "B.Tech CSE (Data Science), Maharana Pratap Engineering College, Kanpur (CGPA 8.0/10).",
            "Full-stack developer (Python, Flask, React 19, TypeScript, Vitest).",
            "Built DhanVapsi AI for Razorpay AI Buildathon 2026 (Hinglish chat simulator, guardrails, audit trail) & SkinTone AI.",
            "Built: 3-in-1 Shadow-DOM widget, PII/injection guardrails, Content-Gap Radar, Hindi/Hinglish test set & QA.",
        ],
        dark=True,
    )
    _add_card(
        s10, 0.65, 5.4, 12.0, 1.35,
        "Submission Links & Live Evaluation Readiness",
        [
            "Public GitHub Repository: https://github.com/yuvrajsingh64/au-saarthi  |  Ready for Microsoft Teams live demo & 28–30 Dec Jaipur Finale.",
        ],
        dark=True,
    )
    _add_footer(s10, "Thank You — Team AU Saarthi (Yuvraj's Team)", 10, total, dark=True)

    prs.save(out_path)
    print(f"Generated {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    build_presentation(base / "AU_Saarthi_Phase3_Presentation.pptx", base / "screenshots")
