import json
from pathlib import Path

from search_api.db import connect_admin, connect_app, set_user_areas
from search_api.seed import load_manifest


def test_seeded_documents_keep_their_area(tmp_path: Path) -> None:
    docs = [
        {"doc_id": "seed-test-fin", "area": "finance", "doc_type": "t", "title": "Contrato",
         "file": "pdf/a.pdf", "pages": 3, "sha256": "x"},
        {"doc_id": "seed-test-sup", "area": "support", "doc_type": "t", "title": "Política",
         "file": "pdf/b.pdf", "pages": 2, "sha256": "y"},
    ]  # fmt: skip
    (tmp_path / "manifest.json").write_text(json.dumps({"seed": 1, "documents": docs}))
    try:
        assert load_manifest(tmp_path) == 2
        assert load_manifest(tmp_path) == 2  # idempotent
        with connect_app() as conn, conn.transaction(), conn.cursor() as cur:
            set_user_areas(cur, ["support"])
            cur.execute("SELECT id FROM documents WHERE id LIKE 'seed-test-%'")
            assert cur.fetchall() == [("seed-test-sup",)]
    finally:
        with connect_admin() as admin:
            admin.execute("DELETE FROM documents WHERE id LIKE 'seed-test-%'")
