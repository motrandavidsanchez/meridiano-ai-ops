"""Apply the plain SQL migrations in services/search-api/migrations, in order, once each."""

from pathlib import Path

from search_api.db import connect_admin

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "migrations"


def migrate() -> list[str]:
    applied_now: list[str] = []
    with connect_admin() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            " version text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
        )
        conn.commit()
        done = {row[0] for row in conn.execute("SELECT version FROM schema_migrations")}
        conn.commit()
        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            version = path.stem
            if version in done:
                continue
            with conn.transaction():
                conn.execute(path.read_text())
                conn.execute("INSERT INTO schema_migrations (version) VALUES (%s)", (version,))
            applied_now.append(version)
    return applied_now


def main() -> None:
    applied = migrate()
    print("Applied migrations: " + ", ".join(applied) if applied else "Database is up to date")


if __name__ == "__main__":
    main()
