# merge_notes_pricing_intelligence_lab_v1

## Objetivo
Consolidar `pricing_intelligence_lab_v1` como un slice aislado y usable de contexto de pricing, compuesto a partir de señales reales ya disponibles, sin convertirlo en un pricing engine ni en un recomendador agresivo de oferta.

## Qué quedó consolidado

### Backend live
- Endpoint real:
  - `GET /api/v1/product/pricing-intelligence?tender_id=...`
- Contrato prudente:
  - `meta`
  - `pricing_summary`
  - `benchmark_context`
  - `concentration_context`
  - `import_cost_context`
  - `coverage`
  - `warnings`
  - `disclaimers`
  - `actions`

### Route aislada
- `GET /pricing-intelligence-v1`
- `GET /pricing-intelligence-v1/`
- `GET /pricing-intelligence-v1/index.html`

### Surface
- `live` pasa a ser el default
- `demo` queda como opt-in con `?mode=demo`
- la UI deja de hablar de score/viabilidad comercial exacta
- el foco visible pasa a:
  - resumen de pricing
  - benchmark histórico
  - concentración descriptiva
  - import proxy
  - coverage, warnings y disclaimers

## Fuente live real usada
La V1 compone solo capacidades ya reales y consolidadas en este repo:

- `award_price_benchmark`
- concentración descriptiva derivada de la muestra histórica comparable
- `import_cost_estimator`

No agrega datasets nuevos ni joins costosos. La concentración se calcula de forma descriptiva sobre la misma muestra comparable del benchmark, para no reabrir otro carril ni vender una cobertura más fuerte de la disponible.

## Mensaje de producto (prudencia)
Este slice **no** devuelve:

- target price exacto
- recomendación automática de oferta final
- pricing engine comercial duro
- landed cost exacto

El lenguaje expuesto queda limitado a:

- contexto de pricing observado
- benchmark histórico
- concentración descriptiva
- import proxy
- confianza / cobertura / warnings

## Qué queda explícitamente fuera
- recomendación de “ofertar X”
- optimización comercial automática
- scoring opaco de oportunidad de precio
- cálculo exacto de costo importado
- simulador de margen o viabilidad definitivo

## Cómo abrirlo
### Live
- `/pricing-intelligence-v1/?tender_id=<tender_id>`

### Demo
- `/pricing-intelligence-v1/?mode=demo`

### Query params mínimos
- `tender_id`
- opcional: `organization_name`
- opcional: `window_months`
- opcional: `mode=demo`
- opcional: `api_base`

## Señal de cobertura
La V1 clasifica el resultado como:

- `strong`
- `partial`
- `insufficient`

La clasificación depende de:

- calidad del benchmark histórico
- disponibilidad de contexto importador
- tamaño de muestra comparable
- contradicciones o huecos entre fuentes

## Siguiente paso sugerido
No ampliar este slice con pricing automation todavía.

El siguiente paso real del roadmap, fuera de esta sesión, pasa a ser evaluar integración contextual y poco invasiva de los slices ya consolidados dentro de `product-v2`, en vez de abrir otro laboratorio aislado sin antes ordenar el acceso desde producto.
