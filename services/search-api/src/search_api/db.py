"""Database connections and the per-transaction area scope that RLS relies on."""

from collections.abc import Iterable

import psycopg

from search_api.config import AREAS, database_settings


def connect_app() -> psycopg.Connection:
    """Connection as the unprivileged API role. Every query is filtered by RLS."""
    return psycopg.connect(database_settings().conninfo(admin=False))


def connect_admin() -> psycopg.Connection:
    """Connection as the admin role. Only for migrations and data loading, never for requests."""
    return psycopg.connect(database_settings().conninfo(admin=True))


def set_user_areas(cur: psycopg.Cursor, areas: Iterable[str]) -> None:
    """Scope the current transaction to the given areas (equivalent to SET LOCAL).

    Must run inside an open transaction; the setting is discarded on commit or rollback.
    """
    areas = sorted(set(areas))
    unknown = [a for a in areas if a not in AREAS]
    if unknown:
        raise ValueError(f"Unknown areas: {unknown}")
    cur.execute("SELECT set_config('app.user_areas', %s, true)", (",".join(areas),))
