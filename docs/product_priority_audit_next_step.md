# Auditoría de prioridad de producto · siguiente paso funcional en ProcurementUY

Fecha: 2026-04-16

## Objetivo

Ordenar el estado real de las surfaces vivas y los labs aislados para decidir cuál es el siguiente paso funcional con más valor para ProcurementUY, sin tocar producto ni backend en esta sesión.

## Método de auditoría

Base usada en esta auditoría:

- inspección directa del repo en este worktree
- lectura de `apps/*` relevantes
- lectura de merge notes y RFC existentes
- lectura de los audits ya creados:
  - [audit_procurementuy_core.md](/C:/Users/Asus/.codex/worktrees/0c8d/procurementuy/docs/audit_procurementuy_core.md)
  - [audit_procurementuy_licitaciones.md](/C:/Users/Asus/.codex/worktrees/0c8d/procurementuy/docs/audit_procurementuy_licitaciones.md)
- verificación de montaje de surfaces en [apps/api/app/main.py](/C:/Users/Asus/.codex/worktrees/0c8d/procurementuy/apps/api/app/main.py)
- validación de tests relevantes:
  - `pytest tests/test_graph_api.py tests/test_product_api.py tests/test_v2_shell_static_contracts.py tests/test_product_web_ui.py tests/test_web_ui.py -q`
  - resultado en esta sesión: `49 passed`

Convenciones usadas:

- `Integrada y viva`: surface montada, con contratos reales y evidencia de test
- `Parcial`: surface viva, pero con cobertura funcional o de datos todavía desigual
- `Lab aislado`: slice standalone con `demo` o `live_not_implemented`

## Veredicto ejecutivo

La decisión más sensata no es abrir varios labs a la vez. El núcleo funcional con más valor hoy ya está en `product-v2`, `supplier-v2` y `graph-v1`. El mejor siguiente paso de producto es:

1. mantener ese trío como core vivo del MVP
2. elegir un solo slice nuevo de bajo riesgo para integrar
3. que ese primer slice sea `award_price_benchmark_lab_v1`

No recomiendo que el siguiente paso sea `pricing_intelligence_lab_v1` ni `bid_viability_simulator_v1`, porque son más vistosos pero mucho más compuestos, más dependientes de backend nuevo y con mayor riesgo de sobrepromesa.

## Resumen rápido por pieza

| Pieza | Estado | Madurez | Valor visible | Riesgo de integración | Recomendación |
|---|---|---:|---:|---:|---|
| `product-v2` | Integrada y viva | Alta | Muy alto | Medio-bajo | Consolidar ahora |
| `supplier-v2` | Integrada y viva | Alta | Muy alto | Bajo-medio | Consolidar ahora |
| `graph-v1` | Integrada y viva | Media-alta | Alto | Medio | Consolidar ahora |
| `app-v2` | Integrada y viva | Alta | Medio | Bajo | Mantener como shell operativo |
| `award_price_benchmark_lab_v1` | Lab aislado | Media-alta | Alto | Bajo-medio | Integrar pronto |
| `risk_radar_web_v2` | Lab aislado | Media | Alto | Medio | Integrar segundo |
| `competitor_concentration_lab_v1` | Lab aislado | Media | Medio | Medio | Mantener como lab por ahora |
| `pricing_intelligence_lab_v1` | Lab aislado | Media | Alto | Medio-alto | Mantener como lab por ahora |
| `import_cost_estimator_v1` | Lab aislado | Media | Medio | Medio-alto | Mantener como lab por ahora |
| `bid_viability_simulator_v1` | Lab aislado | Media | Alto | Alto | Postergar |
| `marketing_landing_v1` | Lab aislado | Baja como producto funcional | Bajo para MVP | Medio | Postergar |

## Evaluación por surface o slice

## 1. `product-v2`

### Madurez actual

- Usa contratos reales `/api/v1/product/*`
- Tiene demo opt-in, pero fetch real por defecto
- Tiene cobertura de tests de API, UI y shell
- Ya resuelve tender list, tender detail, summary/ask documental, taxonomías, alerts, watches y supplier route dentro del flujo

### Valor de producto

- Es la surface con más valor inmediato porque concentra el flujo principal del MVP
- Sirve directo para discovery, priorización y lectura de oportunidad
- Es la mejor base para una demo seria a cliente

### Riesgo de integración

- No es “la próxima integración”; ya está integrada
- El riesgo real está en abrir demasiadas cosas encima sin consolidar joins y cobertura

### Prioridad

- `Consolidar ahora`

### Lectura práctica

`product-v2` no necesita otro rediseño; necesita seguir siendo el eje donde entren, con criterio, los módulos nuevos.

## 2. `supplier-v2`

### Madurez actual

- Está montada como ruta real `/supplier-v2`
- Consume contrato live real: `/api/v1/product/suppliers/{rut}/profile`
- Tiene degradación honesta explícita
- El RFC y merge notes están alineados con una V1 prudente

### Valor de producto

- Muy alto: responde una necesidad comercial directa y fácil de entender
- Es una de las surfaces más logradas hoy
- Funciona muy bien en demo porque combina identidad, actividad, awards y organismos frecuentes

### Riesgo de integración

- Bajo-medio
- El principal riesgo ya no es técnico, sino de duplicación con la experiencia supplier que vive dentro de `product-v2`
- No conviene abrir otra línea paralela de trabajo supplier; conviene decidir cuál será la experiencia canónica

### Prioridad

- `Consolidar ahora`

### Lectura práctica

No la pondría como “siguiente slice nuevo”, porque ya es una de las mejores piezas vivas del producto.

## 3. `graph-v1`

### Madurez actual

- Está montada como route real y usa endpoint live real
- Tiene tests de shell y tests de servicio
- La surface está visualmente muy lograda

### Valor de producto

- Alto en demo y alto como diferenciador
- Ayuda a explicar relaciones entre organismo, tender, proveedor, documentos y awards

### Riesgo de integración

- Medio
- El riesgo está en la cobertura de joins, no en la UI
- El audit previo ya marcó que el filtro por `supplier_rut` fue parcial en datos reales

### Prioridad

- `Consolidar ahora`

### Lectura práctica

`graph-v1` ya es valiosa, pero antes de sumarle más complejidad conviene mejorar confiabilidad del subgrafo supplier-grade.

## 4. `app-v2`

### Madurez actual

- Está viva y con fetch real por defecto
- Tiene harness demo y soporte de tests
- Cubre inbox, alerts, tasks, discovery y ops

### Valor de producto

- Medio para cliente final
- Alto para operación interna y narrativa de plataforma

### Riesgo de integración

- Bajo, porque ya está integrada
- Pero no es el mejor siguiente paso funcional de cara al MVP comercial de licitaciones

### Prioridad

- `Mantener como shell operativo`

### Lectura práctica

No la usaría como próximo foco funcional comercial. Ya cumple su rol.

## 5. `award_price_benchmark_lab_v1`

### Madurez actual

- Slice limpio, standalone y acotado
- Provider solo `demo` / `live_not_implemented`
- Mensaje prudente y alcance claro

### Valor de producto

- Alto
- Resuelve una pregunta comercial muy fácil de vender: “cómo se posiciona mi precio contra adjudicaciones comparables”
- Muy útil para demo y muy alineado al MVP de licitaciones

### Riesgo de integración

- Bajo-medio
- Necesita endpoint nuevo, pero el alcance es mucho más acotado que pricing intelligence o bid viability
- Tiene menor riesgo de sobrepromesa porque el propio slice habla de benchmark histórico, no de predicción compleja

### Prioridad

- `Integrar pronto`

### Lectura práctica

Es el mejor candidato a primer slice nuevo de producto.

## 6. `risk_radar_web_v2`

### Madurez actual

- Slice standalone razonablemente maduro
- Tiene filtros, score, severidad, cobertura y trazabilidad
- Sigue en `demo` / `live_not_implemented`

### Valor de producto

- Alto
- Muy visible en demo
- Cercano a una necesidad real: priorizar riesgos documentales y comerciales

### Riesgo de integración

- Medio
- Requiere contrato de backend más específico que benchmark
- Riesgo de sobrepromesa si el score de riesgo no queda claramente respaldado por evidencia y cobertura

### Prioridad

- `Integrar segundo`

### Lectura práctica

Es muy atractivo, pero no debería ganarle a benchmark como primer slice nuevo porque pide más wiring y más definición de score.

## 7. `competitor_concentration_lab_v1`

### Madurez actual

- Slice bien armado como insight
- Sigue en `demo` / `live_not_implemented`
- Tiene prudencia discursiva correcta

### Valor de producto

- Medio
- Útil como capa de contexto comercial
- Menos esencial que benchmark o supplier para cerrar el MVP

### Riesgo de integración

- Medio
- Riesgo de mala interpretación si se presenta como señal demasiado fuerte
- Depende de buena cobertura histórica y joins consistentes

### Prioridad

- `Mantener como lab por ahora`

### Lectura práctica

Interesante como enriquecimiento posterior, no como próximo paso funcional central.

## 8. `pricing_intelligence_lab_v1`

### Madurez actual

- Buen slice de laboratorio
- Bien presentado y con narrativa prudente
- Pero combina benchmark, competencia, viabilidad y proxy de importación en una sola vista

### Valor de producto

- Alto en promesa comercial
- Alto potencial para demo

### Riesgo de integración

- Medio-alto
- Es demasiado compuesto para ser el primer slice nuevo
- Si uno de sus componentes falla, la confianza de toda la vista cae

### Prioridad

- `Mantener como lab por ahora`

### Lectura práctica

Tiene mucho valor potencial, pero hoy conviene desarmarlo conceptualmente y llegar a él después de integrar piezas más simples.

## 9. `import_cost_estimator_v1`

### Madurez actual

- Slice standalone claro y prudente
- Solo `demo` / `live_not_implemented`

### Valor de producto

- Medio
- Útil para ciertos rubros importados
- Menos universal para el MVP generalista

### Riesgo de integración

- Medio-alto
- Riesgo de sobrepromesa fuerte: costos importados, tributos y logística son sensibles
- Si no hay backend muy bueno detrás, puede parecer más exacto de lo que es

### Prioridad

- `Mantener como lab por ahora`

### Lectura práctica

Lo dejaría para una etapa donde el producto ya tenga una tesis comercial más enfocada en importadores o pricing.

## 10. `bid_viability_simulator_v1`

### Madurez actual

- El laboratorio está bien hecho
- Pero depende de varias entradas simultáneas: benchmark, costo estimado, concentración, muestra y escenarios

### Valor de producto

- Alto en atractivo comercial
- Alto en demo si se mira superficialmente

### Riesgo de integración

- Alto
- Es el slice con mayor riesgo de falsa precisión
- Mezcla dato fuerte, proxy y supuesto en una decisión tipo semáforo

### Prioridad

- `Postergar`

### Lectura práctica

No lo integraría pronto. Primero hay que consolidar benchmark, supplier y quizás risk radar.

## 11. `marketing_landing_v1`

### Madurez actual

- Es una landing aislada
- No es una capability funcional del producto
- No tiene wiring real de CTAs

### Valor de producto

- Bajo para el objetivo actual de cerrar el MVP funcional
- Puede ayudar comercialmente después, pero no destraba el producto

### Riesgo de integración

- Medio
- No por backend, sino por dispersar foco hacia marketing en vez de producto real

### Prioridad

- `Postergar`

### Lectura práctica

No debería competir con ninguna iniciativa funcional en esta etapa.

## Ranking final recomendado

## 1. Consolidar el core vivo `product-v2 + supplier-v2 + graph-v1`

Por qué:

- ya existe
- ya tiene contratos reales
- ya tiene soporte de tests
- es el camino más directo para cerrar un MVP defendible

Esto no implica una nueva integración grande, sino reconocer que ese es el core funcional actual.

## 2. Integrar `award_price_benchmark_lab_v1` como primer slice nuevo

Por qué:

- tiene caso de uso clarísimo
- valor comercial visible
- menor dependencia de backend nuevo que otros labs
- menor riesgo de sobrepromesa que pricing intelligence o bid viability

## 3. Integrar `risk_radar_web_v2` como segundo slice nuevo

Por qué:

- aporta mucho valor visible
- es muy demostrable
- pero necesita más trabajo de contrato y score que benchmark

## 4. Mantener como labs por ahora

- `competitor_concentration_lab_v1`
- `pricing_intelligence_lab_v1`
- `import_cost_estimator_v1`

Por qué:

- son útiles
- pero todavía son mejores como exploración controlada que como feature productizada inmediata

## 5. Postergar

- `bid_viability_simulator_v1`
- `marketing_landing_v1`

Por qué:

- el primero es demasiado compuesto y arriesga falsa precisión
- el segundo no mueve el MVP funcional

## Recomendación ejecutable

El siguiente paso de producto más sensato es este:

1. tomar `product-v2`, `supplier-v2` y `graph-v1` como core funcional vigente
2. no abrir varios labs a la vez
3. elegir `award_price_benchmark_lab_v1` como primer slice nuevo a llevar a producto

Eso da el mejor balance entre:

- valor visible
- madurez del concepto
- alcance controlable
- riesgo moderado
- utilidad real para cerrar el MVP de licitaciones

## Qué no tocaría todavía

- no integraría `pricing_intelligence_lab_v1` todavía
- no integraría `bid_viability_simulator_v1`
- no desviaría foco hacia `marketing_landing_v1`
- no abriría dos o tres módulos analíticos juntos

La prioridad correcta hoy es secuencial, no expansiva.
