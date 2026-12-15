"""Flask API server for AU Saarthi with versioned APIs, FAQ TTL cache, cost tracking & admin ops."""

from __future__ import annotations

import os
import threading
import time
from pathlib import Path
from typing import Dict, Tuple

from flask import Flask, jsonify, request, send_from_directory

from backend.audit import AuditLogger
from backend.guardrails import inspect_query
from backend.ingest import AdminCrawlController
from backend.retriever import HybridRetriever
from backend.synthesizer import DEFAULT_FOLLOW_UPS, synthesize_answer

BASE_DIR = Path(__file__).resolve().parent.parent
KB_PATH = BASE_DIR / "data" / "au_bank_kb.json"
FRONTEND_DIR = BASE_DIR / "frontend"
WIDGET_DIR = BASE_DIR / "widget"


def create_app(kb_path: Path | None = None) -> Flask:
    active_kb = Path(kb_path) if kb_path else KB_PATH
    app = Flask(__name__, static_folder=str(FRONTEND_DIR))
    retriever = HybridRetriever(active_kb)
    audit = AuditLogger()
    crawl_ctrl = AdminCrawlController(active_kb)
    kb_lock = threading.RLock()
    # Lightweight in-memory TTL response cache for single-turn queries (cleared on KB refresh/rollback)
    response_cache: Dict[str, Tuple[float, dict]] = {}
    cache_ttl_sec = 300.0

    @app.after_request
    def add_cors_headers(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-API-Version"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        response.headers["X-API-Version"] = "v1"
        return response

    @app.get("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/widget/<path:filename>")
    def serve_widget(filename: str):
        return send_from_directory(WIDGET_DIR, filename)

    @app.get("/api/health")
    @app.get("/api/v1/health")
    def health():
        with kb_lock:
            docs_n = len(retriever.documents)
            chunks_n = len(retriever.chunks)
        llm_provider = os.environ.get("LLM_PROVIDER", "").strip().lower() or "extractive-grounded"
        return jsonify(
            {
                "status": "ok",
                "api_version": "v1",
                "service": "AU Saarthi — AU Bank Conversational Search Assistant",
                "team": ["Yuvraj Singh", "Divya Patel"],
                "documents_indexed": docs_n,
                "chunks_indexed": chunks_n,
                "llm_mode": llm_provider,
            }
        )

    @app.get("/api/kb")
    @app.get("/api/v1/kb")
    def kb_summary():
        with kb_lock:
            docs = [
                {
                    "doc_id": d["doc_id"],
                    "title": d["title"],
                    "category": d["category"],
                    "url": d["url"],
                    "last_updated": d.get("last_updated", "2026-12-01"),
                    "chunks_count": len(d.get("chunks", [])),
                }
                for d in retriever.documents
            ]
            meta = retriever.metadata
        return jsonify({"metadata": meta, "documents": docs})

    @app.get("/api/audit")
    @app.get("/api/v1/audit")
    def get_audit():
        return jsonify(audit.summary())

    @app.get("/api/v1/admin/gaps")
    def admin_gaps():
        s = audit.summary()
        return jsonify({"unanswered_gaps_count": s["unanswered_gaps_count"], "content_gaps": s["content_gaps"]})

    @app.get("/api/v1/admin/status")
    def admin_status():
        with kb_lock:
            return jsonify(crawl_ctrl.status())

    @app.post("/api/v1/admin/refresh")
    def admin_refresh():
        payload = request.get_json(silent=True) or {}
        incoming = payload.get("documents") if isinstance(payload.get("documents"), list) else None
        with kb_lock:
            result = crawl_ctrl.trigger_refresh(incoming)
            retriever.reload()
            response_cache.clear()
        return jsonify(result)

    @app.post("/api/v1/admin/rollback")
    def admin_rollback():
        payload = request.get_json(silent=True) or {}
        target = payload.get("version_id")
        with kb_lock:
            result = crawl_ctrl.rollback(target_version=target)
            if result.get("rolled_back"):
                retriever.reload()
                response_cache.clear()
        return jsonify(result)

    @app.route("/api/chat", methods=["POST", "OPTIONS"])
    @app.route("/api/v1/chat", methods=["POST", "OPTIONS"])
    def chat():
        if request.method == "OPTIONS":
            return ("", 204)

        start = time.perf_counter()
        payload = request.get_json(silent=True) or {}
        raw_query = str(payload.get("query", ""))
        session_id = str(payload.get("session_id", "anon"))[:64]
        history = payload.get("history") if isinstance(payload.get("history"), list) else []

        guard = inspect_query(raw_query)
        if not guard.allowed:
            latency_ms = (time.perf_counter() - start) * 1000.0
            audit.record(
                session_id=session_id,
                sanitized_query=guard.sanitized_query,
                allowed=False,
                block_reason=guard.block_reason,
                pii_detected=guard.pii_detected,
                grounded=False,
                mode="guardrail-blocked",
                top_score=0.0,
                cited_urls=[],
                latency_ms=latency_ms,
                cost_usd=0.0,
            )
            return jsonify(
                {
                    "api_version": "v1",
                    "answer": guard.policy_notice,
                    "citations": [],
                    "follow_ups": DEFAULT_FOLLOW_UPS,
                    "grounded": False,
                    "mode": "guardrail-blocked",
                    "structured_card": None,
                    "verification": {
                        "faithfulness_verified": True,
                        "citation_count": 0,
                        "verified_figures": [],
                        "unverified_figures": [],
                    },
                    "guardrails": {
                        "allowed": False,
                        "block_reason": guard.block_reason,
                        "pii_detected": guard.pii_detected,
                        "policy_notice": guard.policy_notice,
                        "action_redirect": guard.action_redirect,
                        "advice_disclaimer": guard.advice_disclaimer,
                    },
                    "retrieval_debug": [],
                    "cost": {"cost_usd": 0.0, "cost_inr": 0.0, "cache_hit": False},
                    "latency_ms": round(latency_ms, 2),
                }
            )

        cache_key = guard.sanitized_query.lower().strip()
        if not history and not guard.pii_detected and not guard.advice_disclaimer:
            cached = response_cache.get(cache_key)
            if cached and (time.time() - cached[0]) < cache_ttl_sec:
                latency_ms = (time.perf_counter() - start) * 1000.0
                body = dict(cached[1])
                body["latency_ms"] = round(latency_ms, 2)
                body["cost"] = {"cost_usd": 0.0, "cost_inr": 0.0, "cache_hit": True}
                audit.record(
                    session_id=session_id,
                    sanitized_query=guard.sanitized_query,
                    allowed=True,
                    block_reason=None,
                    pii_detected=[],
                    grounded=body["grounded"],
                    mode=body["mode"],
                    top_score=body["retrieval_debug"][0]["score"] if body["retrieval_debug"] else 0.0,
                    cited_urls=[c["url"] for c in body["citations"]],
                    latency_ms=latency_ms,
                    cost_usd=0.0,
                    cache_hit=True,
                )
                return jsonify(body)

        with kb_lock:
            retrieved = retriever.search(guard.sanitized_query, history=history, top_k=4)
        synthesis = synthesize_answer(guard.sanitized_query, retrieved)
        latency_ms = (time.perf_counter() - start) * 1000.0

        top_score = retrieved[0].score if retrieved else 0.0
        cited_urls = [c["url"] for c in synthesis.citations]

        audit.record(
            session_id=session_id,
            sanitized_query=guard.sanitized_query,
            allowed=True,
            block_reason=None,
            pii_detected=guard.pii_detected,
            grounded=synthesis.grounded,
            mode=synthesis.mode,
            top_score=top_score,
            cited_urls=cited_urls,
            latency_ms=latency_ms,
            cost_usd=synthesis.cost_usd,
            cache_hit=False,
        )

        response_body = {
            "api_version": "v1",
            "answer": synthesis.answer,
            "citations": synthesis.citations,
            "follow_ups": synthesis.follow_ups,
            "grounded": synthesis.grounded,
            "mode": synthesis.mode,
            "structured_card": synthesis.structured_card,
            "verification": synthesis.verification,
            "guardrails": {
                "allowed": True,
                "block_reason": None,
                "pii_detected": guard.pii_detected,
                "policy_notice": guard.policy_notice,
                "action_redirect": False,
                "advice_disclaimer": guard.advice_disclaimer,
            },
            "retrieval_debug": [
                {
                    "chunk_id": rc.chunk.chunk_id,
                    "title": rc.chunk.title,
                    "section": rc.chunk.section,
                    "score": rc.score,
                    "bm25": rc.bm25_score,
                    "cosine": rc.cosine_score,
                }
                for rc in retrieved
            ],
            "cost": {
                "cost_usd": synthesis.cost_usd,
                "cost_inr": synthesis.cost_inr,
                "tokens": synthesis.tokens or {},
                "cache_hit": False,
            },
            "latency_ms": round(latency_ms, 2),
        }

        if not history and not guard.pii_detected and not guard.advice_disclaimer and synthesis.grounded:
            if len(response_cache) > 500:
                response_cache.clear()
            response_cache[cache_key] = (time.time(), response_body)

        return jsonify(response_body)

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5050"))
    app.run(host="127.0.0.1", port=port, debug=False)
