# merge_notes_import_cost_estimator_v1

## Objetivo
Crear una surface aislada `import_cost_estimator_v1` para estimar costo importado orientativo para Uruguay en contexto procurement, sin tocar archivos existentes del repositorio.

## Archivos nuevos creados
- `apps/import_cost_estimator_v1/index.html`
- `apps/import_cost_estimator_v1/mock_data.js`
- `apps/import_cost_estimator_v1/data_provider.js`
- `apps/import_cost_estimator_v1/adapters.js`
- `docs/merge_notes_import_cost_estimator_v1.md`

## Cómo abrir manualmente la surface
1. Servir el repo como estático (flujo local habitual).
2. Abrir `apps/import_cost_estimator_v1/index.html`.
3. Modos disponibles:
   - `demo`: usa fixtures locales.
   - `live_not_implemented`: valida degradación controlada.

## Qué incluye el prototipo
- Inputs/contexto de producto (NCM, categoría, FOB estimado, país origen, cantidad).
- Breakdown de costo importado estimado (base, aranceles/tributos, logística/seguro, landed).
- Resultado comercial (cost landed unitario, benchmark procurement, score y semáforo).
- Warnings y disclaimers de calidad de dato.
- Mensaje prudente: no representa liquidación aduanera exacta ni cálculo fiscal definitivo.

## Mensajes de producto (prudencia)
La UI separa explícitamente:
- costo base,
- tributos estimados,
- logística estimada,
- costo landed estimado,
- viabilidad/margen aparente estimado,

y evita presentar esto como costo real exacto.

## Provider aislado
API:
- `window.ImportCostEstimatorV1DataProvider.getImportCostEstimatorData({ mode })`

Modos:
- `demo`: devuelve fixture local.
- `live_not_implemented`: `throw new Error("Live import cost estimator endpoint not wired yet")`.

## Adapter / view-model
API:
- `window.ImportCostEstimatorV1Adapters.adaptImportCostEstimator(raw)`

Normaliza:
- contexto del producto,
- supuestos,
- breakdown de costo,
- resultado comercial,
- warnings/disclaimers,
- acciones sugeridas.

## Qué falta para integración real en desktop
1. Definir endpoint live sugerido:
   - `GET /api/v1/product/import-cost-estimator`
2. Definir contrato de payload definitivo (contexto, supuestos, breakdown, score, warnings).
3. Integrar navegación real desde surfaces desktop existentes (fuera de esta sesión).

## Archivos existentes a tocar más adelante (fuera de esta sesión)
- Shell de navegación desktop para exponer el estimador.
- Context links desde `product-v2`/pricing explorer.
- Registro de routing integrado si aplica.

## Confirmación explícita
En esta sesión no se modificó ningún archivo existente del repositorio.
Solo se agregaron archivos nuevos para mantener estrategia additive-only.
