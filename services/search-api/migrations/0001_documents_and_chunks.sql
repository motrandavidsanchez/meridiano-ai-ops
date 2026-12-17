-- Documentos del corpus y sus fragmentos (chunks).
-- Cada fila lleva el área dueña: sobre esa columna se aplica RLS (0002).

CREATE TABLE documents (
    id          text PRIMARY KEY,
    area        text NOT NULL CHECK (area IN ('finance', 'sales', 'support', 'operations')),
    doc_type    text NOT NULL,
    title       text NOT NULL,
    source_path text NOT NULL,
    page_count  integer NOT NULL CHECK (page_count > 0),
    sha256      text NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now(),
    -- Permite que chunks referencie (id, area) y herede el área del documento.
    UNIQUE (id, area)
);

CREATE TABLE chunks (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id  text NOT NULL,
    -- Copia del área del documento: la FK compuesta impide que difieran.
    area         text NOT NULL,
    chunk_type   text NOT NULL CHECK (chunk_type IN ('text', 'table', 'table_summary')),
    page         integer NOT NULL CHECK (page > 0),
    -- [x0, y0, x1, y1] en coordenadas de la página, según Docling.
    bbox         real[] CHECK (bbox IS NULL OR cardinality(bbox) = 4),
    heading_path text[] NOT NULL DEFAULT '{}',
    content      text NOT NULL,
    embedding    vector(1024),
    created_at   timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (document_id, area) REFERENCES documents (id, area)
        ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE INDEX chunks_document_id_idx ON chunks (document_id);
CREATE INDEX chunks_area_idx ON chunks (area);
