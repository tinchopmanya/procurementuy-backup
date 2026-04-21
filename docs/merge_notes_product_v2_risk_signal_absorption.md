# Merge notes: product-v2 compact risk signal absorption

## Que se ajusto

- Se absorbieron en el detail principal de `product-v2` las dos señales de riesgo que mostraron valor consistente en la revision manual:
  - `plazo_corto`
  - `cobertura documental incompleta` / `sin cobertura documental`
- El cambio se hizo dentro de `Resumen de inteligencia observable`, sin agrandar el bloque ni duplicar la UI completa de `risk_radar_web_v2`.

## Alcance

- arriba:
  - señal compacta
  - lenguaje prudente
  - sin snippets ni trazabilidad extensa
- abajo:
  - `risk_radar_web_v2` sigue como drill-down para trazabilidad, warnings y lectura mas detallada

## Decision de producto que queda fijada

- `risk_radar_web_v2` queda como `drill-down estable`
- `product-v2` ya incorpora las señales compactas que evitan clicks innecesarios en los casos mas comunes

## Que no cambia

- no se reabre identidad v3.1
- no se toca `graph-v1`
- no se amplian backfill/apply
- no se abre una capacidad nueva
