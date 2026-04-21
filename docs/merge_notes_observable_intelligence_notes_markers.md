# Merge Notes: observable_intelligence_notes_markers

## Objetivo

Cerrar la ergonomia residual del nucleo `observable intelligence` consolidando helpers neutrales para notes cortas e insufficiency markers, sin mover lenguaje de dominio que todavia conviene dejar en adapters.

## Que quedo neutralizado

- notes base para:
  - contexto insuficiente
  - contexto parcial
  - falta de contexto observado
  - evidencia visible
  - comparabilidad limitada
  - ausencia de senales observadas
- conteo reusable de markers:
  - booleanos
  - enteros positivos

## Donde vive

- `apps/api/app/services/observable_intelligence_notes.py`

## Donde se usa

- adapter de licitaciones:
  - notes de import proxy insuficiente
  - notes de coverage / comparabilidad del overview
  - fallback neutral para riesgo sin senales
- adapter institucional TCR:
  - coverage notes neutrales
  - conteo de insufficiency markers

## Que sigue adapter-specific

- summaries de negocio de pricing, benchmark, concentracion, import proxy y risk radar
- lenguaje institucional/TCR que menciona resoluciones u organismo
- contratos publicos actuales

## Estado del nucleo

Con esta capa, el core reusable ya cubre:

- lenguaje base
- summary compuesto base
- notes / insufficiency markers base

La semantica residual que queda en adapters ya es principalmente de negocio y no estructural.
