# Merge notes · bid_viability_simulator_v1

## Objetivo de este slice aislado
Crear un prototipo standalone de simulador de viabilidad de oferta sin tocar backend, rutas ni surfaces existentes.

## Archivos nuevos creados
- `apps/bid_viability_simulator_v1/index.html`
- `apps/bid_viability_simulator_v1/mock_data.js`
- `apps/bid_viability_simulator_v1/data_provider.js`
- `apps/bid_viability_simulator_v1/adapters.js`

## Cómo abrir manualmente la surface
1. Abrir `apps/bid_viability_simulator_v1/index.html` en navegador.
2. Usar selector de modo:
   - `demo` para fixture local.
   - `live_not_implemented` para verificar degradación controlada.

## Qué cubre el prototipo
- Inputs/contexto del caso (precio objetivo, benchmark, costo estimado, competencia, concentración, muestra).
- Resultado de viabilidad (banda sugerida, score/semáforo, diferencias vs benchmark y costo, margen aparente).
- Explicación prudente de decisión con señales clave.
- Comparación de escenarios (conservador, base, agresivo) y escenario defendible orientativo.
- Calidad/limitaciones con distinción explícita de dato fuerte/proxy/supuesto/muestra insuficiente y disclaimers.

## Contrato provider
- `window.BidViabilitySimulatorV1DataProvider.getBidViabilitySimulatorData({ mode })`
  - `mode: "demo"`: retorna fixture local.
  - `mode: "live_not_implemented"`: error controlado `Live bid viability simulator endpoint not wired yet`.

## Contrato adapter
- `window.BidViabilitySimulatorV1Adapters.adaptBidViabilitySimulator(raw)`
  - Normaliza contexto, viabilidad, señales, escenarios, warnings/disclaimers y acciones conceptuales.
  - Agrega flags (`low_sample`, `high_concentration`) para lectura visual.

## Qué falta para integrarlo de verdad
- Definir endpoint live dedicado (ejemplo): `GET /api/v1/product/bid-viability-simulator`.
- Acordar contrato final de payload (contexto, benchmark, costo, escenarios, señales, quality/disclaimers).
- Definir estrategia de autenticación, validación de filtros y observabilidad de errores.

## Archivos existentes que se tocarían luego (fuera de esta sesión)
- `apps/product_web_v2/index.html` para entrada/navegación a la nueva surface.
- `apps/graph_web_v1/index.html` solo si se decide exponer enlaces cruzados reales.
- Eventual wiring en shell desktop/web según estrategia de integración.

## Confirmación de alcance de esta sesión
En esta sesión **NO se tocaron archivos existentes** del repositorio; los cambios son aditivos en archivos nuevos.
