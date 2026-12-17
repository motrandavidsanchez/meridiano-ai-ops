# Fase 1: RAG empresarial con permisos

Objetivo, decisiones y mínimo viable: ver [ROADMAP](../ROADMAP.md#fase-1--rag-empresarial-con-permisos-semanas-13).

## Semana 1: base local, RLS y corpus sintético

### Qué quedó hecho

- `make up` levanta ParadeDB (`paradedb/paradedb:0.28.1-pg17`, Postgres 17 + pgvector + pg_search) y aplica las migraciones SQL.
- Esquema `documents` / `chunks` con `area`, `page`, `bbox`, `heading_path` y `embedding vector(1024)`.
- RLS por área ([ADR 0001](../adr/0001-rls-vs-filtro-en-app.md)) con un rol de la API sin privilegios.
- `make corpus` genera el corpus sintético en un contenedor (Faker `es_AR` + Jinja + WeasyPrint), reproducible con semilla fija (dos corridas dan el mismo SHA-256 por PDF).
- `make seed` genera el corpus y carga los metadatos de los documentos. Los chunks llegan en la semana 2, con Docling.

### Corpus (semilla 42)

| Área | Documentos | Páginas | Contenido |
| --- | --- | --- | --- |
| finance | 5 | 15 | Contratos marco con clientes y proveedores (anexo con tabla de condiciones) |
| sales | 3 | 10 | Listas de precios: tablas multipágina con encabezado repetido y celdas combinadas |
| support | 2 | 4 | Políticas de devoluciones y de garantías (tabla con celdas combinadas) |
| operations | 1 | 2 | Procedimiento de despacho y remitos |
| **Total** | **11** | **31** | |

### Evidencia

- `make test`: 28 tests en verde (27 de RLS y 1 de carga).
- Con `ALTER TABLE chunks DISABLE ROW LEVEL SECURITY` fallan 10 tests de aislamiento; al reactivarlo vuelven a pasar.

### Pendiente para la semana 2

- 1 o 2 PDFs "escaneados" (rasterizados con ruido) para el OCR de Docling.
- Ingesta con Docling → chunks con heading path, tablas y `table_summary`.
- Embeddings `bge-m3` con Ollama, FTS en español con `unaccent`, y la API con JWT.
