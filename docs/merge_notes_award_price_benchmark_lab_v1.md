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
- Uso comercial con score y recomendación.
- Sección de calidad de dato con warnings/disclaimers.

## Data provider contract
- `getAwardPriceBenchmarkData({ mode })`
  - `mode: "demo"` → retorna fixture local.
  - `mode: "live_not_implemented"` → lanza error controlado: `Live award price benchmark endpoint not wired yet`.

## Adapter contract
- `window.AwardPriceBenchmarkV1Adapters.adaptAwardPriceBenchmark(raw)`
  - Normaliza `meta`, `summary`, `series`, `interpretation`, `commercial`, `quality_warnings`, `disclaimers`, `actions`, `flags`.
  - Incluye defensas para faltantes y coerción de tipos (`text`/`number`).

## Manual run
Abrir `apps/award_price_benchmark_lab_v1/index.html` en navegador.

## Pending integration
- Conectar endpoint live de benchmark.
- Evaluar integración con rutas/superficies existentes una vez aprobado el laboratorio.

## Merge-risk
Muy bajo: cambios aditivos en archivos nuevos, sin modificaciones a archivos existentes.
