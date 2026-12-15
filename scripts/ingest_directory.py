"""Batch ingestor for local HTML/sitemap exports or AU-provided Phase 3 page bundles."""

from __future__ import annotations

import argparse
from pathlib import Path

from backend.ingest import apply_delta_update, parse_html_to_document


def ingest_html_folder(folder: Path, kb_path: Path, base_url: str, category: str) -> None:
    """Ingest a folder of saved .html/.htm pages into au_bank_kb.json via SHA-256 delta update."""
    docs = []
    for html_file in sorted(folder.rglob("*.htm*")):
        rel = html_file.relative_to(folder).as_posix()
        slug = rel.rsplit(".", 1)[0].strip("/").replace("/", "-")
        url = f"{base_url.rstrip('/')}/{rel.rsplit('.', 1)[0]}"
        docs.append(
            parse_html_to_document(
                doc_id=f"live-{slug}",
                url=url,
                category=category,
                html_content=html_file.read_text(encoding="utf-8", errors="ignore"),
            )
        )
    stats = apply_delta_update(kb_path, docs)
    print(f"Delta Ingest Complete: {stats}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Ingest AU Bank HTML exports into au_bank_kb.json")
    p.add_argument("--dir", required=True, help="Directory containing exported HTML files")
    p.add_argument("--kb", default="data/au_bank_kb.json", help="Target KB JSON file")
    p.add_argument("--base-url", default="https://www.au.bank.in", help="Canonical base URL")
    p.add_argument("--category", default="AU Bank Pages", help="Default category label")
    args = p.parse_args()
    ingest_html_folder(Path(args.dir), Path(args.kb), args.base_url, args.category)
