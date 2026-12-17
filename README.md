# Meridiano AI Ops

**Bitácora FDE: de cero a IA en producción.** Un sistema de IA construido de punta a punta, en 12 semanas, para **Distribuidora Meridiano**: una empresa ficticia de insumos industriales y ferretería mayorista.

> Todo el proyecto usa datos sintéticos. Ni la empresa ni los datos son reales.

## Las 4 fases

| Fase | Semanas | Qué se construye | Estado |
| --- | --- | --- | --- |
| 1. RAG con permisos | 1–3 | Buscador interno con Row-Level Security por área, búsqueda híbrida y citas validadas | En curso |
| 2. Agente con aprobación humana | 4–6 | Agente que diagnostica reclamos vía MCP y propone acciones; una persona aprueba | Pendiente |
| 3. Evals y observabilidad | 7–9 | 100+ casos de regresión, juez LLM validado y compuerta en CI | Pendiente |
| 4. Despliegue y ROI | 10–12 | k3s + Argo CD, enmascarado de PII argentina, enrutador local/externo y calculadora de ROI | Pendiente |

Cada fase usa lo que entregó la anterior, y al cerrarla queda un tag de Git (`fase-1`, `fase-2`, …).

## Restricción: costo cero

Solo software open source y free tiers, en una máquina de 16 GB de RAM sin GPU dedicada.

## Cómo levantarlo

Requiere Docker y [uv](https://docs.astral.sh/uv/).

```bash
make up      # ParadeDB + migraciones (crea .env desde .env.example la primera vez)
make seed    # genera el corpus sintético en PDF y lo carga
make test    # tests, incluido el aislamiento por área con RLS
make help    # el resto de los comandos
```

## Documentación

- [Roadmap](docs/ROADMAP.md): plan completo, decisiones y alcance de cada fase.
- [ADRs](docs/adr/): decisiones de arquitectura.
- [Fase 1](docs/fases/fase-1.md): avance y resultados.
- [Guía de los posts de LinkedIn](docs/linkedin/GUIA.md).
- [AGENTS.md](AGENTS.md): cómo trabajan los agentes de código (Claude Code, Cursor) en este repo.
