"""Generate 300-DPI charts, architecture diagram, and browser-framed screenshots for Phase 3 PPTX."""

from __future__ import annotations

from pathlib import Path

import matplotlib.patches as patches
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent / "charts"
SHOT_DIR = Path(__file__).resolve().parent / "screenshots"

AU_PURPLE = "#5B1F69"
AU_DARK = "#3A0F44"
AU_ORANGE = "#F37021"
GREEN = "#15803D"
SLATE = "#1F2937"
LIGHT_BG = "#FAF8FC"


def make_architecture_diagram() -> Path:
    fig, ax = plt.subplots(figsize=(11.8, 3.85), dpi=300)
    fig.patch.set_facecolor(LIGHT_BG)
    ax.set_facecolor(LIGHT_BG)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4.1)
    ax.axis("off")

    def box(x, y, w, h, title, sub, fill, edge, text_c="white", sub_c="#F3E8F8"):
        rect = patches.FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.14",
            facecolor=fill, edgecolor=edge, linewidth=1.8,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center", fontsize=10.5, fontweight="bold", color=text_c)
        ax.text(x + w / 2, y + h * 0.30, sub, ha="center", va="center", fontsize=8.3, color=sub_c)

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=AU_PURPLE, lw=1.8))

    # Top Online Flow
    ax.text(0.2, 3.82, "ONLINE QUERY PIPELINE (Sub-3 ms Local / Serverless AWS Lambda + HTTP API)", fontsize=9, fontweight="bold", color=AU_DARK)
    box(0.2, 2.45, 2.0, 1.15, "1. Shadow-DOM SDK", "Chat • Ctrl+K • Voice\n<script> & npm package", AU_DARK, AU_DARK)
    box(2.55, 2.45, 2.15, 1.15, "2. Guardrail Firewall", "PII Mask • Injection/XSS\nAdvice & AU 0101 Check", "#FFFFFF", AU_ORANGE, SLATE, "#5A4F63")
    box(5.05, 2.45, 2.25, 1.15, "3. Hybrid Retriever", "BM25 + TF-IDF Cosine\nTypos • Hinglish • Hindi", "#FFFFFF", AU_PURPLE, SLATE, "#5A4F63")
    box(7.65, 2.45, 2.15, 1.15, "4. Math & Synthesis", "Slab & FD Calculators\nBedrock / OpenAI / $0 RAG", "#FFFFFF", AU_PURPLE, SLATE, "#5A4F63")
    box(10.15, 2.45, 1.65, 1.15, "5. Claim Verifier", "Checks % & ₹ Claims\n[1][2] Evidence Quote", GREEN, GREEN)

    arrow(2.26, 3.02, 2.49, 3.02)
    arrow(4.76, 3.02, 4.99, 3.02)
    arrow(7.36, 3.02, 7.59, 3.02)
    arrow(9.86, 3.02, 10.09, 3.02)

    # Bottom Data, Admin & Cloud Ops
    ax.text(0.2, 1.62, "INDEXING, CACHE & SERVERLESS OPS (ap-south-1)", fontsize=8.8, fontweight="bold", color=AU_DARK)
    box(0.2, 0.2, 3.65, 1.18, "Sitemap & SHA-256 Delta Engine", "21 Verified Pages (Scales to 3,000+ URLs)\nStale/Conflict Check • /admin/refresh & rollback", "#F2E9F7", AU_PURPLE, AU_DARK, "#4B3F54")
    box(4.2, 0.2, 3.65, 1.18, "TTL FAQ Cache & Content-Gap Radar", "Repeated FAQs served at $0 LLM cost\nUnanswered queries logged to /admin/gaps", "#FFF4EC", AU_ORANGE, "#7C2D12", "#6B4226")
    box(8.2, 0.2, 3.6, 1.18, "AWS Budget-Safe Serverless Stack", "Lambda + HTTP API + Private S3 + DynamoDB\nNo OpenSearch Serverless / NAT / EKS / RDS", "#ECFDF5", GREEN, "#14532D", "#166534")

    arrow(3.55, 1.44, 5.25, 2.38)
    arrow(6.18, 2.38, 6.02, 1.44)
    arrow(10.85, 2.38, 10.1, 1.44)

    out = OUT_DIR / "arch_diagram.png"
    plt.tight_layout(pad=0.2)
    fig.savefig(out, dpi=300, facecolor=LIGHT_BG)
    plt.close(fig)
    return out


def make_benchmark_chart() -> Path:
    fig, ax = plt.subplots(figsize=(6.4, 3.9), dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    labels = [
        "Held-Out Split (40)",
        "Security & PII (10)",
        "Out-of-Scope Refusal (18)",
        "Typos & Colloquial (18)",
        "Hindi Devanagari (18)",
        "Hinglish (18)",
        "Calculators & Math (10)",
        "English Core (108)",
    ]
    values = [100, 100, 100, 100, 100, 100, 100, 100]
    colors = [AU_ORANGE, GREEN, AU_PURPLE, AU_PURPLE, AU_PURPLE, AU_PURPLE, AU_ORANGE, AU_DARK]

    bars = ax.barh(labels, values, color=colors, height=0.62)
    ax.set_xlim(0, 114)
    ax.set_xlabel("Pass Rate (%)", fontsize=9.5, fontweight="bold", color=SLATE)
    ax.set_title("200-Question Benchmark: 100% Pass Across All Buckets", fontsize=10, fontweight="bold", color=AU_DARK, pad=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.tick_params(axis="both", labelsize=8.5)

    for bar in bars:
        ax.text(bar.get_width() + 1.5, bar.get_y() + bar.get_height() / 2, "100%", va="center", fontsize=8.5, fontweight="bold", color=AU_DARK)

    out = OUT_DIR / "benchmark_chart.png"
    plt.tight_layout(pad=0.35)
    fig.savefig(out, dpi=300, facecolor="#FFFFFF")
    plt.close(fig)
    return out


def make_cost_chart() -> Path:
    fig, ax = plt.subplots(figsize=(5.6, 3.3), dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    modes = ["Extractive RAG\n+ TTL Cache", "Serverless AWS +\nBedrock (70% Cache)", "Uncached LLM\n(No Cache)"]
    costs = [0.0, 120.0, 420.0]
    colors = [GREEN, AU_ORANGE, "#94A3B8"]

    bars = ax.bar(modes, costs, color=colors, width=0.52)
    ax.set_ylim(0, 500)
    ax.set_ylabel("Est. Cost per 1,000 Chats (INR)", fontsize=9, fontweight="bold", color=SLATE)
    ax.set_title("Cost Optimization via TTL Cache & Deterministic Math", fontsize=10, fontweight="bold", color=AU_DARK, pad=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.tick_params(axis="both", labelsize=8.5)

    labels_txt = ["₹0 / 1k", "~₹90–₹150 / 1k", "~₹420+ / 1k"]
    for bar, txt in zip(bars, labels_txt):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 14, txt, ha="center", fontsize=8.5, fontweight="bold", color=AU_DARK)

    out = OUT_DIR / "cost_latency_chart.png"
    plt.tight_layout(pad=0.35)
    fig.savefig(out, dpi=300, facecolor="#FFFFFF")
    plt.close(fig)
    return out


def frame_screenshot(src_name: str, url_label: str) -> Path:
    src = Image.open(SHOT_DIR / src_name).convert("RGB")
    w, h = src.size
    bar_h = 44
    pad = 4
    canvas = Image.new("RGB", (w + pad * 2, h + bar_h + pad * 2), "#D8CCE0")
    draw = ImageDraw.Draw(canvas)

    # Top browser chrome bar
    draw.rectangle([pad, pad, w + pad, pad + bar_h], fill="#2E1036")
    draw.ellipse([18, 17, 30, 29], fill="#EF4444")
    draw.ellipse([38, 17, 50, 29], fill="#F59E0B")
    draw.ellipse([58, 17, 70, 29], fill="#22C55E")
    draw.rounded_rectangle([92, 11, w - 16, 36], radius=6, fill="#451B50")
    draw.text((106, 17), url_label, fill="#F3E8F8", font=ImageFont.load_default())

    canvas.paste(src, (pad, pad + bar_h))
    out = OUT_DIR / f"framed_{src_name}"
    canvas.save(out, quality=95)
    return out


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(make_architecture_diagram())
    print(make_benchmark_chart())
    print(make_cost_chart())
    print(frame_screenshot("demo_slab12l.png", "http://127.0.0.1:5050  —  AU Saarthi: Incremental Slab Calculator"))
    print(frame_screenshot("demo_widget.png", "http://127.0.0.1:5050  —  AU Saarthi: Shadow-DOM Widget & Hinglish"))
    print(frame_screenshot("demo_guardrail.png", "http://127.0.0.1:5050  —  AU Saarthi: Guardrails & Audit Telemetry"))
