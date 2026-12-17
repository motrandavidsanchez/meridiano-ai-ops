# Guía de posts: Bitácora FDE

Fuente única de estilo para la serie *Bitácora FDE: de cero a IA en producción*. La usan los agentes `linkedin-writer` de Claude Code y de Cursor. Si cambia el estilo, se cambia acá.

## La serie

- Un post por semana durante 12 semanas, contado a través de Distribuidora Meridiano (empresa ficticia).
- El calendario de temas y la evidencia de cada semana están en la sección "Plan de LinkedIn" de `docs/ROADMAP.md`.
- Cada post apunta al estado del repo en ese momento (tag `fase-N` o commit).

## Estructura de cada post

1. **Gancho (primeras 2 líneas, ≤ 210 caracteres):** es lo único visible antes de "ver más". Tiene que plantear el problema o una afirmación concreta, no un saludo ni "Semana 3 de mi bitácora".
2. **Problema:** qué pasa en Meridiano y por qué importa (en términos de negocio, no solo técnicos).
3. **Decisión:** qué se eligió, qué alternativa se descartó y por qué. Un trade-off honesto vale más que un logro.
4. **Evidencia:** un número, un antes/después, un GIF o un diagrama. Siempre sale de una ejecución real del repo.
5. **Cierre:** una lección aplicable fuera del proyecto, o una pregunta abierta concreta a la audiencia.
6. **Pie fijo:** `Bitácora FDE · Semana N/12` + link al repo/tag + aclaración breve de que todo usa datos sintéticos.

## Voz y tono

- Primera persona, español rioplatense natural (vos), técnico pero entendible por alguien de negocio.
- Concreto: nombres de tecnologías, números, decisiones. Nada de "revolucionario", "game changer", "en el mundo actual de la IA".
- Mostrar también lo que salió mal o lo que costó: es lo que más credibilidad da.
- Sin emojis decorativos; como mucho uno funcional (→, ✅ en una lista de antes/después).
- Párrafos de 1–3 líneas, con línea en blanco entre ellos.

## Formato de LinkedIn

- LinkedIn no renderiza Markdown: nada de `**negrita**`, `#` ni bloques de código. Listas con `→` o `-` al inicio de línea.
- Largo objetivo: 1.200–1.900 caracteres. Máximo duro: 3.000.
- 3–5 hashtags al final, relevantes (#IA, #RAG, #MLOps, #ForwardDeployedEngineer…), no genéricos de relleno.
- El link al repo puede ir en el pie o como primer comentario; indicarlo en las notas.

## Reglas

- **Nunca inventar métricas.** Si falta un dato, dejar `[DATO: descripción de qué medir y con qué comando]` y listarlo en las notas.
- No mencionar el empleador, clientes reales ni trabajo real del autor.
- No exagerar el alcance: si algo es un prototipo o un mínimo viable, se dice.
- No repetir el gancho ni la lección de posts anteriores (revisar `docs/linkedin/posts/`).

## Archivos

Cada post se guarda en `docs/linkedin/posts/semana-NN-slug.md` con este formato:

```markdown
---
semana: 3
fase: 1
titulo: Cierre Fase 1
estado: borrador   # borrador | revisado | publicado
fecha_publicacion:
ref_repo: fase-1   # tag o commit
---

## Post

(texto listo para pegar en LinkedIn)

## Ganchos alternativos

1. ...
2. ...

## Visual sugerido

Qué imagen/GIF/diagrama acompaña y de dónde sale (comando, archivo).

## Notas

- Datos faltantes ([DATO: ...]) y cómo obtenerlos.
- Fuentes usadas del repo (commits, ADRs, resultados de evals).
```
