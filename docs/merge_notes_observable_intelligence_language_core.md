# Merge Notes: observable_intelligence_language_core

## Objetivo

Bajar el acoplamiento semantico residual del nucleo `observable intelligence` extrayendo helpers pequenos, deterministas y neutrales al dominio para copy y clasificacion base.

## Que quedo neutralizado

- normalizacion basica de niveles:
  - `strong`
  - `partial`
  - `insufficient`
- phrasing base de overview:
  - suficiente
  - parcial
  - insuficiente
- nota base de drill-down
- disclaimer base complementario
- disclaimer base read-only
- labels base para acciones:
  - `Abrir detalle de ...`
  - `Abrir contexto de ...`
- warnings base:
  - falta de contexto observado
  - match heuristico
  - detalle parcial
- notas base:
  - cantidad de elementos observados
  - fecha/observacion visible mas reciente

## Donde vive

- `apps/api/app/services/observable_intelligence_language.py`

## Que sigue adapter-specific

- summaries de pricing, benchmark, import proxy, concentracion y risk radar en licitaciones
- lenguaje institucional TCR cuando necesita mencionar resoluciones u organismo
- cualquier copy que dependa de una fuente, proceso o semantica de dominio concreta

## Aprendizaje

El acoplamiento residual mas fuerte no estaba en la estructura del core sino en frases de primer nivel repetidas dentro de los adapters. Al sacar esas frases base a helpers neutrales, el nucleo queda mas limpio sin forzar un refactor grande ni romper contratos.
