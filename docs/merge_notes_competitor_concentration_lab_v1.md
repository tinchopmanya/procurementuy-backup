# Merge notes · competitor_concentration_lab_v1

## Scope
Se consolida `competitor_concentration_lab_v1` como slice usable, descriptivo y prudente.

Incluye:

- endpoint live de concentración competitiva observada
- route aislada propia para el slice
- `live` como default y `demo` como opt-in
- top suppliers con shares por cantidad y monto
- coverage, warnings y disclaimers explícitos

No incluye:

- claims de cartelización o colusión
- score opaco
- integración dentro de `product-v2`
- cambios en `graph-v1`
- cambios en identidad v3.1

## Files
- `apps/api/app/api/v1/endpoints/product.py`
- `apps/api/app/schemas/product.py`
- `apps/api/app/services/product.py`
- `apps/api/app/main.py`
- `apps/competitor_concentration_lab_v1/index.html`
- `apps/competitor_concentration_lab_v1/mock_data.js`
- `apps/competitor_concentration_lab_v1/data_provider.js`
- `apps/competitor_concentration_lab_v1/adapters.js`

## Live contract
- `GET /api/v1/product/competitor-concentration`

Query params soportados:

- `tender_id`
- `organization_name`
- `window_months`

## Qué quedó consolidado
- total de adjudicaciones consideradas
- supplier count
- monto total observado cuando existe
- top suppliers con shares
- top 1 / top 3 / top 5 share
- nivel simple de concentración
- coverage y warnings

## Route aislada
- `/competitor-concentration-v1`
- `/competitor-concentration-v1/`
- `/competitor-concentration-v1/index.html`

## Qué queda fuera por ahora
- inferencias de colusión
- lectura multivariable compleja
- segmentación fina por item
- integración con otros labs no priorizados

## Manual run
Ejemplo live:

- `/competitor-concentration-v1/?tender_id=arce-current-calls:product-1`

Ejemplo demo:

- `/competitor-concentration-v1/?mode=demo`
