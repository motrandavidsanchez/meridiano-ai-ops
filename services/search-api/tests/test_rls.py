"""Area isolation is enforced by Postgres, not by application code.

All queries run as the unprivileged API role; the only input is `app.user_areas`.
"""

import psycopg
import pytest

from search_api.config import AREAS
from search_api.db import connect_admin, set_user_areas

from .conftest import TEST_PREFIX

DOCS_SQL = "SELECT area FROM documents WHERE id LIKE %s"
CHUNKS_SQL = "SELECT area FROM chunks WHERE document_id LIKE %s"


def visible_areas(conn: psycopg.Connection, sql: str, areas: list[str] | None) -> set[str]:
    with conn.transaction(), conn.cursor() as cur:
        if areas is not None:
            set_user_areas(cur, areas)
        cur.execute(sql, (TEST_PREFIX + "%",))
        return {row[0] for row in cur.fetchall()}


@pytest.mark.parametrize("sql", [DOCS_SQL, CHUNKS_SQL], ids=["documents", "chunks"])
@pytest.mark.parametrize("area", AREAS)
def test_user_only_sees_own_area(app_conn: psycopg.Connection, sql: str, area: str) -> None:
    assert visible_areas(app_conn, sql, [area]) == {area}


def test_same_query_two_users_disjoint_results(app_conn: psycopg.Connection) -> None:
    support = visible_areas(app_conn, CHUNKS_SQL, ["support"])
    finance = visible_areas(app_conn, CHUNKS_SQL, ["finance"])
    assert support == {"support"}
    assert finance == {"finance"}


def test_user_with_several_areas_sees_all_of_them(app_conn: psycopg.Connection) -> None:
    assert visible_areas(app_conn, CHUNKS_SQL, ["support", "operations"]) == {
        "support",
        "operations",
    }


@pytest.mark.parametrize("sql", [DOCS_SQL, CHUNKS_SQL], ids=["documents", "chunks"])
def test_no_areas_set_fails_closed(app_conn: psycopg.Connection, sql: str) -> None:
    assert visible_areas(app_conn, sql, None) == set()


def test_empty_areas_fails_closed(app_conn: psycopg.Connection) -> None:
    assert visible_areas(app_conn, CHUNKS_SQL, []) == set()


def test_area_scope_does_not_leak_to_next_transaction(app_conn: psycopg.Connection) -> None:
    assert visible_areas(app_conn, CHUNKS_SQL, ["finance"]) == {"finance"}
    # Same connection, new transaction without scope: the previous SET LOCAL is gone.
    assert visible_areas(app_conn, CHUNKS_SQL, None) == set()


def test_area_scope_is_discarded_on_rollback(app_conn: psycopg.Connection) -> None:
    with pytest.raises(RuntimeError), app_conn.transaction(), app_conn.cursor() as cur:
        set_user_areas(cur, ["finance"])
        raise RuntimeError("abort")
    assert visible_areas(app_conn, CHUNKS_SQL, None) == set()


@pytest.mark.parametrize("areas", [["hr"], ["support,finance"], ["support", "finance' OR true"]])
def test_set_user_areas_rejects_unknown_areas(
    app_conn: psycopg.Connection, areas: list[str]
) -> None:
    with app_conn.cursor() as cur, pytest.raises(ValueError):
        set_user_areas(cur, areas)
    app_conn.rollback()


@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO documents (id, area, doc_type, title, source_path, page_count, sha256)"
        " VALUES ('x', 'support', 't', 't', 'p', 1, 's')",
        "UPDATE chunks SET content = 'x'",
        "DELETE FROM chunks",
        "ALTER TABLE chunks DISABLE ROW LEVEL SECURITY",
        "ALTER TABLE chunks NO FORCE ROW LEVEL SECURITY",
        "DROP POLICY chunks_read_own_areas ON chunks",
        "SET ROLE meridiano_admin",
    ],
)
def test_app_role_cannot_write_or_weaken_rls(app_conn: psycopg.Connection, sql: str) -> None:
    with pytest.raises(psycopg.errors.InsufficientPrivilege), app_conn.transaction():
        app_conn.execute(sql)


def test_app_role_has_no_bypass_privileges(app_conn: psycopg.Connection) -> None:
    row = app_conn.execute(
        "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
    ).fetchone()
    assert row == (False, False)


def test_chunk_area_must_match_its_document(seeded_areas: None) -> None:
    with connect_admin() as admin, pytest.raises(psycopg.errors.ForeignKeyViolation):
        admin.execute(
            "INSERT INTO chunks (document_id, area, chunk_type, page, content)"
            " VALUES (%s, 'support', 'text', 1, 'mal etiquetado')",
            (TEST_PREFIX + "finance",),
        )
