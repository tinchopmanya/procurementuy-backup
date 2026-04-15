# merge_notes_competitor_concentration_lab_v1

## Objetivo
Crear una surface aislada `competitor_concentration_lab_v1` para analizar concentración competitiva y recurrencia de ganadores en procurement, sin tocar archivos existentes del repositorio.

## Archivos nuevos creados
- `apps/competitor_concentration_lab_v1/index.html`
- `apps/competitor_concentration_lab_v1/mock_data.js`
- `apps/competitor_concentration_lab_v1/data_provider.js`
- `apps/competitor_concentration_lab_v1/adapters.js`
- `docs/merge_notes_competitor_concentration_lab_v1.md`

## Cómo abrir manualmente la surface
1. Servir el repositorio como estático (flujo local habitual).
2. Abrir `apps/competitor_concentration_lab_v1/index.html`.
3. Usar modo:
   - `demo`: usa fixtures locales.
   - `live_not_implemented`: valida degradación controlada.

## Qué incluye el prototipo
- Resumen de concentración (nivel, ganador recurrente, share, periodo y alcance).
- Ranking de competidores (wins/share/recencia y señal de dominancia).
- Incumbencia y dependencia por organismo/categoría con hotspots.
- Lectura de producto separando dato histórico, señal interpretativa y advertencia comercial.
- Warnings comerciales y disclaimers prudentes.

## Mensajes de producto (prudencia)
La UI distingue explícitamente:
- frecuencia histórica de adjudicación,
- concentración observada,
- hipótesis comercial,
- warning de incumbencia,

y evita presentar estas señales como acusación de colusión o irregularidad.

## Provider aislado
API:
- `window.CompetitorConcentrationV1DataProvider.getCompetitorConcentrationData({ mode })`

Modos:
- `demo`: devuelve fixture local.
- `live_not_implemented`: `throw new Error("Live competitor concentration endpoint not wired yet")`.

## Adapter / view-model
API:
- `window.CompetitorConcentrationV1Adapters.adaptCompetitorConcentration(raw)`

Normaliza:
- summary de concentración,
- ranking de competidores,
- hotspots de dependencia,
- warnings comerciales y disclaimers,
- cobertura/calidad y acciones sugeridas.

## Qué falta para integración real en desktop
1. Definir endpoint live sugerido:
   - `GET /api/v1/product/competitor-concentration`
2. Definir contrato de payload final (summary, ranking, hotspots, warnings, disclaimers).
3. Integrar navegación real desde surfaces desktop existentes (fuera de esta sesión).

## Archivos existentes a tocar más adelante (fuera de esta sesión)
- Shell de navegación desktop para exponer este laboratorio.
- Context links desde `product-v2` o explorer comercial.
- Registro de routing integrado si aplica.

## Confirmación explícita
En esta sesión no se modificó ningún archivo existente del repositorio.
Solo se agregaron archivos nuevos para mantener estrategia additive-only.
