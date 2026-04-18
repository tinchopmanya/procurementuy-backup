# Merge notes · risk_radar_web_v2

## Scope
Se consolida `risk_radar_web_v2` como slice usable, evidence-first y prudente.

Incluye:

- endpoint live de radar operativo por tender
- route aislada propia para el slice
- `live` como default y `demo` como opt-in
- señales explícitas con evidencia trazable cuando existe
- coverage, warnings y disclaimers honestos

No incluye:

- claims de anticorrupción
- score opaco o modelo complejo
- integración dentro de `product-v2`
- cambios en `graph-v1`
- cambios en identidad v3.1

## Files
- `apps/api/app/api/v1/endpoints/product.py`
- `apps/api/app/schemas/product.py`
- `apps/api/app/services/product.py`
- `apps/api/app/main.py`
- `apps/risk_radar_web_v2/index.html`
- `apps/risk_radar_web_v2/mock_data.js`
- `apps/risk_radar_web_v2/data_provider.js`
- `apps/risk_radar_web_v2/adapters.js`

## Live contract
- `GET /api/v1/product/risk-radar`

Query params soportados:

- `tender_id`

## Qué quedó consolidado
- resumen simple de riesgo operativo
- señales detectadas
- evidencia asociada por señal
- coverage documental
- warnings y disclaimers

## Señales V1
- `plazo_corto`
- `garantia`
- `multa_penalidad`
- `criterio_evaluacion`
- `cobertura_documental`

## Route aislada
- `/risk-radar-v2`
- `/risk-radar-v2/`
- `/risk-radar-v2/index.html`

## Qué queda fuera por ahora
- score predictivo
- lectura multillamado agregada
- contexto TCR profundo
- inferencias de fraude o causalidad
- integración con labs no priorizados

## Manual run
Ejemplo live:

- `/risk-radar-v2/?tender_id=arce-current-calls:product-1`

Ejemplo demo:

- `/risk-radar-v2/?mode=demo`
