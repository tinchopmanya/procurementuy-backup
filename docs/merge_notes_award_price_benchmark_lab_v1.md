# Merge notes · award_price_benchmark_lab_v1

## Scope
Se agrega un slice aislado para benchmark histórico de precios adjudicados, sin tocar backend ni navegación global.

## Files
- `apps/award_price_benchmark_lab_v1/index.html`
- `apps/award_price_benchmark_lab_v1/mock_data.js`
- `apps/award_price_benchmark_lab_v1/data_provider.js`
- `apps/award_price_benchmark_lab_v1/adapters.js`

## What is included
- Resumen de benchmark (mín/mediana/referencia/máx + posición en banda).
- Histórico resumido de adjudicaciones comparables.
- Lectura de estabilidad/dispersión/variación reciente con narrativa prudente.
- Cobertura/comparabilidad explícita con estados `strong` / `partial` / `insufficient`.
- Sección de calidad de dato con warnings/disclaimers.
- Modo `live` por defecto conectado a `/api/v1/product/award-price-benchmark`.
- Route aislada propia: `/award-price-benchmark-v1`.

## Data provider contract
- `getAwardPriceBenchmarkData({ mode })`
  - `mode: "live"` → consume `GET /api/v1/product/award-price-benchmark`.
  - `mode: "demo"` → retorna fixture local.
  - Si falta `tender_id` o `tender_external_id` en `live`, lanza error controlado.

## Adapter contract
- `window.AwardPriceBenchmarkV1Adapters.adaptAwardPriceBenchmark(raw)`
  - Normaliza `meta`, `summary`, `series`, `interpretation`, `coverage`, `quality_warnings`, `disclaimers`, `actions`, `flags`.
  - Incluye defensas para faltantes y coerción de tipos (`text`/`number`).

## Manual run
Abrir alguna de estas URLs:

- `/award-price-benchmark-v1/?tender_id=arce-current-calls:product-1`
- `/award-price-benchmark-v1/?tender_id=arce-current-calls:product-1&supplier_tax_id=216684990015`
- `/award-price-benchmark-v1/?tender_id=arce-current-calls:product-2`
- `/award-price-benchmark-v1/?mode=demo`

Query params útiles:

- `tender_id` o `tender_external_id`
- `organization_name`
- `window_months`
- `supplier_tax_id`
- `comparison_key`
- `mode=demo`

## Pending integration
- Evaluar integración con rutas/superficies existentes una vez aprobado el laboratorio.
- Decidir cuándo enlazarlo desde `product-v2`, sin adelantar la integración del flujo principal.

## Merge-risk
Muy bajo: cambios aditivos en archivos nuevos, sin modificaciones a archivos existentes.
