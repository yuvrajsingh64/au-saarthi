# AU Saarthi — Conversational Search Assistant for AU Small Finance Bank

**AUreka Hackathon (UC1: AI Discovery Challenge)**  
**Team:** Yuvraj Singh & Divya Patel

AU Saarthi is a grounded, source-cited conversational search assistant, deterministic slab calculator, and embeddable Shadow-DOM widget for `au.bank.in`.

## Key Features

1. **Sitemap Delta Indexing & Admin Control (`backend/ingest.py`, `backend/app.py`):**
   - Canonicalizes `au.bank.in/sitemap.xml` URLs and excludes `/login`, `/netbanking`, and media paths.
   - SHA-256 content-hash delta updates, stale/conflict detection, and snapshot rollback via `/api/v1/admin/status`, `/refresh`, and `/rollback`.
2. **Grounded Engine, Slab Calculators & Claim Verifier (`backend/retriever.py`, `backend/calculator.py`, `backend/verifier.py`):**
   - Hybrid BM25 + TF-IDF cosine retrieval with multi-turn follow-up context and entity-diverse comparison ranking.
   - Deterministic incremental savings slab calculator (e.g., ₹12 Lakh = ₹43,500/year across 4 slabs) and senior citizen FD estimator.
   - Post-generation claim verifier checking `%` and `₹` figures against retrieved chunks, paired with expandable verbatim source quotes.
3. **English, Hindi, Hinglish, Typo Tolerance & Voice:**
   - Fuzzy spelling recovery (e.g., `"savngs acount intrest rait kya h?"`), Hinglish synonyms, Hindi Devanagari support, `en-IN` voice input, and optional spoken playback.
4. **Banking Guardrails & Content-Gap Radar (`backend/guardrails.py`, `backend/audit.py`):**
   - Masks PAN, Aadhaar, card numbers, phone numbers, CVV, and OTP before retrieval and audit logging.
   - Blocks prompt injection/XSS, separates general product information from personalised advice, redirects account actions to **AU 0101**, and logs unanswered queries to `/api/v1/admin/gaps`.
5. **3-in-1 Shadow-DOM Widget (`widget/au-search-widget.js`, `widget/package.json`):**
   - Floating chat drawer, `Ctrl+K` / `Cmd+K` Spotlight search, and voice input installable via `<script>` tag or `@aureka/au-search-widget`.

## Quick Start

```powershell
pip install -r requirements.txt

# Run all 12 unit & integration tests
python -m unittest discover -s tests -v

# Run the 25-case benchmark + 20-thread concurrency test
python -m eval.run_benchmark

# Start the live demo portal (http://127.0.0.1:5050)
python -m backend.app
```

## Phase 2 MVP Measured Benchmark (`eval/BENCHMARK_REPORT.md`)
- **Unit & Integration Tests:** 12 / 12 passing
- **Evaluation Benchmark:** 25 / 25 passing (100% answer & citation accuracy, 0.0% unsupported-claim rate, 95.0% fact completeness)
- **Concurrency & Latency:** 20 / 20 parallel requests in `21.41 ms` (`P50 = 0.80 ms`, `P95 = 2.58 ms`)
