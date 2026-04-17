# RFC corto · Backend mínimo para `award_price_benchmark_lab_v1`

Fecha: 2026-04-16

Estado: diseño técnico V1, sin implementación en esta sesión

## 1. Qué debe hacer el backend V1

El backend V1 debe construir una muestra mínima de adjudicaciones históricas comparables y devolver un benchmark observable, trazable y prudente.

Debe servir para responder:

- qué rango histórico de adjudicación podemos observar
- cuánta cobertura real tiene esa muestra
- qué tan comparable es esa muestra

No debe convertirse todavía en motor de pricing.

## 2. Inputs mínimos

Inputs recomendados para una V1 realista:

- `tender_id` o `tender_external_id`
- `organization_name` opcional
- `window_months` opcional
- `supplier_tax_id` opcional
- `comparison_key` opcional solo si ya existe una clave prudente construible desde el tender actual

Lectura práctica de esos inputs:

- `tender_id` es el ancla principal porque el módulo debe abrirse desde tender detail
- `organization_name` sirve para priorizar comparables del mismo comprador cuando exista
- `window_months` permite mantener la muestra reciente sin inventar lógica compleja
- `supplier_tax_id` solo debe usarse para drill-down o filtros secundarios, no como requisito de entrada
- `comparison_key` no debe depender de taxonomía nueva; si no hay una clave confiable, la V1 debe seguir funcionando con reglas más simples

## 3. Fuentes reales reutilizables

Fuentes fuertes ya disponibles:

- `supplier_award_history`
  - adjudicaciones históricas
  - proveedor
  - organismo comprador
  - fecha de adjudicación
  - monto original
  - monto normalizado a `amount_uyu`
  - `source_url`
  - `award_document_url`
- `fx_rates`
  - normalización histórica a UYU
- `SupplierQueryService.list_supplier_awards(...)`
  - patrón ya existente para materializar awards con shape usable
- `GET /api/v1/suppliers/{tax_id}/awards`
  - evidencia de que ya existe una lectura supplier-grade de awards
- `collect_tender_enrichment_map(...)`
  - útil como contexto complementario del tender, no como base principal del benchmark

Cobertura parcial que no debe sobredimensionarse:

- categorías/rubros product-grade
- comparabilidad por especificación técnica
- joins finos entre tender actual y adjudicaciones históricas

## 4. Helper/query mínimo propuesto

Nombre conceptual sugerido:

- `build_award_price_benchmark(...)`

Ubicación conceptual sugerida:

- helper read-only dentro de la capa de consultas de producto
- implementado reutilizando session/query patterns ya usados por `product.py` y `supplier.py`

Inputs sugeridos:

```text
build_award_price_benchmark(
  *,
  tender_id: str | None = None,
  tender_external_id: str | None = None,
  organization_name: str | None = None,
  supplier_tax_id: str | None = None,
  comparison_key: str | None = None,
  window_months: int = 24,
  sample_limit: int = 20,
)
```

Output esperado:

- objeto read-model listo para serializar
- summary estadístico simple
- serie histórica reducida
- cobertura
- comparabilidad
- warnings

Reglas mínimas de muestra comparable:

1. Priorizar adjudicaciones con `amount_uyu` disponible.
2. Filtrar por ventana temporal razonable.
3. Si hay `organization_name`, priorizar o restringir por mismo organismo.
4. Si existe `comparison_key` confiable, usarlo.
5. Si no existe `comparison_key` confiable, degradar a benchmark histórico contextual y marcar comparabilidad parcial.
6. Excluir registros sin monto usable.
7. Cortar la serie a una muestra razonable y reciente.

Clasificación mínima del resultado:

- `strong`
  - al menos 5 comparables con `amount_uyu`
  - ventana temporal razonable
  - mismo organismo o `comparison_key` confiable
- `partial`
  - entre 2 y 4 comparables útiles
  - o muestra más heterogénea
  - o falta de clave fuerte de comparabilidad
- `insufficient`
  - menos de 2 comparables útiles
  - o falta total de montos normalizados usables

## 5. Contrato mínimo futuro

Payload sugerido:

```json
{
  "meta": {
    "generated_at": "2026-04-16T12:00:00Z",
    "currency": "UYU",
    "benchmark_scope": "historical_awards",
    "window_months": 24,
    "context_label": "Benchmark historico de adjudicaciones"
  },
  "benchmark_summary": {
    "sample_size": 5,
    "reference_award_price": 238500,
    "min_price": 192000,
    "median_price": 229000,
    "max_price": 281000,
    "reference_supplier": "Proveedor de referencia",
    "reference_organization": "ASSE"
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
  "coverage": {
    "coverage": "medium",
    "comparability": "partial",
    "sample_size": 5,
    "notes": [
      "Benchmark construido con adjudicaciones historicas observadas."
    ]
  },
  "warnings": [
    "La comparabilidad tecnica no es total."
  ],
  "actions": {
    "product_v2_href": "/product-v2/#/tenders/..."
  }
}
```

Notas:

- `benchmark_summary` debe ser simple y explicable
- `historical_series` debe contener solo comparables mostrables y trazables
- `coverage` y `warnings` deben salir del backend, no inferirse solo en frontend
- `actions` puede ser mínimo o incluso opcional en la primera implementación

## 6. Qué NO debe hacer todavía

- no predecir precio ganador
- no devolver "precio óptimo"
- no producir recomendación comercial fuerte
- no simular comparabilidad perfecta entre procesos distintos
- no mezclar demasiados proxies documentales para completar una muestra débil
- no depender de una taxonomía nueva para existir

## 7. Degradación honesta

Si la cobertura es `partial` o `insufficient`, el helper debe:

- devolver el benchmark igual solo si hay observación útil
- marcar explícitamente `comparability` y `coverage`
- adjuntar warnings concretos
- omitir cualquier lectura que parezca recomendación fuerte

Si no hay base mínima, debe devolver:

- `benchmark_summary` vacío o nulo
- `historical_series` vacía
- `coverage = "low"` o equivalente
- warning explícito de comparables insuficientes

## 8. Criterio de éxito

La V1 backend ya sirve si:

- produce un benchmark reproducible a partir de adjudicaciones históricas reales
- usa `amount_uyu` como base siempre que exista
- devuelve comparables trazables con fuente
- clasifica correctamente entre fuerte, parcial e insuficiente
- permite a frontend degradar sin inventar interpretación

## 9. Recomendación final

La implementación mínima correcta no es un sistema nuevo de pricing. Es un helper read-only pequeño que:

- consulta adjudicaciones históricas fuertes
- arma un resumen simple
- declara su cobertura
- y sabe decir "no alcanza" cuando no hay comparables suficientes
