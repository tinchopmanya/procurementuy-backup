# Merge Notes: observable_intelligence_summary_builder

## Objetivo

Extraer un builder pequeno, deterministico y neutral al dominio para summaries compuestos de primer nivel, de modo que el core `observable intelligence` no dependa del lenguaje de licitaciones incluso en el overview principal.

## Que quedo neutralizado

- resolucion base del nivel compuesto a partir de:
  - `coverage_level`
  - `confidence_level`
- phrasing compuesto de overview segun:
  - coverage insuficiente
  - contexto parcial
  - contexto fuerte
- sufijos genericos y neutrales para:
  - evidencia visible
  - coverage incompleta
  - cautela por warnings
  - insuficiencia persistente

## Donde vive

- `apps/api/app/services/observable_intelligence_summary.py`

## Donde se usa

- adapter de licitaciones en `apps/api/app/services/product.py`
- adapter institucional/TCR en `apps/api/app/services/observable_intelligence_institutional.py`

## Que sigue adapter-specific

- summaries de negocio para pricing, benchmark, concentracion, import proxy y risk radar
- framing institucional/TCR especifico
- contratos publicos actuales de `api/v1/product/*`

## Aprendizaje

El acoplamiento semantico residual ya no estaba en coverage, warnings o labels base, sino en la frase compuesta que abre cada overview. Al sacar esa pieza a un builder neutral y dejar solo los subjects especificos en los adapters, el core queda mas reusable sin forzar una reescritura grande.
