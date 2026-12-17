# Ruta FDE: de prototipo a producción en 12 semanas


## Hilo conductor

Las 4 fases construyen un solo sistema para **Distribuidora Meridiano**, una empresa ficticia de insumos industriales y ferretería mayorista, en el mismo repositorio y con datos sintéticos. Cada fase usa lo que entregó la anterior.

| Dato sintético | Área dueña | Fase donde se usa primero |
| --- | --- | --- |
| Contratos marco con clientes y proveedores | Finanzas / Comercial | Fase 1 (RAG) |
| Listas de precios con descuentos por volumen | Comercial | Fase 1 (tablas complejas) |
| Manuales y políticas (devoluciones, garantías) | Soporte / Operaciones | Fase 1 |
| Remitos | Operaciones | Fase 2 (agente) |
| Reclamos | Soporte | Fase 2 |
| Facturación | Finanzas | Fase 2 |

Cómo se encadenan:

1. **Fase 1 → 2:** el buscador con RBAC pasa a ser una herramienta del agente. El agente actúa con la identidad del usuario, así que el RLS sigue aplicando.
2. **Fase 2 → 3:** se evalúa ese mismo agente, no uno de juguete.
3. **Fase 3 → 4:** la tasa de resolución correcta (evals) y el costo por transacción (trazas) alimentan la calculadora de ROI.

Regla de alcance: terminar el mínimo viable de las 4 fases antes que cualquier extra.

## Restricción: costo cero

Todo corre con software open source o free tiers. Máquina de desarrollo: Ryzen 7 5700U (8 núcleos / 16 hilos), 16 GB de RAM, 256 GB de disco, sin GPU dedicada (Ollama corre en CPU).

| Necesidad | Elección |
| --- | --- |
| LLM principal (agente, generación RAG) | Gemini free tier (Google AI Studio), detrás de LiteLLM |
| LLM local (datos sensibles, clasificación del router) | Ollama + Qwen3 4B (q4) en CPU |
| Embeddings | `bge-m3` vía Ollama (multilingüe, 1024 dims) |
| Juez LLM | Modelo de otra familia que el agente (p. ej. Groq free tier), para evitar sesgo de autoevaluación |
| Base de datos | Imagen `paradedb/paradedb` (Postgres + pgvector + pg_search) |
| Observabilidad | Arize Phoenix (un contenedor, nativo de OpenTelemetry) |
| CI | GitHub Actions (repo público) + self-hosted runner en la máquina local para la suite nocturna |
| Kubernetes | k3s local; si no alcanza la RAM, VM ARM Always Free de Oracle Cloud (4 OCPU / 24 GB) |

Criterios:

- Ningún servicio depende de un proveedor de LLM concreto: todo pasa por LiteLLM, así que cambiar Gemini por un modelo local es configuración.
- Con 16 GB no entra un modelo de 8B+ junto con el resto del stack. El modelo local es chico a propósito, y esa diferencia de calidad entre local y externo se documenta como trade-off en la Fase 4.
- Vigilar disco: imágenes Docker y modelos de Ollama crecen rápido (`docker system prune` y `ollama rm` periódicos).

## Fase 1 — RAG empresarial con permisos (semanas 1–3)

**Proyecto:** buscador interno multi-tenant en FastAPI + PostgreSQL/pgvector que ingesta contratos, manuales y reportes tabulares de Finanzas, Soporte y Operaciones. Un usuario de Soporte nunca recupera fragmentos de Finanzas, y cada respuesta cita documento y página.

**Stack:** Python, FastAPI, ParadeDB (PostgreSQL + pgvector + pg_search), Docling, JWT, Ollama (`bge-m3`), LiteLLM.

**Decisiones clave:**

- Permisos con Row-Level Security (`FORCE ROW LEVEL SECURITY`, rol de DB sin privilegios, `SET LOCAL app.user_areas` por transacción).
- Chunking estructural con Docling: heading path al inicio del chunk; tablas con encabezado repetido + chunk `table_summary`; página y bbox guardados.
- Búsqueda híbrida: FTS en español con `unaccent` + vectorial, fusionadas con RRF en SQL. La imagen de ParadeDB se usa desde el día 1, así que pasar a BM25 real con `pg_search` no exige cambiar de imagen.
- Citas validadas después de generar: solo se aceptan `chunk_id` del conjunto recuperado.
- Corpus sintético realista: Faker `es_AR` + plantillas Jinja → PDF con WeasyPrint. Incluye tablas con celdas combinadas, tablas multipágina con encabezado repetido y 1–2 PDFs "escaneados" (rasterizados con ruido) para ejercitar el OCR de Docling.
- Golden set etiquetado por `doc_id + página + fragmento esperado`, no por `chunk_id`, para que sobreviva a los cambios de chunking.
- El search-api emite el JWT (claims: usuario, áreas) que después usan todos los servicios.

**Mínimo viable:**

- [ ] docker-compose con Postgres + pgvector + API
- [ ] Corpus sintético con tablas, ingestado con Docling
- [ ] RLS por área + auth JWT
- [ ] Búsqueda híbrida con RRF
- [ ] Respuestas con cita (documento + página) validada
- [ ] Suite de fugas en CI: 30–50 consultas adversariales, cero chunks de otra área
- [ ] Golden set de \~40 preguntas: recall@5 de BM25 vs vectorial vs híbrido

**Extras:** BM25 real con `pg_search`, reranker, ACL por documento, `DEPLOYMENT_NOTES.md`.

## Fase 2 — Agente operativo con Human-in-the-Loop (semanas 4–6)

**Proyecto:** agente de soporte y facturación que diagnostica reclamos cruzando pedidos y pagos vía servidores MCP propios. Antes de emitir un reembolso o cambiar un estado crítico, se detiene y pide aprobación en un panel React.

**Stack:** MCP SDK, Google ADK (modelo vía `LiteLlm`), FastAPI, PostgreSQL, React + Vite. OpenTelemetry desde el día 1, exportando a Phoenix.

**Decisiones clave:**

- Un servidor MCP de solo lectura (`mcp-orders`: pedidos, pagos) y otro de propuestas (`mcp-actions`).
- El LLM nunca ejecuta: `mcp-actions` solo expone herramientas `propose_*` (`propose_refund`, `propose_status_change`) que insertan en `pending_actions` (argumentos, justificación, evidencia). La ejecución real vive en el endpoint `POST /actions/{id}/approve` del backend, fuera del alcance del LLM.
- Idempotencia con clave guardada en tabla: un reintento no duplica el reembolso.
- Propagación de identidad: el agente reenvía el JWT del usuario como `Authorization` a los MCP (transporte streamable HTTP) y al buscador. Cada servicio valida el token y hace `SET LOCAL app.user_areas` desde los claims. No hay cuenta de servicio privilegiada.
- El buscador de la Fase 1 es una herramienta del agente (políticas de reembolso), con la identidad del usuario.
- Log de auditoría: quién pidió, qué propuso el agente, quién aprobó, qué se ejecutó.
- Panel de aprobación mínimo: lista de pendientes + detalle con aprobar/rechazar, sin design system. Es lo primero que se simplifica si la fase se atrasa.

**Mínimo viable:**

- [ ] Base transaccional sintética (clientes, pedidos, pagos, reclamos)
- [ ] 2 servidores MCP (lectura / escritura)
- [ ] 1 agente ADK con el buscador de la Fase 1 como herramienta
- [ ] Flujo de propuesta → aprobación en React → ejecución por backend
- [ ] Test de idempotencia
- [ ] Log de auditoría
- [ ] 4 escenarios de demo: cobro duplicado, pedido pago no entregado, reembolso parcial, caso ambiguo que pide más información

**Extras:** coordinación A2A (diagnóstico + políticas), comparación con LangGraph.

## Fase 3 — Evals, guardrails y observabilidad (semanas 7–9)

**Proyecto:** suite de regresión con más de 100 casos realistas (sintéticos) y adversariales para el agente de la Fase 2, en un pipeline que bloquea el despliegue si la fidelidad cae bajo el umbral o si el p95 de latencia se degrada, con trazas completas de cada llamada a herramientas.

**Stack:** DeepEval (encaja con pytest), OpenTelemetry, Arize Phoenix autohospedado, GitHub Actions + self-hosted runner.

**Decisiones clave:**

- Casos en 5 categorías: camino feliz, ambigüedad, fallas de herramientas (timeouts, errores 500), permisos, adversariales.
- Inyección indirecta como ataque principal: texto malicioso guardado en un reclamo de la base.
- Verificaciones deterministas primero (herramienta y argumentos correctos). “Nunca mutar sin aprobación” es compuerta absoluta, no métrica con umbral.
- Juez LLM de otra familia que el agente, validado contra \~30 casos etiquetados a mano, con el porcentaje de coincidencia reportado.
- En cada PR (runners gratuitos, sin GPU): asserts deterministas con respuestas del LLM grabadas (cassettes).
- Cada noche, en el self-hosted runner: suite completa con LLM real y p95 comparado contra una línea base con tolerancia. El p95 se mide solo ahí porque los runners compartidos meten ruido.

**Mínimo viable:**

- [ ] 100+ casos en las 5 categorías
- [ ] Asserts deterministas de herramientas y de “sin mutación sin aprobación”
- [ ] Faithfulness con juez LLM validado
- [ ] Compuerta en CI por faithfulness y p95
- [ ] Trazas de cada ejecución en Phoenix

**Extras:** dashboard de tendencias por versión, métricas de costo por ejecución.

## Fase 4 — Despliegue híbrido con GitOps y ROI (semanas 10–12)

**Proyecto:** todo el ecosistema en Kubernetes gestionado con Argo CD. Un enrutador detecta y enmascara datos sensibles antes de enviar consultas complejas a un modelo externo. Cierra con ADRs y una calculadora de ROI: costo por transacción vs. ahorro en horas operativas.

**Stack:** Docker, k3s, Argo CD, Ollama (Qwen3 4B en CPU), Presidio (spaCy `es_core_news_md`), LiteLLM.

**Decisiones clave:**

- k3s en un nodo, Argo CD con app-of-apps, secretos con Sealed Secrets o SOPS.
- Ollama corre en el host, fuera del clúster, para no competir por memoria dentro de k3s. Si 16 GB no alcanzan, se usa la VM Always Free de Oracle Cloud.
- PII con Presidio + reconocedores propios para DNI, CUIT y CBU. El modelo local clasifica y enruta; no detecta PII.
- Enmascarado reversible: `<CUIT_1>` hacia el modelo externo, valores restaurados en la respuesta.
- Enrutamiento: primero reglas (PII o área Finanzas → modelo local), después complejidad. Externo = Gemini free tier. Como el router se apoya en LiteLLM (igual que el agente), se intercala sin reescribir servicios.
- ROI paramétrico con insumos medidos: tasa de automatización (evals) y costo por transacción (trazas), más análisis de sensibilidad.

**Mínimo viable:**

- [ ] Todo el sistema en k3s desplegado vía Argo CD desde el repo
- [ ] Enmascarado de PII reversible con reconocedores argentinos
- [ ] Enrutador por reglas local / externo
- [ ] 5–6 ADRs acumulados desde la Fase 1
- [ ] Calculadora de ROI con sensibilidad

**Extras:** enrutamiento por complejidad.

## Estructura del repositorio

Un solo monorepo con un tag de Git al cerrar cada fase (`fase-1`, `fase-2`, …). Las fases comparten código y la Fase 4 despliega todo junto, así que separarlas en repos obligaría a copiar código o publicar paquetes internos. Los tags permiten que cada post de LinkedIn apunte al estado exacto de esa fase.

```
meridiano-ai-ops/
├── README.md            # historia, diagrama actual, links a cada fase
├── AGENTS.md            # instrucciones base para agentes (Claude Code, Cursor)
├── .claude/ .cursor/    # subagentes por herramienta
├── docs/
│   ├── ROADMAP.md       # este archivo: plan, decisiones y alcance
│   ├── linkedin/        # guía de estilo y borradores de posts
│   ├── adr/             # 0001-rls-vs-filtro-en-app.md, ...
│   ├── fases/           # fase-1.md ... fase-4.md: objetivo, resultados, métricas
│   └── DEPLOYMENT_NOTES.md
├── data/synthetic/      # generadores del corpus y de la base transaccional
├── services/
│   ├── search-api/      # Fase 1
│   ├── mcp-orders/      # Fase 2 (lectura)
│   ├── mcp-actions/     # Fase 2 (propuestas → pending_actions)
│   ├── agent/           # Fase 2
│   ├── approval-ui/     # Fase 2 (React)
│   └── router/          # Fase 4 (PII + enrutamiento)
├── evals/               # Fase 1 (fugas, golden set) y Fase 3 (suite completa)
├── deploy/
│   ├── compose/         # desarrollo local, Fases 1–3
│   └── k8s/             # Fase 4: manifiestos + apps de Argo CD
├── roi/                 # Fase 4: calculadora
└── .github/workflows/   # CI: tests, suite de fugas, evals
```

- Un `Makefile` con `make up`, `make seed`, `make eval` para que cualquiera lo levante en un comando.
- El README de la raíz cuenta la historia; cada `docs/fases/fase-N.md` es el detalle que se linkea desde LinkedIn.
- Si más adelante un componente toma vida propia (por ejemplo, el router de PII), se extrae a su propio repo en ese momento.

## Plan de LinkedIn

Serie con nombre fijo, *Bitácora FDE: de cero a IA en producción*, contada a través de Distribuidora Meridiano. Un post por semana con la estructura problema → decisión → evidencia (un número, un GIF o un diagrama).

| Semana | Tema del post | Evidencia |
| --- | --- | --- |
| 1 | Por qué el permiso vive en la base | Diagrama RLS + query desde dos roles |
| 2 | Chunking de tablas: antes y después | Misma pregunta, respuesta mala vs. correcta |
| 3 | Cierre Fase 1 | recall@5 BM25 vs vectorial vs híbrido; 0 fugas |
| 4 | El agente propone, la persona aprueba | GIF del panel de aprobación |
| 5 | Idempotencia: el reembolso que no se duplica | Test de reintento |
| 6 | Cierre Fase 2 | Diagrama de arquitectura actualizado |
| 7 | Inyección indirecta en un reclamo | Caso adversarial bloqueado |
| 8 | ¿Se puede confiar en el juez LLM? | % de coincidencia con etiquetas manuales |
| 9 | Cierre Fase 3 | PR bloqueado por la compuerta de CI |
| 10 | GitOps on-prem con Argo CD | Diagrama de despliegue |
| 11 | PII argentina: DNI, CUIT, CBU | Antes/después del enmascarado |
| 12 | Cierre de la serie | Arquitectura completa + ROI con sensibilidad |

Todo con datos sintéticos; nada del trabajo real.
