"""Claim-level numerical and citation faithfulness verifier."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Sequence

from backend.retriever import RetrievedChunk

NUM_PATTERN = re.compile(r"(?:₹\s*\d[\d,]*(?:\.\d+)?(?:\s*(?:Lakh|Lakhs|Crore|Crores|K))?|\d+(?:\.\d+)?%)")


@dataclass
class VerificationReport:
    faithfulness_verified: bool
    citation_count: int
    verified_figures: List[str]
    unverified_figures: List[str]


def verify_response(
    answer: str,
    retrieved: Sequence[RetrievedChunk],
    extra_verified_numbers: Sequence[str] | None = None,
) -> VerificationReport:
    """Verify that numerical/rate claims in the answer appear in approved chunks or deterministic math."""
    source_blob = " ".join(rc.chunk.text for rc in retrieved)
    if extra_verified_numbers:
        source_blob += " " + " ".join(extra_verified_numbers)

    # Normalize commas/spaces for reliable matching
    norm_source = source_blob.replace(",", "").lower()
    claims = NUM_PATTERN.findall(answer)
    # Deduplicate while preserving order
    unique_claims = list(dict.fromkeys(claims))

    verified: List[str] = []
    unverified: List[str] = []
    for claim in unique_claims:
        norm_claim = claim.replace(",", "").replace(" ", "").lower()
        if norm_claim in norm_source.replace(" ", ""):
            verified.append(claim)
        else:
            unverified.append(claim)

    cites = re.findall(r"\[(\d+)\]", answer)
    return VerificationReport(
        faithfulness_verified=(len(unverified) == 0 and len(cites) > 0),
        citation_count=len(cites),
        verified_figures=verified,
        unverified_figures=unverified,
    )
