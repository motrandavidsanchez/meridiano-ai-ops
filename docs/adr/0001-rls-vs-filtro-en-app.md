# ADR 0001: el permiso por área vive en la base (RLS), no en la aplicación

- **Estado:** aceptada
- **Fecha:** 2026-12-17
- **Fase:** 1

## Contexto

El buscador interno indexa documentos de Finanzas, Comercial, Soporte y Operaciones. Un usuario de Soporte nunca puede recuperar un fragmento de Finanzas, y en la Fase 2 el mismo buscador pasa a ser una herramienta de un agente con LLM. Cualquier camino de lectura nuevo (otro endpoint, un servidor MCP, una consulta escrita a mano en un apuro) tiene que heredar el permiso sin que nadie se acuerde de agregarlo.

## Decisión

El aislamiento por área se aplica con Row-Level Security de PostgreSQL:

- `documents` y `chunks` tienen columna `area`, con `ENABLE` y `FORCE ROW LEVEL SECURITY`.
- La API se conecta con `meridiano_app`, que no es superusuario ni tiene `BYPASSRLS`, y solo hereda `SELECT` de `meridiano_reader`. No puede escribir, desactivar RLS ni cambiar de rol.
- Cada transacción declara las áreas del usuario con `set_config('app.user_areas', ..., true)`, el equivalente a `SET LOCAL`, que se descarta al terminar. Las áreas salen del JWT verificado (semana 2).
- Falla cerrado: si la variable no está definida o está vacía, no se ve ninguna fila.
- `chunks` referencia `documents (id, area)` con una FK compuesta, así un fragmento no puede quedar en un área distinta a la de su documento.
- Migraciones y carga de datos usan el rol administrador, que nunca atiende requests.

## Alternativas consideradas

- **Filtro `WHERE area = ANY(...)` en cada consulta de la aplicación.** Es más simple al principio, pero un solo olvido filtra datos, y el agente de la Fase 2 multiplica los caminos de lectura. Descartada.
- **Un esquema o una base por área.** Aísla fuerte, pero la búsqueda híbrida tiene que cruzar áreas para usuarios con varias, y multiplica migraciones e índices. Descartada.
- **Un rol de base por usuario o área.** Obliga a manejar un pool de conexiones por rol y no escala a permisos más finos (ACL por documento). Descartada para esta fase.

## Consecuencias

- La garantía la da la base: los tests de `services/search-api/tests/test_rls.py` corren como `meridiano_app` y verifican el aislamiento sin pasar por la aplicación. Con RLS desactivado en `chunks`, 10 de esos tests fallan.
- La API sigue siendo responsable de una cosa: poner en `app.user_areas` lo que dice el JWT verificado, y nada más. Las credenciales de `meridiano_app` no pueden exponerse, porque quien las tenga puede declarar cualquier área. `set_user_areas` valida contra la lista de áreas conocidas.
- La variable se lee con una función `STABLE`, así el planificador puede usar el índice por `area`. Hay que medir el costo cuando el corpus crezca.
- Con PgBouncer en modo transacción, `set_config(..., true)` sigue siendo seguro porque vive solo dentro de la transacción.
