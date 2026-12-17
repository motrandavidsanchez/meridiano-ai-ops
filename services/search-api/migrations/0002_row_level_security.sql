-- Aislamiento por área con Row-Level Security (ver docs/adr/0001).
--
-- La API abre cada transacción con
--     SELECT set_config('app.user_areas', 'support,operations', true);
-- (equivale a SET LOCAL: se descarta al terminar la transacción).
-- Si la variable no está definida o está vacía, no se ve ninguna fila.

CREATE FUNCTION app_user_areas() RETURNS text[]
    LANGUAGE sql STABLE
AS $$
    SELECT string_to_array(nullif(current_setting('app.user_areas', true), ''), ',')
$$;

ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE documents FORCE ROW LEVEL SECURITY;
ALTER TABLE chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE chunks FORCE ROW LEVEL SECURITY;

-- Solo hay políticas de lectura: el rol de la API no puede escribir.
CREATE POLICY documents_read_own_areas ON documents
    FOR SELECT TO meridiano_reader
    USING (area = ANY (app_user_areas()));

CREATE POLICY chunks_read_own_areas ON chunks
    FOR SELECT TO meridiano_reader
    USING (area = ANY (app_user_areas()));

GRANT SELECT ON documents, chunks TO meridiano_reader;
GRANT EXECUTE ON FUNCTION app_user_areas() TO meridiano_reader;
