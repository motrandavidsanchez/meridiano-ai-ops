"""Settings read from environment variables (see .env.example)."""

import os
from dataclasses import dataclass
from functools import cache

from psycopg.conninfo import make_conninfo

AREAS: tuple[str, ...] = ("finance", "sales", "support", "operations")


def _require(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing environment variable {name}; copy .env.example to .env")
    return value


@dataclass(frozen=True)
class DatabaseSettings:
    host: str
    port: int
    name: str
    admin_user: str
    admin_password: str
    app_user: str
    app_password: str

    def conninfo(self, *, admin: bool) -> str:
        user, password = (
            (self.admin_user, self.admin_password) if admin else (self.app_user, self.app_password)
        )
        return make_conninfo(
            host=self.host, port=self.port, dbname=self.name, user=user, password=password
        )


@cache
def database_settings() -> DatabaseSettings:
    return DatabaseSettings(
        host=os.environ.get("POSTGRES_HOST", "localhost"),
        port=int(os.environ.get("POSTGRES_PORT", "5432")),
        name=_require("POSTGRES_DB"),
        admin_user=_require("POSTGRES_ADMIN_USER"),
        admin_password=_require("POSTGRES_ADMIN_PASSWORD"),
        app_user=_require("APP_DB_USER"),
        app_password=_require("APP_DB_PASSWORD"),
    )
