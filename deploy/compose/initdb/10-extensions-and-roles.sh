#!/usr/bin/env bash
# Corre una sola vez, cuando el volumen de datos está vacío.
# Crea las extensiones y los roles sin privilegios que usa la API.
set -euo pipefail

psql -v ON_ERROR_STOP=1 \
  --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  -v app_user="$APP_DB_USER" -v app_password="$APP_DB_PASSWORD" -v db="$POSTGRES_DB" <<'SQL'
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS pg_search;

-- Rol de grupo con los permisos de lectura (las migraciones le dan los GRANT).
-- Tiene nombre fijo para que el SQL de las migraciones no dependa de .env.
CREATE ROLE meridiano_reader NOLOGIN NOSUPERUSER NOBYPASSRLS;

-- Rol de login de la API: sin superusuario, sin BYPASSRLS, sin crear objetos.
CREATE ROLE :"app_user" LOGIN PASSWORD :'app_password'
  NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS IN ROLE meridiano_reader;

REVOKE ALL ON DATABASE :"db" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"db" TO :"app_user";
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO :"app_user";
SQL
