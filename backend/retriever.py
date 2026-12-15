"""Hybrid BM25 + TF-IDF cosine retriever with Hinglish/Hindi, typo correction & reload support."""

from __future__ import annotations

import difflib
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence

import numpy as np

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for",
    "from", "how", "i", "in", "is", "it", "me", "my", "of", "on", "or", "the",
    "to", "what", "when", "where", "which", "who", "will", "with", "you", "your",
    "about", "tell", "give", "please", "want", "know", "au", "bank", "small",
    "finance", "hai", "kya", "kaise", "kitna", "kitni", "mujhe", "batao", "ke",
    "ka", "ki", "ko", "mein", "me", "se", "par", "aur", "ya", "today", "now",
    "currently", "latest", "explain", "check", "price", "value", "much", "many",
    "get", "earn", "should", "need", "next", "simple", "language", "find",
}

SYNONYM_MAP: Dict[str, List[str]] = {
    "fd": ["fixed", "deposit"],
    "rd": ["recurring", "deposit"],
    "cc": ["credit", "card"],
    "pl": ["personal", "loan"],
    "hl": ["home", "loan"],
    "lap": ["loan", "against", "property"],
    "vkyc": ["video", "kyc"],
    "amb": ["average", "monthly", "balance", "minimum", "charges"],
    "sr": ["service", "request", "complaint"],
    "byaj": ["interest", "rate"],
    "khata": ["account", "savings"],
    "bachat": ["savings", "account"],
    "shikayat": ["complaint", "grievance", "escalation"],
    "dhokha": ["fraud", "scam", "cyber"],
    "chori": ["lost", "stolen", "block"],
    "charges": ["fee", "fees", "charges", "schedule"],
    "fee": ["charges", "fees", "schedule"],
    "fees": ["charges", "fee", "schedule"],
    "rate": ["interest", "rates", "slab"],
    "rates": ["interest", "rate", "slab"],
    "app": ["au", "0101", "mobile", "netbanking"],
    "lounge": ["airport", "railway", "zenith", "lit", "vetta", "altura"],
    "metal": ["zenith", "zenith+"],
    "customizable": ["lit"],
    "calculate": ["savings", "interest", "slab", "fixed", "deposit"],
    "interest": ["rate", "rates", "slab"],
    "compare": ["vs", "difference", "comparison"],
    "suitable": ["digital", "royale", "platinum", "value", "savings"],
    "documents": ["aadhaar", "pan", "eligibility", "kyc"],
    "unable": ["customer", "care", "complaint", "grievance", "support", "helpline"],
    "stuck": ["customer", "care", "complaint", "grievance", "support", "helpline"],
    "fail": ["customer", "care", "complaint", "grievance", "support"],
    "failed": ["customer", "care", "complaint", "grievance", "support"],
    "problem": ["customer", "care", "complaint", "grievance", "support"],
    "open": ["opening", "digital", "video", "kyc", "eligibility"],
    "paisa": ["transfer", "limit", "upi"],
    "bhej": ["transfer", "upi", "limit"],
    "din": ["daily", "limit"],
    # Hindi Devanagari mappings
    "ब्याज": ["interest", "rate", "slab"],
    "खाता": ["savings", "account"],
    "बचत": ["savings", "account"],
    "एफडी": ["fixed", "deposit"],
    "क्रेडिट": ["credit", "card"],
    "कार्ड": ["credit", "card"],
    "लोन": ["loan", "personal"],
    "ऋण": ["loan", "personal"],
    "शिकायत": ["complaint", "grievance"],
    "केवाईसी": ["video", "kyc"],
    "धोखाधड़ी": ["fraud", "cyber"],
    "यूपीआई": ["upi", "limit", "transfer"],
    "दैनिक": ["daily", "limit"],
    "सीमा": ["limit", "daily"],
}

ENTITY_KEYWORDS = {
    "lit": "credit-card-lit",
    "zenith": "credit-card-zenith-plus",
    "zenith+": "credit-card-zenith-plus",
    "vetta": "credit-card-vetta-altura",
    "altura": "credit-card-vetta-altura",
    "savings": "savings-interest-rates",
    "fd": "fixed-deposits",
    "rd": "recurring-deposits",
    "personal": "personal-loans",
    "home": "home-and-vehicle-loans",
    "vkyc": "video-kyc-banking",
    "0101": "au-0101-digital-banking",
    "nri": "nri-banking",
}


def tokenize(text: str, expand: bool = False) -> List[str]:
    """Lowercase tokenizer supporting English, Hinglish, and Devanagari keywords."""
    cleaned = re.sub(r"[^a-z0-9+%₹.\u0900-\u097f\s]", " ", text.lower())
    raw_tokens = [t.strip(".") for t in cleaned.split() if t.strip(".")]
    tokens = [t for t in raw_tokens if t not in STOPWORDS and len(t) > 1]
    if not expand:
        return tokens

    expanded = list(tokens)
    for tok in tokens:
        if tok in SYNONYM_MAP:
            expanded.extend(SYNONYM_MAP[tok])
    return expanded


@dataclass
class IndexedChunk:
    doc_id: str
    chunk_id: str
    title: str
    category: str
    url: str
    last_updated: str
    section: str
    text: str
    tokens: List[str]
    tf: Counter


@dataclass
class RetrievedChunk:
    chunk: IndexedChunk
    score: float
    bm25_score: float
    cosine_score: float


class HybridRetriever:
    """Combines BM25, TF-IDF cosine, typo correction, and entity-diverse ranking."""

    def __init__(self, kb_path: Path) -> None:
        self.kb_path = Path(kb_path)
        self.metadata: dict = {}
        self.documents: List[dict] = []
        self.chunks: List[IndexedChunk] = []
        self.vocab: Dict[str, int] = {}
        self.vocab_words: List[str] = []
        self.reload()

    def reload(self) -> None:
        """Load or reload knowledge base and rebuild search indices."""
        raw = json.loads(self.kb_path.read_text(encoding="utf-8"))
        self.metadata = raw.get("metadata", {})
        self.documents = raw.get("documents", [])
        self.chunks = []

        for doc in self.documents:
            kw_str = " ".join(doc.get("keywords", []))
            for ch in doc.get("chunks", []):
                index_text = f"{doc['title']} {doc['category']} {ch['section']} {kw_str} {ch['text']}"
                toks = tokenize(index_text, expand=False)
                self.chunks.append(
                    IndexedChunk(
                        doc_id=doc["doc_id"],
                        chunk_id=ch["chunk_id"],
                        title=doc["title"],
                        category=doc["category"],
                        url=doc["url"],
                        last_updated=doc.get("last_updated", "2026-12-01"),
                        section=ch["section"],
                        text=ch["text"],
                        tokens=toks,
                        tf=Counter(toks),
                    )
                )

        self._build_indices()

    def _build_indices(self) -> None:
        n_docs = len(self.chunks)
        vocab: Dict[str, int] = {}
        df: Counter = Counter()
        lengths = []

        for ch in self.chunks:
            lengths.append(len(ch.tokens))
            for term in set(ch.tokens):
                df[term] += 1
                if term not in vocab:
                    vocab[term] = len(vocab)

        self.vocab = vocab
        self.vocab_words = [w for w in vocab.keys() if len(w) >= 4 and w.isalpha()]
        self.avgdl = sum(lengths) / max(n_docs, 1)
        self.idf: Dict[str, float] = {}
        for term, freq in df.items():
            self.idf[term] = math.log((n_docs - freq + 0.5) / (freq + 0.5) + 1.0)

        matrix = np.zeros((n_docs, len(vocab)), dtype=np.float32)
        for row_idx, ch in enumerate(self.chunks):
            for term, count in ch.tf.items():
                col_idx = vocab[term]
                matrix[row_idx, col_idx] = (1.0 + math.log(count)) * self.idf[term]
            norm = float(np.linalg.norm(matrix[row_idx]))
            if norm > 0:
                matrix[row_idx] /= norm
        self.tfidf_matrix = matrix

    def _correct_typos(self, tokens: List[str]) -> List[str]:
        """Resolve common customer spelling mistakes against known banking vocabulary."""
        out: List[str] = []
        for tok in tokens:
            out.append(tok)
            if tok not in self.vocab and tok not in SYNONYM_MAP and len(tok) >= 4 and tok.isalpha():
                matches = difflib.get_close_matches(tok, self.vocab_words, n=1, cutoff=0.78)
                if matches:
                    corr = matches[0]
                    out.append(corr)
                    if corr in SYNONYM_MAP:
                        out.extend(SYNONYM_MAP[corr])
        return out

    def _bm25_scores(self, query_tokens: Sequence[str], k1: float = 1.5, b: float = 0.75) -> np.ndarray:
        scores = np.zeros(len(self.chunks), dtype=np.float32)
        if not query_tokens:
            return scores
        for idx, ch in enumerate(self.chunks):
            dl = len(ch.tokens)
            score = 0.0
            for term in set(query_tokens):
                if term not in ch.tf:
                    continue
                tf = ch.tf[term]
                idf = self.idf.get(term, 0.0)
                denom = tf + k1 * (1.0 - b + b * dl / max(self.avgdl, 1.0))
                score += idf * (tf * (k1 + 1.0)) / max(denom, 1e-6)
            scores[idx] = score / (score + 4.5) if score > 0 else 0.0
        return scores

    def _cosine_scores(self, query_tokens: Sequence[str]) -> np.ndarray:
        if not query_tokens or not self.vocab:
            return np.zeros(len(self.chunks), dtype=np.float32)
        q_vec = np.zeros(len(self.vocab), dtype=np.float32)
        q_tf = Counter(query_tokens)
        for term, count in q_tf.items():
            if term in self.vocab:
                q_vec[self.vocab[term]] = (1.0 + math.log(count)) * self.idf.get(term, 1.0)
        norm = float(np.linalg.norm(q_vec))
        if norm == 0:
            return np.zeros(len(self.chunks), dtype=np.float32)
        q_vec /= norm
        return self.tfidf_matrix @ q_vec

    def search(
        self,
        query: str,
        history: Sequence[dict] | None = None,
        top_k: int = 4,
        min_score: float = 0.22,
    ) -> List[RetrievedChunk]:
        """Retrieve top_k approved chunks with typo tolerance, multi-turn context & diversity."""
        q_tokens = self._correct_typos(tokenize(query, expand=True))

        if history and len(q_tokens) <= 5:
            prior_user_msgs = [m.get("content", "") for m in history if m.get("role") == "user"]
            if prior_user_msgs:
                context_tokens = self._correct_typos(tokenize(prior_user_msgs[-1], expand=True))[:6]
                q_tokens = q_tokens + context_tokens

        bm25 = self._bm25_scores(q_tokens)
        cos = self._cosine_scores(q_tokens)
        combined = 0.55 * bm25 + 0.45 * cos

        ranked_indices = np.argsort(-combined)
        unique_q = set(q_tokens)
        candidates: List[RetrievedChunk] = []

        for idx in ranked_indices:
            score = float(combined[idx])
            if score < min_score:
                continue
            ch = self.chunks[int(idx)]
            matched_terms = len(unique_q.intersection(ch.tf.keys()))
            if len(unique_q) >= 3 and matched_terms < 2 and score < 0.42:
                continue
            candidates.append(
                RetrievedChunk(
                    chunk=ch,
                    score=round(score, 4),
                    bm25_score=round(float(bm25[idx]), 4),
                    cosine_score=round(float(cos[idx]), 4),
                )
            )

        target_docs = []
        for tok in unique_q:
            if tok in ENTITY_KEYWORDS and ENTITY_KEYWORDS[tok] not in target_docs:
                target_docs.append(ENTITY_KEYWORDS[tok])

        if len(target_docs) >= 2 and candidates:
            picked: List[RetrievedChunk] = []
            picked_ids = set()
            for doc_id in target_docs:
                for cand in candidates:
                    if cand.chunk.doc_id == doc_id and cand.chunk.chunk_id not in picked_ids:
                        picked.append(cand)
                        picked_ids.add(cand.chunk.chunk_id)
                        break
            for cand in candidates:
                if len(picked) >= top_k:
                    break
                if cand.chunk.chunk_id not in picked_ids:
                    picked.append(cand)
                    picked_ids.add(cand.chunk.chunk_id)
            return picked[:top_k]

        return candidates[:top_k]
