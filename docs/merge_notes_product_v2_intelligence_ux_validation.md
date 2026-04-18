# Merge notes: product-v2 intelligence UX validation

## Que se ajusto

- Se reviso el tender detail de `product-v2` con el bloque `Intelligence overview` ya integrado.
- Se ordeno mejor la lectura rapida del overview sin abrir nuevas capacidades.
- Se hizo el copy mas explicito para distinguir:
  - lectura principal dentro de `product-v2`
  - profundizacion opcional via drill-downs
- Se mantuvieron los drill-downs como soporte contextual, no como navegacion obligatoria.

## Ajustes UX hechos

- `Intelligence overview` pasa a mostrarse como `Resumen de inteligencia observable`.
- Se agrego una linea de uso rapido:
  - leer aca primero
  - abrir drill-down solo si hace falta mas detalle
- Se aclararon labels de chips:
  - `Confianza general`
  - `Cobertura actual`
  - `Fuentes visibles`
- Se ordenaron y renombraron mini-bloques para una lectura mas natural:
  - pricing
  - benchmark historico
  - riesgo operativo
  - importacion / costo proxy
  - concentracion descriptiva
- Se agrego un bloque explicito de `Limites de lectura`.
- Se mejoraron los labels de salida a drill-down:
  - `Abrir detalle de pricing`
  - `Abrir benchmark historico`
  - `Abrir radar de riesgo`
  - `Abrir proxy de importacion`
  - `Abrir concentracion descriptiva`

## Clasificacion final: absorcion vs drill-down

- `pricing_intelligence_lab_v1`
  - `already_well_integrated`
  - ya opera como sintesis principal dentro del overview y seguir absorbiendolo mas no agrega mucho valor inmediato
- `award_price_benchmark_lab_v1`
  - `keep_as_drilldown`
  - el detalle de comparables y muestra historica sigue siendo mejor como profundizacion puntual
- `import_cost_estimator_v1`
  - `keep_as_drilldown`
  - aporta contexto util, pero en exceso dentro de `product-v2` generaria ruido y falsa precision
- `risk_radar_web_v2`
  - `absorb_more_into_product_v2`
  - es el slice con mas valor inmediato para lectura de oportunidad y todavia merece un poco mas de presencia en la experiencia principal
- `competitor_concentration_lab_v1`
  - `keep_as_drilldown`
  - sirve como lectura descriptiva complementaria, pero no debe competir por atencion con pricing y riesgo en la vista principal

## Que queda pendiente, sin bloquear cierre

- validar manualmente con uso real si el orden actual del overview reduce clicks y duplicacion
- decidir si `risk_radar_web_v2` sube un poco mas en prominencia dentro de `product-v2`
- mantener benchmark, import y concentracion como drill-downs estables mientras no aparezca evidencia de uso que justifique mas absorcion
