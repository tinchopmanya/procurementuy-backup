# Merge notes · award_price_benchmark_lab_v1

## Scope
Se consolida `award_price_benchmark_lab_v1` como slice usable y prudente sobre la base actual del producto.

Incluye:

- endpoint live de benchmark histórico de adjudicaciones
- route aislada propia para el lab
- `live` como default y `demo` como opt-in
- coverage, sample-size y warnings explícitos

No incluye:

- pricing engine
- recomendación comercial fuerte
- comparabilidad profunda por item o especificación
- integración dentro de `product-v2`

## Files
- `apps/api/app/api/v1/endpoints/product.py`
- `apps/api/app/schemas/product.py`
- `apps/api/app/services/product.py`
- `apps/api/app/main.py`
- `apps/award_price_benchmark_lab_v1/index.html`
- `apps/award_price_benchmark_lab_v1/mock_data.js`
- `apps/award_price_benchmark_lab_v1/data_provider.js`
- `apps/award_price_benchmark_lab_v1/adapters.js`

## Live contract
- `GET /api/v1/product/award-price-benchmark`

Query params soportados:

- `tender_id`
- `organization_name`
- `supplier_tax_id`
- `window_months`

Regla mínima:

- requiere `tender_id` o `organization_name`
- usa adjudicaciones con `amount_uyu`
- aplica ventana temporal
- degrada honestamente cuando la muestra es pobre

## Route aislada
- `/award-price-benchmark-v1`
- `/award-price-benchmark-v1/`
- `/award-price-benchmark-v1/index.html`

## Qué quedó consolidado
- benchmark histórico observable
- serie de adjudicaciones usadas
- min / mediana / promedio / max
- sample size
- confidence / comparability
- warnings y disclaimers trazables

## Qué queda fuera por ahora
- scoring comercial
- price target recomendado
- inferencia por item catalogado fino
- integración más profunda con otros labs

## Manual run
Ejemplo live:

- `/award-price-benchmark-v1/?tender_id=arce-current-calls:product-1`

Ejemplo demo:

- `/award-price-benchmark-v1/?mode=demo`
