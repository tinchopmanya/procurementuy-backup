# Merge notes: product-v2 drill-down stabilization

## Qué se estabilizó

- Se auditó el estado real de los drill-downs integrados desde `product-v2`.
- Se reconciliaron los deep links del bloque `Intelligence overview` con la verdad actual del repo.
- `risk_radar_web_v2` y `competitor_concentration_lab_v1` pasaron a tener `live` mínimo real.

## Clasificación resultante

- `integrated_and_live`
  - `award_price_benchmark_lab_v1`
  - `import_cost_estimator_v1`
  - `pricing_intelligence_lab_v1`
- `integrated_with_live_minimum`
  - `risk_radar_web_v2`
  - `competitor_concentration_lab_v1`
- `integrated_but_demo_shell`
  - ninguno de los drill-downs enlazados desde `product-v2`
- `lab_only`
  - el resto de labs no integrados al flujo principal

## Alcance prudente

- `risk_radar_web_v2` resume señales operativas observables y coverage documental; no implica fraude ni causalidad.
- `competitor_concentration_lab_v1` describe concentración observada de adjudicaciones comparables; no implica colusión o irregularidad.
- Los deep links mantienen el contexto del tender sin introducir un router nuevo ni duplicar pantallas.

## Qué sigue fuera

- no se reabre identidad v3.1
- no se toca `graph-v1`
- no se amplía `apply`
- no se rehace backfill
- no se abre un lab nuevo
