# RFC corto · Integración V1 de `award_price_benchmark_lab_v1`

Fecha: 2026-04-16

Estado: propuesta para integración V1, sin implementación en esta sesión

## 1. Objetivo de producto

`award_price_benchmark_v1` debe resolver una pregunta simple y valiosa dentro del flujo de licitaciones: "¿cómo se compara mi precio objetivo contra adjudicaciones históricas que sí podemos evidenciar?".

No debe venderse como pricing engine ni como predicción exacta de precio ganador. Su valor inmediato es darle al usuario comercial o analista de licitaciones un ancla histórica trazable para decidir si está cerca, arriba o abajo de un rango observado.

Usuario principal V1:

- analista comercial
- owner de oportunidad
- responsable de oferta que ya está mirando un tender concreto

## 2. Qué propone hoy el lab

Inspección realizada sobre:

- `apps/award_price_benchmark_lab_v1/index.html`
- `apps/award_price_benchmark_lab_v1/adapters.js`
- `apps/award_price_benchmark_lab_v1/data_provider.js`
- `apps/award_price_benchmark_lab_v1/mock_data.js`
- `docs/merge_notes_award_price_benchmark_lab_v1.md`

El lab hoy muestra:

- resumen de benchmark con mínimo, mediana, referencia y máximo
- banda visual de posición del precio de referencia
- lista de adjudicaciones comparables
- lectura prudente de estabilidad, dispersión y variación reciente
- bloque de uso comercial con target price, benchmark price, status, score y recomendación
- warnings y disclaimers

Estado actual:

- `prototipo aislado`
- provider real: `no implementado`
- data source actual: `mock`

Lectura de madurez:

- lo más maduro del lab es el benchmark summary, la lista de comparables y la capa de warnings/disclaimers
- lo más débil para una V1 real es el bloque `commercial_use`, porque hoy sugiere una lectura de pricing más fuerte que la cobertura backend realmente disponible

## 3. Backend y datos reutilizables hoy

Inspección realizada sobre:

- `apps/api/app/services/product.py`
- `apps/api/app/services/supplier.py`
- `apps/api/app/services/enrichment_sync.py`
- `apps/api/app/api/v1/endpoints/product.py`
- `apps/api/app/api/v1/endpoints/suppliers.py`
- `apps/api/app/schemas/product.py`
- `apps/api/app/schemas/supplier.py`
- `libs/db/src/procurement_db/models/enrichment.py`

Reutilización fuerte ya disponible:

- `supplier_award_history` `integrado`
  - guarda `supplier_tax_id`, `supplier_name`, `buyer_name`, `ocid`, `award_id`, `award_title`, `award_date`, `amount`, `amount_currency`, `amount_uyu`, `amount_uyu_rate_date`, `source_url`, `award_document_url`
- `fx_rates` `integrado`
  - permite normalizar montos históricos a UYU cuando hay tipo de cambio usable
- `GET /api/v1/suppliers/{tax_id}/awards` `integrado`
  - ya expone adjudicaciones históricas y también awards inferidos desde facts
- `GET /api/v1/product/suppliers/{rut}/profile` `integrado`
  - ya usa awards, top organismos, monto histórico y recencia
- `SupplierQueryService.list_supplier_awards(...)` `integrado`
  - ya resuelve una lista utilizable de awards con montos y fuentes

Cobertura útil pero parcial:

- joins por organismo comprador `parcial`
- joins por tender actual `parcial`
- joins por categoría/rubro/spec `parcial`
- señales de comparabilidad fina por especificación técnica `no implementado`

Conclusión técnica:

La base para un benchmark histórico existe, pero hoy es más confiable como benchmark de adjudicaciones observadas que como benchmark semántico profundo por ítem o especificación.

## 4. Alcance V1 recomendado

### Sí entra

- benchmark summary:
  - `min_price`
  - `median_price`
  - `reference_award_price`
  - `max_price`
- rango histórico observable de adjudicaciones comparables
- lista de adjudicaciones comparables con:
  - fecha
  - organismo
  - proveedor
  - monto adjudicado
  - referencia trazable cuando exista
- interpretación prudente:
  - estabilidad
  - dispersión
  - variación reciente
- cobertura y comparabilidad:
  - sample size
  - coverage
  - comparability
  - warnings
  - disclaimers

### No entra todavía

- predicción de precio ganador
- score comercial fuerte tipo "go/no-go"
- recomendación optimizada de margen
- comparación por rubro/categoría si no hay comparable key confiable
- claims de inteligencia de pricing más allá de adjudicación histórica observable

### Degradación honesta requerida

Si la muestra es baja, la comparabilidad es parcial o el monto histórico no es directamente comparable, la UI debe:

- mostrar benchmark como referencia orientativa y no como recomendación fuerte
- bajar el tono de interpretación
- ocultar cualquier score o recomendación comercial fuerte
- explicar por qué la cobertura es baja o parcial
- preferir "Sin comparables suficientes" antes que completar con inferencias débiles

## 5. Entrada al flujo

Entrada principal recomendada V1:

- `product-v2`, desde tender detail

Justificación:

- el benchmark responde una necesidad del flujo de decisión sobre una oportunidad concreta
- evita abrir una experiencia paralela sin contexto
- permite degradar mejor usando el tender actual como ancla del benchmark

Entrada secundaria futura:

- `supplier-v2`, solo como drill-down contextual, no como acceso principal V1

Contexto mínimo recomendado:

- `tender_id` o `tender_external_id`
- `organization_name` cuando exista
- una clave de comparabilidad prudente

La clave de comparabilidad V1 no debería depender de taxonomía profunda inexistente. Debe empezar por el criterio más fuerte que ya pueda obtenerse del tender actual sin inventar semántica nueva.

## 6. Contrato live mínimo propuesto

Shape sugerido para una primera versión prudente:

```json
{
  "meta": {
    "generated_at": "2026-04-16T12:00:00Z",
    "currency": "UYU",
    "period": "2024-01 a 2026-03",
    "context_label": "Benchmark historico de adjudicaciones",
    "benchmark_scope": "historical_awards"
  },
  "benchmark_summary": {
    "reference_award_price": 238500,
    "min_price": 192000,
    "median_price": 229000,
    "max_price": 281000,
    "reference_supplier": "Proveedor de referencia",
    "reference_organization": "ASSE",
    "sample_size": 5,
    "data_quality": "fuerte",
    "comparability": "parcial"
  },
  "historical_series": [
    {
      "date": "2026-03-10",
      "award_price": 238500,
      "supplier": "Proveedor de referencia",
      "organization": "ASSE",
      "ocid": "ocds-...",
      "source_url": "https://..."
    }
  ],
  "interpretation": {
    "stability_signal": "estable",
    "spread_pct": 0.21,
    "variation_recent_pct": 0.055,
    "narrative": "Rango historico util como referencia, con comparabilidad parcial."
  },
  "coverage": {
    "coverage": "medium",
    "sample_size": 5,
    "comparability": "partial",
    "notes": [
      "Comparables historicos armados con evidencia disponible."
    ],
    "warnings": [
      "La comparabilidad tecnica no es total."
    ]
  },
  "actions": {
    "product_v2_href": "/product-v2/#/tenders/...",
    "supplier_v2_href": null
  }
}
```

Notas sobre el contrato:

- `commercial_use` no debería entrar en el contrato mínimo V1
- si luego existe, debe ser opt-in y mucho más prudente que en el lab actual
- `coverage` debe ser parte explícita del payload, no una deducción implícita del frontend

## 7. Reutilización recomendada

Reutilizar sin abrir arquitectura nueva:

- `supplier_award_history` como fuente principal de adjudicaciones históricas
- `fx_rates` para trabajar en UYU cuando sea posible
- patrones de consulta ya existentes en `SupplierQueryService.list_supplier_awards(...)`
- shape de evidencia prudente ya usado por `product` y `supplier-v2`

Helper mínimo razonable si hiciera falta:

- un query/helper read-only para construir la muestra comparable y el summary del benchmark

Endpoint mínimo razonable si finalmente hace falta uno nuevo:

- `GET /api/v1/product/award-price-benchmark`

Parámetros sugeridos, solo a nivel RFC:

- `tender_id`
- `org_name` opcional
- `comparison_key` o equivalente si existe una clave prudente de comparabilidad

No se recomienda para V1:

- abrir un servicio de pricing separado
- crear taxonomía avanzada solo para este módulo
- depender de graph como pieza obligatoria del benchmark

## 8. Riesgos

Dato fuerte:

- adjudicaciones históricas persistidas en `supplier_award_history`
- montos históricos en `amount_uyu`
- fechas, organismos y fuentes de adjudicación cuando vienen en la carga histórica

Dato parcial:

- comparabilidad real entre adjudicaciones
- mapeo por rubro/categoría
- equivalencia técnica entre especificaciones de distintos procesos
- lectura "comercial" derivada de una muestra limitada

Riesgo de sobrepromesa:

- mostrar benchmark como si fuera precio correcto o recomendado
- comparar eventos poco comparables como si fueran equivalentes
- convertir un histórico acotado en score determinista de competitividad

Qué no conviene mostrar todavía:

- "precio óptimo"
- "probabilidad de ganar por precio"
- score comercial fuerte cuando la muestra o la comparabilidad sean débiles

## 9. Criterio de éxito

La V1 aporta valor real si:

- puede abrirse desde `product-v2` sobre un tender concreto
- devuelve un benchmark histórico entendible en menos de 10 segundos
- muestra comparables trazables y montos normalizados cuando existen
- degrada honestamente cuando no hay muestra suficiente o comparabilidad fuerte
- ayuda a una conversación comercial real sin presentarse como pricing engine

## 10. Recomendación final

Integrar `award_price_benchmark_v1` como módulo corto y prudente dentro del flujo de tender evaluation es razonable y de bajo riesgo relativo.

La clave para que funcione bien no es hacerlo más ambicioso, sino hacerlo más estrecho:

- histórico observable
- comparables trazables
- warnings visibles
- nada de falsa precisión
