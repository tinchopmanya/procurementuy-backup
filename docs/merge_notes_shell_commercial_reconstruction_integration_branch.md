# Merge note: shell comercial reconstruido en integration/codex-0c8d-merge

## Contexto

La branch `integration/codex-0c8d-merge` ya traia integrados `product-v2`, `supplier-v2`, slices principales e inteligencia observable, pero no tenia realmente montada la capa de shell comercial esperada en runtime.

Antes de este ajuste:

- `/` devolvia `404`
- `/access` devolvia `404`
- `/account` devolvia `404`
- `/pricing` devolvia `404`
- `/help` devolvia `404`

## Que se reconstruyo

- archivos de shell comercial en `apps/marketing_landing_v1/`
  - `index.html`
  - `access.html`
  - `account.html`
  - `pricing.html`
  - `help.html`
  - `site.css`
  - `session.js`
  - `favicon.svg`
- mounts y aliases visibles en `apps/api/app/main.py`
- continuidad visible shell -> `product-v2` -> `supplier-v2`
- branding visible a `PliegoClaro` / `PliegoClaro Licitaciones`

## Que queda explicitamente fuera

- auth externa real
- billing real
- nuevas features analiticas
- cambios de arquitectura sobre el core reusable

## Estado despues de la reconstruccion

Rutas verificadas en runtime real sobre esta branch:

- `/`
- `/access`
- `/account`
- `/pricing`
- `/help`
- `/product-v2/`
- `/supplier-v2/`
- `/favicon.ico`

Todas respondieron `200`.
