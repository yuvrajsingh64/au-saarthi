"""Deterministic grounded banking calculators and structured comparison cards."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional

# Official AU Bank Incremental Savings Account Slabs (in INR, annual %)
SAVINGS_SLABS = [
    (300_000, 0.0250, "Up to ₹3 Lakhs @ 2.50% p.a."),
    (500_000, 0.0275, "₹3 Lakhs to < ₹5 Lakhs @ 2.75% p.a."),
    (1_000_000, 0.0350, "₹5 Lakhs to < ₹10 Lakhs @ 3.50% p.a."),
    (250_000_000, 0.0650, "₹10 Lakhs to < ₹25 Crores @ 6.50% p.a."),
    (1_000_000_000, 0.0675, "₹25 Crores to < ₹100 Crores @ 6.75% p.a."),
    (7_500_000_000, 0.0700, "₹100 Crores to < ₹750 Crores @ 7.00% p.a."),
]

CREDIT_CARD_CATALOG: Dict[str, dict] = {
    "lit": {
        "name": "AU LIT Credit Card",
        "annual_fee": "₹0 (Lifetime Free; pay only for chosen 90-day feature packs)",
        "key_perk": "Customizable 5% cashback, 10X/5X rewards, OTT & lounge packs",
        "forex_or_rate": "Managed via AU 0101 App every 90 days",
        "doc_id": "credit-card-lit",
    },
    "zenith": {
        "name": "AU Zenith+ Metal Card",
        "annual_fee": "₹4,999 + GST (waived on ₹8L annual spend)",
        "key_perk": "16 domestic + 16 int'l Priority Pass lounges, Taj Epicure, 8 golf games",
        "forex_or_rate": "0.99% forex markup • 1.99%/mo (23.88% p.a.) interest",
        "doc_id": "credit-card-zenith-plus",
    },
    "vetta": {
        "name": "AU Vetta Credit Card",
        "annual_fee": "₹2,999 + GST",
        "key_perk": "4 reward points/₹100 on grocery/utilities + airport & railway lounges",
        "forex_or_rate": "1% fuel surcharge waiver + quarterly milestone bonus",
        "doc_id": "credit-card-vetta-altura",
    },
    "altura": {
        "name": "AU Altura / Altura+",
        "annual_fee": "₹199 + GST (Altura) / ₹499 + GST (Altura+)",
        "key_perk": "2% cashback on grocery/utilities + railway lounge access",
        "forex_or_rate": "1.5% POS retail cashback on Altura+",
        "doc_id": "credit-card-vetta-altura",
    },
}


@dataclass
class StructuredCard:
    card_type: str  # "savings_calculator" | "fd_calculator" | "card_comparison"
    title: str
    summary_text: str
    rows: List[dict]
    doc_ids: List[str]
    verified_numbers: List[str]


def _extract_inr_amount(query: str) -> Optional[float]:
    """Parse amounts like '12 lakh', '₹5,00,000', '2.5 crore', '5L', '50k'."""
    q = query.lower().replace(",", "")
    m_cr = re.search(r"(\d+(?:\.\d+)?)\s*(?:crore|crores|cr)\b", q)
    if m_cr:
        return float(m_cr.group(1)) * 10_000_000

    m_lakh = re.search(r"(\d+(?:\.\d+)?)\s*(?:lakhs?|lacs?|l)\b", q)
    if m_lakh:
        return float(m_lakh.group(1)) * 100_000

    m_k = re.search(r"(\d+(?:\.\d+)?)\s*(?:k|thousand)\b", q)
    if m_k:
        return float(m_k.group(1)) * 1_000

    m_num = re.search(r"(?:₹|rs\.?|inr)?\s*(\d{4,10})(?:\s|$)", q)
    if m_num:
        return float(m_num.group(1))
    return None


def _fmt_inr(amount: float) -> str:
    return f"₹{amount:,.0f}"


def compute_savings_breakdown(balance: float) -> StructuredCard:
    """Compute AU Bank's exact incremental slab-wise annual & monthly interest."""
    prev_cap = 0.0
    total_annual = 0.0
    rows: List[dict] = []
    verified_nums: List[str] = []

    for cap, rate, label in SAVINGS_SLABS:
        if balance <= prev_cap:
            break
        slab_principal = min(balance, cap) - prev_cap
        slab_interest = slab_principal * rate
        total_annual += slab_interest
        pct_str = f"{rate * 100:.2f}%"
        verified_nums.extend([pct_str, _fmt_inr(slab_interest)])
        rows.append(
            {
                "slab": label,
                "eligible_balance": _fmt_inr(slab_principal),
                "annual_interest": _fmt_inr(slab_interest),
            }
        )
        prev_cap = cap

    monthly_avg = total_annual / 12.0
    effective_pct = (total_annual / balance * 100.0) if balance > 0 else 0.0
    verified_nums.extend([_fmt_inr(balance), _fmt_inr(total_annual), _fmt_inr(monthly_avg), f"{effective_pct:.2f}%"])

    summary = (
        f"For a balance of **{_fmt_inr(balance)}**, AU Bank calculates savings interest incrementally across slabs: "
        f"**{_fmt_inr(total_annual)}/year** (~**{_fmt_inr(monthly_avg)}/month**, effective yield **{effective_pct:.2f}% p.a.**) [1]."
    )
    return StructuredCard(
        card_type="savings_calculator",
        title=f"Incremental Savings Interest Breakdown ({_fmt_inr(balance)})",
        summary_text=summary,
        rows=rows,
        doc_ids=["savings-interest-rates"],
        verified_numbers=verified_nums,
    )


def compute_fd_estimate(principal: float, years: float, senior: bool) -> StructuredCard:
    """Compute illustrative quarterly-compounded FD maturity at AU Bank's cited peak rate."""
    rate = 0.0790 if senior else 0.0740
    rate_str = "7.90%" if senior else "7.40%"
    # Standard Indian bank FD quarterly compounding: P * (1 + r/4)^(4*t)
    maturity = principal * ((1.0 + rate / 4.0) ** (4.0 * years))
    interest_earned = maturity - principal
    category_lbl = "Senior Citizen (peak rate 7.90% p.a.)" if senior else "General Customer (peak rate 7.40% p.a.)"

    rows = [
        {"metric": "Deposit Principal", "value": _fmt_inr(principal)},
        {"metric": "Applicable Cited Peak Rate", "value": category_lbl},
        {"metric": "Illustrative Tenure", "value": f"{years:g} year(s) (quarterly compounded)"},
        {"metric": "Estimated Interest Earned", "value": _fmt_inr(interest_earned)},
        {"metric": "Estimated Maturity Value", "value": _fmt_inr(maturity)},
    ]
    summary = (
        f"For a **{_fmt_inr(principal)}** Fixed Deposit over **{years:g} year(s)** under **{category_lbl}**, "
        f"illustrative quarterly-compounded maturity is **{_fmt_inr(maturity)}** (interest earned: **{_fmt_inr(interest_earned)}**) [1]."
    )
    return StructuredCard(
        card_type="fd_calculator",
        title="Illustrative AU Bank FD Return Estimator",
        summary_text=summary,
        rows=rows,
        doc_ids=["fixed-deposits"],
        verified_numbers=[_fmt_inr(principal), rate_str, _fmt_inr(maturity), _fmt_inr(interest_earned)],
    )


def maybe_build_structured_card(query: str) -> Optional[StructuredCard]:
    """Detect deterministic calculation, comparison, or Guide-Me selector intents."""
    q = query.lower()

    # 0. Guide-Me Selector for Savings Accounts / Credit Cards
    if any(w in q for w in ("suitable", "which", "best", "guide me", "choose", "recommend")) and any(
        w in q for w in ("savings", "account", "bachat", "khata")
    ) and "salary" not in q:
        rows = [
            {
                "variant": "AU Digital Savings",
                "amb_requirement": "₹0 (Digital / Video KYC)",
                "best_for": "Paperless instant opening & zero-fee online NEFT/RTGS/IMPS/UPI",
                "key_benefit": "2.50%–7.00% p.a. incremental monthly interest payout",
            },
            {
                "variant": "AU Value / Regular",
                "amb_requirement": "₹2,000–₹5,000 AMB",
                "best_for": "Everyday branch + digital banking with low balance commitment",
                "key_benefit": "Full AU 0101 access + monthly savings interest",
            },
            {
                "variant": "AU Platinum / Royale",
                "amb_requirement": "Higher AMB / Total Relationship Value",
                "best_for": "Dedicated Relationship Manager, locker discounts & higher ATM limits",
                "key_benefit": "Visa Royale/Platinum debit limits up to ₹2L–₹4L/day",
            },
        ]
        return StructuredCard(
            card_type="guided_selector",
            title="Guide-Me: AU Bank Savings Account Selector",
            summary_text="Based on AU Bank's published savings account criteria, compare these variants by balance comfort and banking style:",
            rows=rows,
            doc_ids=["savings-account-variants", "fees-service-charges"],
            verified_numbers=["₹0", "₹2,000", "₹5,000", "2.50%", "7.00%"],
        )

    if any(w in q for w in ("which", "best", "guide me", "choose", "suitable")) and "credit card" in q:
        rows = [
            {
                "card": item["name"],
                "annual_fee": item["annual_fee"],
                "highlights": item["key_perk"],
                "rates_controls": item["forex_or_rate"],
            }
            for item in CREDIT_CARD_CATALOG.values()
        ]
        return StructuredCard(
            card_type="guided_selector",
            title="Guide-Me: AU Bank Credit Card Selector",
            summary_text="Choose an AU Credit Card based on your fee preference and travel/cashback usage:",
            rows=rows,
            doc_ids=["credit-card-lit", "credit-card-zenith-plus", "credit-card-vetta-altura"],
            verified_numbers=["₹0", "₹4,999", "0.99%", "1.99%", "₹2,999", "₹199", "₹499"],
        )

    # 1. Credit card comparison intent
    mentioned_cards = [key for key in CREDIT_CARD_CATALOG if re.search(rf"\b{key}\b", q)]
    if ("compare" in q or "vs" in q or "difference" in q) and (
        len(mentioned_cards) >= 2 or "credit card" in q or "cards" in q
    ):
        selected = mentioned_cards if len(mentioned_cards) >= 2 else ["lit", "zenith", "vetta", "altura"]
        rows = []
        doc_ids = []
        for k in selected:
            item = CREDIT_CARD_CATALOG[k]
            rows.append(
                {
                    "card": item["name"],
                    "annual_fee": item["annual_fee"],
                    "highlights": item["key_perk"],
                    "rates_controls": item["forex_or_rate"],
                }
            )
            if item["doc_id"] not in doc_ids:
                doc_ids.append(item["doc_id"])
        return StructuredCard(
            card_type="card_comparison",
            title="AU Bank Credit Card Side-by-Side Comparison",
            summary_text="Here is a verified side-by-side comparison of AU Small Finance Bank credit cards from official product pages:",
            rows=rows,
            doc_ids=doc_ids,
            verified_numbers=["₹4,999", "0.99%", "1.99%", "₹2,999", "₹199", "₹499"],
        )

    # 2. Savings interest calculator intent
    amount = _extract_inr_amount(q)
    if amount and amount >= 1000 and any(w in q for w in ("saving", "savings", "bachat", "khata")) and any(
        w in q for w in ("interest", "earn", "byaj", "calculate", "kitna", "return")
    ):
        return compute_savings_breakdown(amount)

    # 3. FD return calculator intent
    if amount and amount >= 1000 and any(w in q for w in ("fd", "fixed deposit")) and any(
        w in q for w in ("return", "maturity", "interest", "earn", "calculate", "kitna", "byaj")
    ):
        m_yr = re.search(r"(\d+(?:\.\d+)?)\s*(?:year|years|yr|yrs|saal)\b", q)
        years = min(max(float(m_yr.group(1)), 0.25), 10.0) if m_yr else 3.0
        senior = any(w in q for w in ("senior", "60+", "elder", "buzurg"))
        return compute_fd_estimate(amount, years, senior)

    return None
