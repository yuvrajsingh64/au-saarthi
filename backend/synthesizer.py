"""Citation-enforced grounded response synthesizer with deterministic calculators & claim verification."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence

from backend.calculator import StructuredCard, maybe_build_structured_card
from backend.retriever import RetrievedChunk
from backend.verifier import VerificationReport, verify_response

FOLLOW_UP_SUGGESTIONS: Dict[str, List[str]] = {
    "Savings Accounts": [
        "Calculate annual interest on ₹12 Lakh in AU Savings Account",
        "How do I open an AU Digital Savings Account via Video KYC?",
    ],
    "Deposits": [
        "Calculate FD return on ₹5 Lakh for 3 years as senior citizen",
        "Tell me about AU 5-Year Tax Saver Fixed Deposit",
    ],
    "Credit Cards": [
        "Compare AU LIT and Zenith+ credit cards",
        "How do I manage card limits and EMI on AU 0101?",
    ],
    "Loans": [
        "What credit score and documents are needed for a Personal Loan?",
        "Does AU Bank offer Home Loans and Car Loans?",
    ],
    "Digital Banking": [
        "What documents should I keep ready for Video KYC?",
        "Are online NEFT/RTGS/IMPS transfers free on AU 0101?",
    ],
    "Customer Support": [
        "How do I escalate an unresolved complaint to the Nodal Officer?",
        "How do I immediately block a lost AU Bank card?",
    ],
    "Security & Compliance": [
        "What should I do if I notice an unauthorized transaction?",
        "How do I contact AU Bank 24x7 Customer Care?",
    ],
}

DEFAULT_FOLLOW_UPS = [
    "Calculate annual interest on ₹12 Lakh in AU Savings Account",
    "Compare AU LIT and Zenith+ credit cards",
    "What is the senior citizen FD interest rate?",
    "How does Video KYC work?",
]


@dataclass
class SynthesisOutput:
    answer: str
    citations: List[dict]
    follow_ups: List[str]
    grounded: bool
    mode: str
    structured_card: Optional[dict]
    verification: dict


def _deduplicate_citations(chunks: Sequence[RetrievedChunk]) -> tuple[List[dict], Dict[str, int]]:
    """Map unique document URLs to 1-based citation indices with verbatim evidence snippets."""
    citations: List[dict] = []
    url_to_num: Dict[str, int] = {}
    for rc in chunks:
        ch = rc.chunk
        if ch.url not in url_to_num:
            num = len(citations) + 1
            url_to_num[ch.url] = num
            citations.append(
                {
                    "index": num,
                    "doc_id": ch.doc_id,
                    "title": ch.title,
                    "category": ch.category,
                    "section": ch.section,
                    "snippet": ch.text,
                    "url": ch.url,
                    "last_updated": ch.last_updated,
                    "relevance_score": rc.score,
                }
            )
    return citations, url_to_num


def _try_gemini_synthesis(
    query: str,
    chunks: Sequence[RetrievedChunk],
    citations: List[dict],
    url_to_num: Dict[str, int],
) -> str | None:
    """Optionally synthesize via Gemini API with strict grounding and post-generation claim verification."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    context_blocks = []
    for rc in chunks:
        cnum = url_to_num[rc.chunk.url]
        context_blocks.append(
            f"[{cnum}] {rc.chunk.title} — {rc.chunk.section} ({rc.chunk.url})\n{rc.chunk.text}"
        )

    prompt = (
        "You are AU Bank's official website Conversational Search Assistant.\n"
        "STRICT RULES:\n"
        "1. Answer ONLY using the numbered approved website excerpts below.\n"
        "2. Do NOT add outside numbers, rates, policies, or assumptions.\n"
        "3. Cite every claim inline using [1], [2], etc. matching the excerpt numbers.\n"
        "4. Keep the answer concise, structured with bullet points, and customer-friendly.\n\n"
        f"APPROVED EXCERPTS:\n{chr(10).join(context_blocks)}\n\n"
        f"CUSTOMER QUESTION: {query}\n"
    )

    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 450},
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        report = verify_response(text, chunks)
        if report.faithfulness_verified:
            return text
        return None
    except (urllib.error.URLError, KeyError, IndexError, TimeoutError, ValueError):
        return None


def _card_to_dict(card: StructuredCard) -> dict:
    return {
        "card_type": card.card_type,
        "title": card.title,
        "rows": card.rows,
    }


def synthesize_answer(query: str, retrieved: Sequence[RetrievedChunk]) -> SynthesisOutput:
    """Generate a strictly grounded response with inline citations, structured cards, and claim verification."""
    if not retrieved:
        fallback = (
            "I could not find verified information for that query in AU Small Finance Bank's indexed "
            "website pages. To prevent inaccurate or unverified answers, I only respond using approved "
            "AU Bank content.\n\n"
            "You can try asking about **Savings Account interest slabs**, **Fixed Deposits**, "
            "**AU LIT / Zenith+ Credit Cards**, **Personal or Home Loans**, **Video KYC**, or **Customer Care (1800 1200 1200)**."
        )
        return SynthesisOutput(
            answer=fallback,
            citations=[],
            follow_ups=DEFAULT_FOLLOW_UPS,
            grounded=False,
            mode="grounded-fallback",
            structured_card=None,
            verification={
                "faithfulness_verified": True,
                "citation_count": 0,
                "verified_figures": [],
                "unverified_figures": [],
            },
        )

    citations, url_to_num = _deduplicate_citations(retrieved)
    top_cat = retrieved[0].chunk.category

    # Check for deterministic grounded calculator or comparison card
    card = maybe_build_structured_card(query)
    if card:
        lines = [card.summary_text]
        for rc in retrieved[:2]:
            cnum = url_to_num[rc.chunk.url]
            lines.append(f"- **{rc.chunk.section}:** {rc.chunk.text} [{cnum}]")
        answer = "\n".join(lines)
        used_nums = {int(m) for m in re.findall(r"\[(\d+)\]", answer)}
        filtered_citations = [c for c in citations if c["index"] in used_nums]
        report: VerificationReport = verify_response(answer, retrieved, extra_verified_numbers=card.verified_numbers)
        return SynthesisOutput(
            answer=answer,
            citations=filtered_citations,
            follow_ups=FOLLOW_UP_SUGGESTIONS.get(top_cat, DEFAULT_FOLLOW_UPS),
            grounded=True,
            mode=f"deterministic-{card.card_type}",
            structured_card=_card_to_dict(card),
            verification={
                "faithfulness_verified": report.faithfulness_verified,
                "citation_count": report.citation_count,
                "verified_figures": report.verified_figures,
                "unverified_figures": report.unverified_figures,
            },
        )

    # Attempt optional Gemini LLM synthesis if configured (and verified by claim-level check)
    llm_answer = _try_gemini_synthesis(query, retrieved, citations, url_to_num)
    if llm_answer:
        report = verify_response(llm_answer, retrieved)
        used_nums = {int(m) for m in re.findall(r"\[(\d+)\]", llm_answer)}
        filtered_citations = [c for c in citations if c["index"] in used_nums]
        return SynthesisOutput(
            answer=llm_answer,
            citations=filtered_citations,
            follow_ups=FOLLOW_UP_SUGGESTIONS.get(top_cat, DEFAULT_FOLLOW_UPS),
            grounded=True,
            mode="gemini-verified-rag",
            structured_card=None,
            verification={
                "faithfulness_verified": report.faithfulness_verified,
                "citation_count": report.citation_count,
                "verified_figures": report.verified_figures,
                "unverified_figures": report.unverified_figures,
            },
        )

    # Deterministic Zero-Hallucination Grounded Synthesizer
    lines = [f"Here is what AU Small Finance Bank's official website states regarding **{retrieved[0].chunk.title}**:\n"]
    seen_texts = set()
    for rc in retrieved[:3]:
        ch = rc.chunk
        if ch.text in seen_texts:
            continue
        seen_texts.add(ch.text)
        cnum = url_to_num[ch.url]
        lines.append(f"- **{ch.section}:** {ch.text} [{cnum}]")

    answer = "\n".join(lines)
    used_nums = {int(m) for m in re.findall(r"\[(\d+)\]", answer)}
    filtered_citations = [c for c in citations if c["index"] in used_nums]
    report = verify_response(answer, retrieved)

    return SynthesisOutput(
        answer=answer,
        citations=filtered_citations,
        follow_ups=FOLLOW_UP_SUGGESTIONS.get(top_cat, DEFAULT_FOLLOW_UPS),
        grounded=True,
        mode="extractive-grounded-rag",
        structured_card=None,
        verification={
            "faithfulness_verified": report.faithfulness_verified,
            "citation_count": report.citation_count,
            "verified_figures": report.verified_figures,
            "unverified_figures": report.unverified_figures,
        },
    )
