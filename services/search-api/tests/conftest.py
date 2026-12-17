from collections.abc import Iterator

import psycopg
import pytest

from search_api.config import AREAS
from search_api.db import connect_admin, connect_app

TEST_PREFIX = "rls-test-"


@pytest.fixture(scope="session")
def seeded_areas() -> Iterator[None]:
    """One document and two chunks per area, inserted as admin and removed at the end."""
    try:
        admin = connect_admin()
    except psycopg.OperationalError as exc:
        pytest.fail(f"Database not reachable, run `make up` first: {exc}")
    with admin:
        admin.execute("DELETE FROM documents WHERE id LIKE %s", (TEST_PREFIX + "%",))
        for area in AREAS:
            doc_id = f"{TEST_PREFIX}{area}"
            admin.execute(
                "INSERT INTO documents (id, area, doc_type, title, source_path, page_count, sha256)"
                " VALUES (%s, %s, 'test', %s, 'test.pdf', 1, 'test')",
                (doc_id, area, f"Documento de prueba de {area}"),
            )
            for n in (1, 2):
                admin.execute(
                    "INSERT INTO chunks (document_id, area, chunk_type, page, content)"
                    " VALUES (%s, %s, 'text', 1, %s)",
                    (doc_id, area, f"fragmento {n} de {area}"),
                )
        admin.commit()
        yield
        admin.execute("DELETE FROM documents WHERE id LIKE %s", (TEST_PREFIX + "%",))
        admin.commit()


@pytest.fixture
def app_conn(seeded_areas: None) -> Iterator[psycopg.Connection]:
    with connect_app() as conn:
        yield conn
