"""Sitemap discovery, delta ingestion, stale/conflict detection & versioned rollback."""

from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List
from urllib.parse import urlparse


EXCLUDED_PATH_PREFIXES = ("/login", "/netbanking", "/admin", "/auth", "/otp", "/session")
EXCLUDED_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".css", ".js", ".woff2")


class _SectionTextExtractor(HTMLParser):
    """Lightweight HTML-to-section parser stripping scripts, styles, and nav boilerplate."""

    SKIP_TAGS = {"script", "style", "noscript", "nav", "footer", "svg"}
    HEADING_TAGS = {"h1", "h2", "h3", "h4"}

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._in_heading = False
        self.title = ""
        self._in_title = False
        self.sections: List[Dict[str, str]] = []
        self._current_section = "Overview"
        self._buffer: List[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        t = tag.lower()
        if t in self.SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return
        if t == "title":
            self._in_title = True
        elif t in self.HEADING_TAGS:
            self._flush_section()
            self._in_heading = True
            self._buffer = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if self._skip_depth > 0:
            return
        if t == "title":
            self._in_title = False
        elif t in self.HEADING_TAGS and self._in_heading:
            heading = " ".join("".join(self._buffer).split())
            if heading:
                self._current_section = heading
            self._in_heading = False
            self._buffer = []

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if self._in_title:
            self.title += data
            return
        self._buffer.append(data)

    def _flush_section(self) -> None:
        text = " ".join("".join(self._buffer).split())
        if len(text) >= 25:
            self.sections.append({"section": self._current_section, "text": text})
        self._buffer = []

    def finalize(self) -> tuple[str, List[Dict[str, str]]]:
        self._flush_section()
        return self.title.strip(), self.sections


@dataclass
class DeltaIngestStats:
    total_pages: int
    added_or_updated: int
    skipped_unchanged: int
    total_chunks: int


@dataclass
class CrawlHealthReport:
    version_id: str
    last_refresh_utc: str
    status: str
    documents_count: int
    chunks_count: int
    stale_doc_ids: List[str] = field(default_factory=list)
    conflict_warnings: List[str] = field(default_factory=list)
    failures: List[str] = field(default_factory=list)
    history_versions: List[str] = field(default_factory=list)


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def parse_sitemap_xml(xml_text: str, allowed_host: str = "www.au.bank.in") -> List[str]:
    """Extract canonical, deduplicated authorised public URLs from sitemap XML."""
    root = ET.fromstring(xml_text)
    seen = set()
    urls: List[str] = []
    for elem in root.iter():
        if elem.tag.endswith("loc") and elem.text:
            raw_url = elem.text.strip()
            parsed = urlparse(raw_url)
            if parsed.netloc and parsed.netloc.lower() != allowed_host.lower():
                continue
            path_lower = parsed.path.lower()
            if any(path_lower.startswith(p) for p in EXCLUDED_PATH_PREFIXES):
                continue
            if any(path_lower.endswith(ext) for ext in EXCLUDED_EXTENSIONS):
                continue
            # Canonicalize by stripping query params and trailing slash
            canonical = f"{parsed.scheme or 'https'}://{parsed.netloc}{parsed.path.rstrip('/')}"
            if canonical not in seen:
                seen.add(canonical)
                urls.append(canonical)
    return urls


def parse_html_to_document(
    *,
    doc_id: str,
    url: str,
    category: str,
    html_content: str,
    last_updated: str | None = None,
) -> dict:
    """Convert raw HTML page into structured, chunked KB document with SHA-256 hash."""
    parser = _SectionTextExtractor()
    parser.feed(html_content)
    title, sections = parser.finalize()
    if not title:
        title = doc_id.replace("-", " ").title()

    chunks = []
    full_text_parts = []
    for idx, sec in enumerate(sections, start=1):
        words = sec["text"].split()
        if len(words) <= 85:
            chunks.append(
                {
                    "chunk_id": f"{doc_id}-{idx}",
                    "section": sec["section"],
                    "text": sec["text"],
                }
            )
        else:
            step = 70
            sub = 1
            for start in range(0, len(words), step):
                part = " ".join(words[start : start + 85])
                chunks.append(
                    {
                        "chunk_id": f"{doc_id}-{idx}-{sub}",
                        "section": sec["section"],
                        "text": part,
                    }
                )
                sub += 1
        full_text_parts.append(sec["text"])

    combined_text = re.sub(r"\s+", " ", " ".join(full_text_parts)).strip()
    return {
        "doc_id": doc_id,
        "title": title,
        "category": category,
        "url": url,
        "last_updated": last_updated or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "content_hash": content_hash(combined_text),
        "keywords": [],
        "chunks": chunks,
    }


def detect_stale_and_conflicts(documents: List[dict], max_age_days: int = 30) -> tuple[List[str], List[str]]:
    """Detect stale documents (> max_age_days) and duplicate URLs/titles with differing content."""
    now = datetime.now(timezone.utc).date()
    stale: List[str] = []
    conflicts: List[str] = []
    seen_urls: Dict[str, str] = {}

    for doc in documents:
        doc_id = doc["doc_id"]
        lu = doc.get("last_updated", "")
        try:
            dt = datetime.strptime(lu, "%Y-%m-%d").date()
            if (now - dt).days > max_age_days:
                stale.append(doc_id)
        except ValueError:
            stale.append(doc_id)

        url = doc.get("url", "").rstrip("/")
        h = doc.get("content_hash") or content_hash(" ".join(c["text"] for c in doc.get("chunks", [])))
        if url in seen_urls and seen_urls[url] != h:
            conflicts.append(f"Conflicting content detected for URL {url} (doc_id={doc_id})")
        seen_urls[url] = h

    return stale, conflicts


def apply_delta_update(kb_path: Path, incoming_docs: List[dict]) -> DeltaIngestStats:
    """Incrementally merge only new or hash-changed pages into the JSON knowledge base."""
    raw = json.loads(kb_path.read_text(encoding="utf-8"))
    existing_by_id: Dict[str, dict] = {d["doc_id"]: d for d in raw.get("documents", [])}

    added_or_updated = 0
    skipped = 0
    for doc in incoming_docs:
        prev = existing_by_id.get(doc["doc_id"])
        if prev and prev.get("content_hash") == doc.get("content_hash"):
            skipped += 1
            continue
        existing_by_id[doc["doc_id"]] = doc
        added_or_updated += 1

    updated_docs = list(existing_by_id.values())
    raw["documents"] = updated_docs
    kb_path.write_text(json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8")

    total_chunks = sum(len(d.get("chunks", [])) for d in updated_docs)
    return DeltaIngestStats(
        total_pages=len(incoming_docs),
        added_or_updated=added_or_updated,
        skipped_unchanged=skipped,
        total_chunks=total_chunks,
    )


class AdminCrawlController:
    """Manages scheduled/on-demand KB refresh, stale/conflict checks, and version rollback."""

    def __init__(self, kb_path: Path) -> None:
        self.kb_path = Path(kb_path)
        self._snapshots: List[tuple[str, str]] = []  # (version_id, raw_json)
        self._last_refresh = datetime.now(timezone.utc).isoformat()
        self._failures: List[str] = []
        self._save_snapshot("v2026.12.1-initial")

    def _save_snapshot(self, version_id: str) -> None:
        raw_text = self.kb_path.read_text(encoding="utf-8")
        self._snapshots.append((version_id, raw_text))
        if len(self._snapshots) > 10:
            self._snapshots.pop(0)

    def status(self) -> dict:
        raw = json.loads(self.kb_path.read_text(encoding="utf-8"))
        docs = raw.get("documents", [])
        stale, conflicts = detect_stale_and_conflicts(docs)
        chunks_count = sum(len(d.get("chunks", [])) for d in docs)
        report = CrawlHealthReport(
            version_id=self._snapshots[-1][0] if self._snapshots else "unknown",
            last_refresh_utc=self._last_refresh,
            status="healthy" if not conflicts and not self._failures else "warning",
            documents_count=len(docs),
            chunks_count=chunks_count,
            stale_doc_ids=stale,
            conflict_warnings=conflicts,
            failures=list(self._failures),
            history_versions=[v for v, _ in self._snapshots],
        )
        return asdict(report)

    def trigger_refresh(self, incoming_docs: List[dict] | None = None) -> dict:
        """Run delta refresh (from supplied docs or re-verify existing KB) and snapshot."""
        stats = apply_delta_update(self.kb_path, incoming_docs or [])
        self._last_refresh = datetime.now(timezone.utc).isoformat()
        new_ver = f"v{datetime.now(timezone.utc).strftime('%Y%m%d.%H%M%S')}"
        self._save_snapshot(new_ver)
        return {"refresh_stats": asdict(stats), "health": self.status()}

    def rollback(self, target_version: str | None = None) -> dict:
        """Rollback KB to previous or specified snapshot version."""
        if len(self._snapshots) < 2 and not target_version:
            return {"rolled_back": False, "reason": "Already at earliest snapshot.", "health": self.status()}

        if target_version:
            match = [s for s in self._snapshots if s[0] == target_version]
            if not match:
                return {"rolled_back": False, "reason": f"Version {target_version} not found.", "health": self.status()}
            ver, raw_text = match[-1]
        else:
            self._snapshots.pop()
            ver, raw_text = self._snapshots[-1]

        self.kb_path.write_text(raw_text, encoding="utf-8")
        return {"rolled_back": True, "active_version": ver, "health": self.status()}
