# Merge notes: product-v2 intelligence overview

## Qué quedó integrado

- Nuevo endpoint compuesto: `GET /api/v1/product/intelligence-overview?tender_id=...`
- Integración contextual dentro de `product-v2` con un bloque `Intelligence overview`
- Resumen ejecutivo prudente de:
  - pricing intelligence
  - benchmark histórico
  - risk summary
  - concentración descriptiva
  - import cost proxy
- Deep links desde `product-v2` hacia los slices/labs aislados ya existentes

## Qué reutiliza

- `pricing_intelligence` como señal principal compuesta
- `award_price_benchmark` e `import_cost_estimator` vía servicios directos
- concentración descriptiva derivada de la muestra comparable del benchmark
- coverage documental del tender para resumir riesgo operativo sin abrir un motor nuevo

## Qué queda explícitamente fuera

- target price exacto
- recomendación automática de oferta
- score opaco fuerte
- detección de fraude, corrupción o cartelización
- rediseño amplio de `product-v2`

## Nota de prudencia

La vista compuesta resume señales observables y coverage disponible. Cuando una fuente no alcanza, la integración degrada a `partial` o `insufficient` y empuja el drill-down hacia los slices aislados, en vez de forzar una conclusión fuerte.
