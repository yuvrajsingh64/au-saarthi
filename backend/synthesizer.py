"""Citation-enforced synthesizer supporting Extractive RAG, Amazon Bedrock, OpenAI, and Gemini."""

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
        "What is the gold purity requirement for AU Gold Loan?",
    ],
    "Digital Banking": [
        "What is the daily UPI transfer limit at AU Bank?",
        "What documents should I keep ready for Video KYC?",
    ],
    "Cards": [
        "What is the daily ATM/POS limit on Visa Royale Debit Card?",
        "How do I block a lost AU Bank debit card?",
    ],
    "Banking Services": [
        "Do Royale or Salary accounts get locker rental discounts?",
        "How do I contact AU Bank Customer Care?",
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
    "Which savings account is suitable for me?",
    "Calculate annual interest on ₹12 Lakh in AU Savings Account",
    "Compare AU LIT and Zenith+ credit cards",
    "What is the daily UPI limit at AU Bank?",
]

_SSM_CACHE: Dict[str, str] = {}


@dataclass
class SynthesisOutput:
    answer: str
    citations: List[dict]
    follow_ups: List[str]
    grounded: bool
    mode: str
    structured_card: Optional[dict]
    verification: dict
    cost_usd: float = 0.0
    cost_inr: float = 0.0
    tokens: dict | None = None


def _resolve_secret(env_var: str, ssm_env_var: str) -> str:
    """Resolve API key from env var or AWS SSM Parameter Store (SecureString)."""
    direct = os.environ.get(env_var, "").strip()
    if direct:
        return direct
    param_name = os.environ.get(ssm_env_var, "").strip()
    if not param_name:
        return ""
    if param_name in _SSM_CACHE:
        return _SSM_CACHE[param_name]
    try:
        import boto3  # optional in local dev, preinstalled in Lambda

        region = os.environ.get("AWS_REGION", "ap-south-1")
        ssm = boto3.client("ssm", region_name=region)
        val = ssm.get_parameter(Name=param_name, WithDecryption=True)["Parameter"]["Value"].strip()
        _SSM_CACHE[param_name] = val
        return val
    except Exception:
        return ""


def _build_grounded_prompt(
    query: str,
    chunks: Sequence[RetrievedChunk],
    url_to_num: Dict[str, int],
) -> str:
    context_blocks = []
    for rc in chunks:
        cnum = url_to_num[rc.chunk.url]
        context_blocks.append(
            f"[{cnum}] {rc.chunk.title} — {rc.chunk.section} ({rc.chunk.url})\n{rc.chunk.text}"
        )
    return (
        "You are AU Saarthi, AU Small Finance Bank's official website Conversational Search Assistant.\n"
        "STRICT RULES:\n"
        "1. Answer ONLY using the numbered approved website excerpts below.\n"
        "2. Do NOT add outside numbers, rates, policies, or assumptions.\n"
        "3. Cite every factual point inline using [1], [2], etc. matching the excerpt numbers.\n"
        "4. Reply in the same language style as the customer (English, Hinglish, or Hindi) concisely.\n\n"
        f"APPROVED EXCERPTS:\n{chr(10).join(context_blocks)}\n\n"
        f"CUSTOMER QUESTION: {query}\n"
    )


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


def _try_bedrock_synthesis(
    prompt: str,
    chunks: Sequence[RetrievedChunk],
) -> tuple[str, dict, float] | None:
    """Invoke Amazon Bedrock on-demand Converse API (ap-south-1) with maxTokens cap."""
    if os.environ.get("LLM_PROVIDER", "").strip().lower() != "bedrock":
        return None
    try:
        import boto3

        region = os.environ.get("BEDROCK_REGION", os.environ.get("AWS_REGION", "ap-south-1"))
        model_id = os.environ.get("BEDROCK_MODEL_ID", "apac.amazon.nova-micro-v1:0")
        client = boto3.client("bedrock-runtime", region_name=region)
        resp = client.converse(
            modelId=model_id,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"maxTokens": 450, "temperature": 0.1},
        )
        text = resp["output"]["message"]["content"][0]["text"].strip()
        usage = resp.get("usage", {})
        in_tok = int(usage.get("inputTokens", 0))
        out_tok = int(usage.get("outputTokens", 0))
        # Approximate on-demand micro/haiku-tier rate ($0.00015 / 1k in, $0.0006 / 1k out)
        cost_usd = round((in_tok * 0.00015 + out_tok * 0.0006) / 1000.0, 6)
        if verify_response(text, chunks).faithfulness_verified:
            return text, {"input_tokens": in_tok, "output_tokens": out_tok}, cost_usd
        return None
    except Exception:
        return None


def _try_openai_synthesis(
    prompt: str,
    chunks: Sequence[RetrievedChunk],
) -> tuple[str, dict, float] | None:
    """Invoke OpenAI Chat Completions API (key from env or SSM SecureString) with max_tokens cap."""
    api_key = _resolve_secret("OPENAI_API_KEY", "OPENAI_API_KEY_SSM_PARAM")
    if not api_key:
        return None
    provider = os.environ.get("LLM_PROVIDER", "").strip().lower()
    if provider and provider != "openai":
        return None

    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    payload = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
            "max_tokens": 450,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["choices"][0]["message"]["content"].strip()
        usage = data.get("usage", {})
        in_tok = int(usage.get("prompt_tokens", 0))
        out_tok = int(usage.get("completion_tokens", 0))
        cost_usd = round((in_tok * 0.00015 + out_tok * 0.0006) / 1000.0, 6)
        if verify_response(text, chunks).faithfulness_verified:
            return text, {"input_tokens": in_tok, "output_tokens": out_tok}, cost_usd
        return None
    except (urllib.error.URLError, KeyError, IndexError, TimeoutError, ValueError):
        return None


def _try_gemini_synthesis(
    prompt: str,
    chunks: Sequence[RetrievedChunk],
) -> tuple[str, dict, float] | None:
    """Invoke Gemini API with strict grounding and post-generation claim verification."""
    api_key = _resolve_secret("GEMINI_API_KEY", "GEMINI_API_KEY_SSM_PARAM")
    if not api_key:
        return None
    provider = os.environ.get("LLM_PROVIDER", "").strip().lower()
    if provider and provider != "gemini":
        return None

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
        meta = data.get("usageMetadata", {})
        in_tok = int(meta.get("promptTokenCount", 0))
        out_tok = int(meta.get("candidatesTokenCount", 0))
        cost_usd = round((in_tok * 0.0001 + out_tok * 0.0004) / 1000.0, 6)
        if verify_response(text, chunks).faithfulness_verified:
            return text, {"input_tokens": in_tok, "output_tokens": out_tok}, cost_usd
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
    """Generate a strictly grounded response with citations, structured cards, cost & claim checks."""
    if not retrieved:
        fallback = (
            "I could not find verified information for that query in AU Small Finance Bank's indexed "
            "website pages. To prevent inaccurate or unverified answers, I only respond using approved "
            "AU Bank content.\n\n"
            "You can try asking about **Savings Account interest slabs**, **Fixed Deposits**, "
            "**AU LIT / Zenith+ Credit Cards**, **UPI & Debit Card limits**, **Video KYC**, or **Customer Care (1800 1200 1200)**."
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
            cost_usd=0.0,
            cost_inr=0.0,
            tokens={"input_tokens": 0, "output_tokens": 0},
        )

    citations, url_to_num = _deduplicate_citations(retrieved)
    top_cat = retrieved[0].chunk.category

    # 1. Deterministic Calculators, Comparisons & Guided Selectors ($0.00 LLM cost)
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
            cost_usd=0.0,
            cost_inr=0.0,
            tokens={"input_tokens": 0, "output_tokens": 0},
        )

    # 2. Optional Cloud LLM synthesis (Bedrock -> OpenAI -> Gemini) with Claim Verifier gate
    prompt = _build_grounded_prompt(query, retrieved, url_to_num)
    for mode_name, fn in (
        ("bedrock-verified-rag", _try_bedrock_synthesis),
        ("openai-verified-rag", _try_openai_synthesis),
        ("gemini-verified-rag", _try_gemini_synthesis),
    ):
        res = fn(prompt, retrieved)
        if res:
            llm_answer, tok_usage, cost_usd = res
            report = verify_response(llm_answer, retrieved)
            used_nums = {int(m) for m in re.findall(r"\[(\d+)\]", llm_answer)}
            filtered_citations = [c for c in citations if c["index"] in used_nums]
            return SynthesisOutput(
                answer=llm_answer,
                citations=filtered_citations,
                follow_ups=FOLLOW_UP_SUGGESTIONS.get(top_cat, DEFAULT_FOLLOW_UPS),
                grounded=True,
                mode=mode_name,
                structured_card=None,
                verification={
                    "faithfulness_verified": report.faithfulness_verified,
                    "citation_count": report.citation_count,
                    "verified_figures": report.verified_figures,
                    "unverified_figures": report.unverified_figures,
                },
                cost_usd=cost_usd,
                cost_inr=round(cost_usd * 85.0, 4),
                tokens=tok_usage,
            )

    # 3. Deterministic Zero-Hallucination Extractive Grounded Synthesizer ($0.00 cost)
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
        cost_usd=0.0,
        cost_inr=0.0,
        tokens={"input_tokens": 0, "output_tokens": 0},
    )
