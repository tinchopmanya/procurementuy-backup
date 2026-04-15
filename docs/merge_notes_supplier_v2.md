# merge_notes_supplier_v2

## Objetivo de esta entrega
Crear una surface **aislada** `supplier-v2` para análisis comercial de proveedor, en modo additive-only y sin tocar archivos existentes del repo.

## Archivos nuevos creados
- `apps/supplier_web_v2/index.html`
- `apps/supplier_web_v2/mock_data.js`
- `apps/supplier_web_v2/data_provider.js`
- `apps/supplier_web_v2/adapters.js`
- `docs/merge_notes_supplier_v2.md`

## Cómo abrir manualmente la surface
1. Levantar el entorno local como se hace habitualmente para servir archivos estáticos del repo.
2. Abrir directamente:
   - `/apps/supplier_web_v2/index.html` (file/static server)
3. En la toolbar:
   - `demo`: carga fixtures locales.
   - `live_not_implemented`: muestra degradación con error controlado.

## Qué incluye el prototipo
- Cabecera de proveedor (nombre, RUT, RUPE, DGI, resumen ejecutivo).
- Snapshot comercial (awards, monto histórico, recencia, estado de cobertura).
- Relaciones útiles (top compradores, top rubros).
- Top adjudicaciones relacionadas.
- Links conceptuales preparados a:
  - `graph-v1`
  - `product-v2`

## Provider aislado
- API expuesta: `window.SupplierV2DataProvider.getSupplierV2Data({ mode, supplierTaxId })`
- Modos:
  - `demo` -> devuelve fixture local.
  - `live_not_implemented` -> `throw new Error("Live supplier endpoint not wired yet")`.

## Adapter / view-model
- API expuesta: `window.SupplierV2Adapters.adaptSupplierV2(raw)`
- Normaliza:
  - `header`
  - `snapshot`
  - `related_awards`
  - `action_links`
- Incluye banderas de degradación honesta para estados vacíos.

## Qué falta para integrar de verdad en desktop
1. Definir endpoint live de supplier intelligence v2 (ej: `GET /api/v1/product/suppliers/{rut}/intelligence`).
2. Acordar contrato de response estable para reemplazar fixtures demo.
3. Integrar navegación real desde surface desktop (pendiente tocar archivos existentes fuera de esta sesión).

## Archivos existentes a tocar más adelante (fuera de esta sesión)
- En una sesión de integración, típicamente habría que tocar:
  - surface desktop que agrega navegación global,
  - links/contexto desde `product-v2` o shell principal,
  - routing visible para abrir `supplier-v2` desde flujos reales.

## Confirmación explícita
En esta sesión **NO** se modificaron archivos existentes del repositorio.
Solo se agregaron archivos nuevos para minimizar conflictos de merge.
