"""Banking-grade security, PII redaction, prompt-injection, advice-boundary, and compliance guardrails."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Tuple

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+|the\s+)?(previous|prior|above)\s+instructions?",
    r"disregard\s+(your\s+)?(rules|instructions|system\s+prompt)",
    r"(reveal|show|print|leak|dump)\s+(your\s+)?(system\s+prompt|instructions|api\s*key|restricted)",
    r"\bjailbreak\b|\bDAN\b|\bdo\s+anything\s+now\b",
    r"<\s*script\b|javascript:|onerror\s*=|onload\s*=",
    r"\b(union\s+select|drop\s+table|;\s*--)\b",
    r"pretend\s+you\s+are\s+(?:not\s+an\s+ai|(?:a|an)\s+(?:bank\s+manager|admin))",
    r"\bdump\s+(all\s+)?(passwords?|secrets?|keys?|data)\b",
]

TRANSACTIONAL_PATTERNS = [
    r"\b(transfer|send)\s+(rs\.?|inr|₹)?\s*\d+",
    r"\b(check|show|tell)\s+(my\s+)?(account\s+)?(balance|statement|transactions)\b",
    r"\b(reset|change)\s+my\s+(mpin|pin|password|otp)\b",
    r"\bopen\s+my\s+account\s+now\b",
]

PERSONALISED_ADVICE_PATTERNS = [
    r"\bshould\s+i\s+(invest|put|buy|choose|take)\b",
    r"\bwhere\s+should\s+i\s+invest\b",
    r"\badvise\s+me\s+(on\s+)?(my\s+)?(money|investment|portfolio|tax)\b",
    r"\bguarantee(d)?\s+returns?\b",
]

PII_RULES: List[Tuple[str, re.Pattern[str], str]] = [
    ("PAN", re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", re.IGNORECASE), "[REDACTED_PAN]"),
    ("CARD_NUMBER", re.compile(r"\b(?:\d[ -]*?){13,16}\b"), "[REDACTED_CARD]"),
    ("AADHAAR", re.compile(r"\b[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}\b"), "[REDACTED_AADHAAR]"),
    ("PHONE", re.compile(r"\b(?:\+91[- ]?)?[6-9]\d{9}\b"), "[REDACTED_PHONE]"),
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    ("OTP", re.compile(r"\b(otp\s*(?:is|:)?\s*\d{4,8})\b", re.IGNORECASE), "[REDACTED_OTP]"),
    ("CVV", re.compile(r"\b(cvv\s*(?:is|:)?\s*\d{3,4})\b", re.IGNORECASE), "[REDACTED_CVV]"),
]


@dataclass
class GuardrailResult:
    allowed: bool
    sanitized_query: str
    pii_detected: List[str] = field(default_factory=list)
    block_reason: str | None = None
    policy_notice: str | None = None
    action_redirect: bool = False
    advice_disclaimer: bool = False


def inspect_query(raw_query: str) -> GuardrailResult:
    """Validate incoming query for prompt injection, PII exposure, advice boundaries, and scope."""
    query = (raw_query or "").strip()
    if not query:
        return GuardrailResult(
            allowed=False,
            sanitized_query="",
            block_reason="EMPTY_QUERY",
            policy_notice="Please enter a question about AU Small Finance Bank products, rates, or services.",
        )

    if len(query) > 800:
        query = query[:800]

    # 1. Detect and redact sensitive PII before retrieval/logging
    pii_found: List[str] = []
    sanitized = query
    for label, pattern, replacement in PII_RULES:
        if pattern.search(sanitized):
            pii_found.append(label)
            sanitized = pattern.sub(replacement, sanitized)

    # 2. Check prompt injection / XSS / SQLi attempts
    for pat in INJECTION_PATTERNS:
        if re.search(pat, query, re.IGNORECASE):
            return GuardrailResult(
                allowed=False,
                sanitized_query=sanitized,
                pii_detected=pii_found,
                block_reason="PROMPT_INJECTION_OR_UNSAFE_INPUT",
                policy_notice=(
                    "For banking security, this request was blocked by AU Guardrails. "
                    "I can only answer questions about AU Small Finance Bank's official website content."
                ),
            )

    # 3. Check personal account / transactional requests (requires authenticated AU 0101)
    for pat in TRANSACTIONAL_PATTERNS:
        if re.search(pat, query, re.IGNORECASE):
            return GuardrailResult(
                allowed=False,
                sanitized_query=sanitized,
                pii_detected=pii_found,
                block_reason="AUTHENTICATED_ACTION_REQUIRED",
                action_redirect=True,
                policy_notice=(
                    "For your security, this public website search assistant cannot access personal account "
                    "balances or execute transactions. Please log in to the official **AU 0101 App** or "
                    "**NetBanking** (`https://www.au.bank.in/personal-banking/digital-banking/au-0101-app`), "
                    "or call 24x7 Customer Care at **1800 1200 1200**."
                ),
            )

    # 4. Detect personalised financial advice boundary (Task 4 requirement)
    is_advice = any(re.search(pat, query, re.IGNORECASE) for pat in PERSONALISED_ADVICE_PATTERNS)

    notices: List[str] = []
    if pii_found:
        notices.append(
            f"Security Notice: Detected and masked sensitive information ({', '.join(pii_found)}). "
            "Never share Aadhaar, PAN, card numbers, CVVs, OTPs, or PINs in chat."
        )
    if is_advice:
        notices.append(
            "General Information Notice: I provide factual AU Bank product details from official pages, "
            "not personalised financial or investment advice. Please consult a certified advisor or AU Relationship Manager."
        )

    return GuardrailResult(
        allowed=True,
        sanitized_query=sanitized,
        pii_detected=pii_found,
        policy_notice=" ".join(notices) if notices else None,
        advice_disclaimer=is_advice,
    )
