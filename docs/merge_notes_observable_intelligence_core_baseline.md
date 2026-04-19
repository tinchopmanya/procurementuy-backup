# Merge Notes: observable_intelligence_core_baseline

## Objetivo

Congelar y documentar formalmente el nucleo reusable de `observable intelligence` como baseline estable.

## Que queda formalizado

- inventario de contratos comunes
- inventario de builders y helpers neutrales
- frontera final core vs adapter
- invariantes del core
- reglas de cambio:
  - additive
  - breaking
  - vertical-only
- guia corta para crear un adapter nuevo sin contaminar el core

## Decision

- `core_baseline_frozen`

## Alcance del congelamiento

El congelamiento aplica al baseline del nucleo reusable y a su frontera semantica.

No congela:

- adapters verticales
- surfaces publicas
- decisiones de producto visibles
- futuras extensiones additive del core

## Resultado

La etapa de consolidacion estructural del nucleo reusable queda cerrada. Lo siguiente ya no es seguir extrayendo semantica, sino usar este baseline con disciplina en futuras verticales.
