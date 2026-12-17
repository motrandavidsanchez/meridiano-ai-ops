"""Load the synthetic corpus manifest into `documents` (metadata only; chunks come in week 2).

Usage: python -m search_api.seed data/synthetic/output
"""

import json
import sys
from pathlib import Path

from search_api.db import connect_admin

UPSERT_SQL = """
INSERT INTO documents (id, area, doc_type, title, source_path, page_count, sha256)
VALUES (%(doc_id)s, %(area)s, %(doc_type)s, %(title)s, %(source_path)s, %(pages)s, %(sha256)s)
ON CONFLICT (id) DO UPDATE SET
    area = EXCLUDED.area,
    doc_type = EXCLUDED.doc_type,
    title = EXCLUDED.title,
    source_path = EXCLUDED.source_path,
    page_count = EXCLUDED.page_count,
    sha256 = EXCLUDED.sha256
"""


def load_manifest(corpus_dir: Path) -> int:
    manifest = json.loads((corpus_dir / "manifest.json").read_text())
    documents = manifest["documents"]
    with connect_admin() as conn, conn.cursor() as cur:
        for doc in documents:
            cur.execute(UPSERT_SQL, {**doc, "source_path": str(corpus_dir / doc["file"])})
    return len(documents)


def main() -> None:
    corpus_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/synthetic/output")
    print(f"Loaded {load_manifest(corpus_dir)} documents from {corpus_dir}")


if __name__ == "__main__":
    main()
