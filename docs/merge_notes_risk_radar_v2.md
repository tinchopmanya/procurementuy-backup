# merge_notes_risk_radar_v2

## Objetivo
Crear una surface aislada `risk-radar-v2` para visualizar riesgos documentales/comerciales priorizados sin tocar archivos existentes del repositorio.

## Archivos nuevos creados
- `apps/risk_radar_web_v2/index.html`
- `apps/risk_radar_web_v2/mock_data.js`
- `apps/risk_radar_web_v2/data_provider.js`
- `apps/risk_radar_web_v2/adapters.js`
- `docs/merge_notes_risk_radar_v2.md`

## Cómo abrir manualmente la surface
1. Servir el repo como archivos estáticos (flujo local habitual del equipo).
2. Abrir directamente `apps/risk_radar_web_v2/index.html`.
3. Usar el selector de modo:
   - `demo` para fixtures locales.
   - `live_not_implemented` para validar degradación controlada.

## Qué incluye el prototipo
- Listado priorizado de riesgos por licitación con score, severidad, tipo principal, organismo y cobertura.
- Filtros por severidad, tipo de riesgo, organismo, cobertura y fecha.
- Trazabilidad por tarjeta (reason codes, snippet y source/page cuando existe).
- Acciones conceptuales: `Ver dossier`, `Abrir mejor evidencia`, `Ver en grafo`.
- Degradación honesta cuando faltan datos o cuando no hay resultados por filtros.

## Provider aislado
API disponible:
- `window.RiskRadarV2DataProvider.getRiskRadarV2Data({ mode })`

Modos:
- `demo`: devuelve fixtures limpios.
- `live_not_implemented`: arroja `Error("Live risk-radar endpoint not wired yet")`.

## Adapter / view-model
API disponible:
- `window.RiskRadarV2Adapters.adaptRiskRadarV2(raw, filters)`

Normaliza:
- listado de riesgos
- severidad y cobertura
- trazabilidad
- acciones sugeridas
- estados vacíos e incompletos
- opciones de filtro derivadas

## Qué falta para integración real en desktop
1. Definir endpoint live de radar de riesgos (ejemplo sugerido):
   - `GET /api/v1/product/risk-radar`
2. Definir contrato final de filtros en backend (severidad, tipo, organismo, cobertura, rango de fechas).
3. Integrar navegación real desde surfaces desktop existentes (fuera del alcance de esta sesión).

## Archivos existentes que probablemente se tocarían luego (fuera de esta sesión)
- Shell/navegación principal de desktop para exponer acceso a `risk-radar-v2`.
- Context links desde `product-v2` y/o vistas operativas.
- Registro de routing visible si se decide integración nativa.

## Confirmación explícita
En esta sesión no se modificó ningún archivo existente del repo.
Solo se agregaron archivos nuevos para mantener estrategia additive-only y minimizar conflictos de merge.
