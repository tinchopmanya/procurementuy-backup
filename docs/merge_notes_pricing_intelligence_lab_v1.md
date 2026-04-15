# merge_notes_pricing_intelligence_lab_v1

## Objetivo
Crear una surface aislada `pricing_intelligence_lab_v1` para evaluar benchmark de precios, competencia y viabilidad comercial sin tocar archivos existentes del repo.

## Archivos nuevos creados
- `apps/pricing_intelligence_lab_v1/index.html`
- `apps/pricing_intelligence_lab_v1/mock_data.js`
- `apps/pricing_intelligence_lab_v1/data_provider.js`
- `apps/pricing_intelligence_lab_v1/adapters.js`
- `docs/merge_notes_pricing_intelligence_lab_v1.md`

## Cómo abrir manualmente la surface
1. Servir el repo como estático (flujo local habitual).
2. Abrir `apps/pricing_intelligence_lab_v1/index.html`.
3. Usar modo:
   - `demo` para fixtures.
   - `live_not_implemented` para validar degradación controlada.

## Qué incluye el prototipo
- Benchmark histórico ganador con referencia adjudicada y banda visual.
- Concentración/competencia (ganador recurrente, share aproximado, top competidores).
- Viabilidad comercial con score y semáforo (`viable`, `ajustado`, `riesgoso`).
- Referencias de mercado/importación separadas como **proxy/estimación**.
- Warnings de calidad de dato y cobertura parcial.
- Links conceptuales a `product-v2` y `graph-v1` (sin integración de rutas).

## Mensajes de prudencia de producto
La UI distingue explícitamente:
- dato histórico fuerte,
- proxy de mercado,
- estimación de costo importado,
- margen/viabilidad estimada,

para evitar comunicar costo real exacto del proveedor cuando no existe esa evidencia.

## Provider aislado
API:
- `window.PricingIntelligenceLabV1DataProvider.getPricingIntelligenceData({ mode })`

Modos:
- `demo`: devuelve fixtures limpios.
- `live_not_implemented`: `throw new Error("Live pricing intelligence endpoint not wired yet")`.

## Adapter / view-model
API:
- `window.PricingIntelligenceV1Adapters.adaptPricingIntelligence(raw)`

Normaliza:
- benchmark histórico,
- concentración competitiva,
- viabilidad y deltas,
- referencias de mercado/importación,
- cobertura y warnings de calidad,
- acciones sugeridas.

## Qué falta para integración real en desktop
1. Definir endpoint live de pricing intelligence (ejemplo):
   - `GET /api/v1/product/pricing-intelligence-lab`
2. Definir contrato de payload (benchmark, competition, viability, proxies de mercado, warnings).
3. Integrar navegación real en surfaces desktop existentes (fuera del alcance de esta sesión).

## Archivos existentes a tocar más adelante (fuera de esta sesión)
- Shell de navegación desktop para exponer acceso al laboratorio.
- Context links desde `product-v2` / explorer comercial.
- Registro de routing integrado, si aplica.

## Confirmación explícita
En esta sesión no se modificó ningún archivo existente del repositorio.
Solo se agregaron archivos nuevos para mantener estrategia additive-only.
