# AU Saarthi — Conversational Search Assistant for AU Small Finance Bank

**AUreka Hackathon (UC1: AI Discovery Challenge — Phase 3 Prototype)**  
**Team:** Yuvraj Singh & Divya Patel

AU Saarthi is a grounded, source-cited conversational search assistant, deterministic slab calculator, and embeddable Shadow-DOM widget for `au.bank.in`—built for both local zero-cost execution and budget-safe AWS Serverless deployment (`ap-south-1`).

## Key Capabilities

1. **Sitemap Delta Indexing & Admin Control (`backend/ingest.py`, `scripts/ingest_directory.py`, `backend/app.py`):**
   - Canonicalizes `au.bank.in/sitemap.xml` URLs and excludes `/login`, `/netbanking`, and media paths.
   - SHA-256 content-hash delta updates, stale/conflict detection, and snapshot rollback via `/api/v1/admin/status`, `/refresh`, and `/rollback`.
2. **Grounded Engine, Guide-Me Selectors, Slab Math & Claim Verifier (`backend/retriever.py`, `backend/calculator.py`, `backend/verifier.py`):**
   - Hybrid BM25 + TF-IDF cosine retrieval across 21 curated AU Bank product/policy pages (including UPI limits, Debit Card limits, Salary Accounts, Gold Loans, and Safe Deposit Lockers).
   - **Guide-Me Selectors** for Savings Accounts & Credit Cards, **Deterministic Incremental Savings Slab Calculator** (₹12L = ₹43,500/yr), and **Senior Citizen FD Estimator**.
   - Post-generation claim verifier checking `%` and `₹` figures against retrieved chunks, paired with expandable verbatim source quotes.
3. **English, Hindi (Devanagari), Hinglish, Typo Tolerance & Voice:**
   - Fuzzy spelling recovery (`"savngs acount intrest rait kya h?"`), Hinglish synonyms, Hindi Devanagari support, `en-IN` voice input, and optional spoken playback.
4. **Multi-Provider LLM + Cost Tracking + TTL Cache (`backend/synthesizer.py`, `backend/audit.py`):**
   - Supports **Amazon Bedrock On-Demand (`Converse`)**, **OpenAI API** (via SSM `SecureString`), **Gemini**, and zero-cost **Deterministic Extractive Grounded RAG** fallback.
   - In-memory TTL FAQ cache and `/api/v1/audit` tracking per-query cost, cache hits, Content-Gap Radar (`/api/v1/admin/gaps`), and sanitized compliance logs.
5. **AWS Serverless Budget-Safe Blueprint (`infra/template.yaml`, `backend/lambda_handler.py`, `infra/AWS_DEPLOYMENT_RUNBOOK.md`):**
   - Pay-per-use SAM stack in `ap-south-1`: API Gateway HTTP API + AWS Lambda + Private S3 + DynamoDB on-demand (7-day TTL) + EventBridge 24h refresh + 7-day CloudWatch log retention (strictly avoiding OpenSearch Serverless, NAT Gateways, EKS, and RDS).

## Quick Start

```powershell
pip install -r requirements.txt

# 1. Run all 14 unit & integration tests (including AWS Lambda HTTP API v2 adapter)
python -m unittest discover -s tests -v

# 2. Run the 25-case benchmark & 200-question prototype evaluation suite
python -m eval.run_benchmark
python -m eval.run_benchmark_200

# 3. Start the live portal (http://127.0.0.1:5050)
python -m backend.app
```

## Measured Prototype Evaluation (`eval/BENCHMARK_200_REPORT.md`)
- **Unit & Integration Tests:** 14 / 14 passing
- **200-Question Evaluation Suite:** 200 / 200 passing (40/40 held-out split, 172/172 grounded & cited, 0.0% unsupported-claim rate)
- **Concurrency & Latency:** 25 / 25 parallel requests in `23.08 ms` (`P50 = 1.25 ms`, `P95 = 3.05 ms`)
