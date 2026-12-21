# AGENTS.md

Instrucciones base para cualquier agente de código que trabaje en este repositorio (Claude Code, Cursor u otro). Es la fuente única: las configuraciones de `.claude/` y `.cursor/` la complementan, no la repiten.

## Qué es este proyecto

Portfolio de aprendizaje orientado al rol de Forward Deployed Engineer. Se construye un sistema de IA para **Distribuidora Meridiano**, una empresa ficticia de insumos industriales y ferretería mayorista, en 4 fases de 3 semanas. Cada semana se publica un post en LinkedIn (serie *Bitácora FDE: de cero a IA en producción*).

- Plan completo, decisiones y alcance por fase: [`docs/ROADMAP.md`](docs/ROADMAP.md). Leelo antes de proponer arquitectura o cambiar el alcance.
- Decisiones de arquitectura: `docs/adr/`. Detalle y resultados de cada fase: `docs/fases/`.
- Material de LinkedIn: `docs/linkedin/` (calendario de posts en `CALENDARIO.md`, estilo en `GUIA.md`). Está fuera de git: existe solo en la máquina del autor.

## Reglas que no se negocian

1. **Solo datos sintéticos.** Nada de datos, nombres, clientes, código ni documentos del trabajo real del autor, ni de ninguna empresa real. Los generadores viven en `data/synthetic/`.
2. **Costo cero.** Solo open source y free tiers. Antes de sumar una dependencia o servicio, verificar que no requiera pago ni tarjeta. Ver la sección "Restricción: costo cero" de `docs/ROADMAP.md`.
3. **Hardware acotado:** 16 GB de RAM, sin GPU dedicada. No proponer modelos locales de más de \~4B parámetros ni servicios pesados sin justificarlo.
4. **Alcance:** terminar el mínimo viable de las 4 fases antes que cualquier extra. Si algo no está en el mínimo viable de la fase actual, preguntá antes de hacerlo.
5. **Secretos:** nunca commitear `.env`, claves de API ni tokens. Usar `.env.example` con valores falsos.

## Invariantes de seguridad del sistema

Cualquier cambio que toque estas áreas tiene que preservarlas y, si es posible, sumar un test que lo demuestre:

- **Permisos en la base:** el aislamiento por área lo da Row-Level Security (`FORCE ROW LEVEL SECURITY`, rol sin privilegios, `SET LOCAL app.user_areas` por transacción). No reemplazar por filtros en la aplicación.
- **Identidad de punta a punta:** los servicios actúan con el JWT del usuario, que se propaga hasta los servidores MCP y el buscador. No crear cuentas de servicio privilegiadas para "simplificar".
- **El LLM nunca ejecuta mutaciones:** solo crea propuestas en `pending_actions`. La ejecución ocurre en el backend tras aprobación humana.
- **Idempotencia** en toda ejecución de acciones (clave guardada en tabla).
- **Citas validadas:** solo se aceptan `chunk_id` del conjunto recuperado.
- **Proveedor de LLM detrás de LiteLLM:** ningún servicio llama directo al SDK de un proveedor.

## Convenciones

- **Idioma:** código, identificadores, nombres de tablas y mensajes de log en inglés. Documentación, ADRs, commits y comunicación con el autor en español.
- **Commits:** estilo Conventional Commits en español (`feat(search-api): agrega búsqueda híbrida con RRF`). Commits chicos y enfocados.
- **Tags:** `fase-1` … `fase-4` al cerrar cada fase y `semana-NN` (`semana-01`, `semana-02`, …) al mergear el trabajo de una semana que no cierra fase. Los posts de LinkedIn apuntan a esos tags.
- **ADRs:** formato corto (contexto, decisión, alternativas, consecuencias) en `docs/adr/NNNN-titulo-en-kebab.md`. Toda decisión no trivial de arquitectura lleva su ADR.
- **Python:** 3.12, `uv` para dependencias, `ruff` para lint y formato, `pytest` para tests, tipado con type hints.
- **Comandos** (se crean en la semana 1): `make up`, `make seed`, `make test`, `make eval`. Si un comando no existe todavía, no lo inventes: revisá el `Makefile`.

## Estructura

Ver "Estructura del repositorio" en `docs/ROADMAP.md`. Resumen: `services/` (un directorio por servicio), `data/synthetic/`, `evals/`, `deploy/compose` y `deploy/k8s`, `roi/`, `docs/`.

## Cómo trabajar

- Antes de implementar algo de más de un archivo, proponé un plan corto y esperá confirmación.
- No agregues archivos ni carpetas fuera de lo pedido.
- Cuando una tarea genere evidencia útil para un post (una métrica, un antes/después, un test que falla y luego pasa), mencionalo al terminar.
- Los números que se publiquen tienen que salir de una ejecución real del repo, nunca estimados.

## Agentes especializados

Definidos en `.claude/agents/` (Claude Code) y `.cursor/agents/` (Cursor), con el mismo nombre en ambos:

- **`linkedin-writer`:** redacta los posts de la serie a partir de lo que hay en el repo. Solo se usa cuando se pide explícitamente. Su guía de estilo está en `docs/linkedin/GUIA.md`.
- **`tutor`:** explica al autor lo que se hizo (commits, archivos, conceptos) a su nivel y guarda cada explicación en `docs/aprendizaje/`, que está fuera de git. Es de solo lectura: no modifica código.

Si cambiás la instrucción de un subagente, actualizá las dos versiones (`.claude/agents/` y `.cursor/agents/`).
