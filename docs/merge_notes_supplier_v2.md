# merge_notes_supplier_v2

## Objetivo actual del slice
Convertir `supplier-v2` en una V1 real y acotada, montada sobre el contrato existente `GET /api/v1/product/suppliers/{rut}/profile`, sin inventar bloques que hoy no tienen respaldo product-grade.

## Archivos del slice actual
- `apps/supplier_web_v2/index.html`
- `apps/supplier_web_v2/mock_data.js`
- `apps/supplier_web_v2/data_provider.js`
- `apps/supplier_web_v2/adapters.js`
- `docs/merge_notes_supplier_v2.md`

## Qué implementa esta V1
1. **Header registral**
   - Nombre
   - RUT
   - estado RUPE
   - estado DGI
   - badge de actividad derivado de `last_activity_at`
2. **Snapshot comercial**
   - `awards_count`
   - `historical_amount_uyu`
   - `last_activity_at`
   - `recent_award_at`
3. **Top organismos**
   - derivado de `top_orgs`
4. **Recent awards**
   - derivado de `recent_awards`
5. **Evidence summary**
   - `coverage`
   - `notes`
   - `sources`
6. **Entrada por RUT**
   - query param `?rut=<digits>`
   - query param `?mode=live|demo`

## Qué se dejó fuera a propósito
- `executive_summary`
- `top_categories`
- `commercial_signals`
- `risk_comments`
- BCU supplier-grade

## Provider real
API expuesta:
- `window.SupplierV2DataProvider.getSupplierV2Data({ mode, supplierTaxId })`

Modos:
- `live`: consume `/api/v1/product/suppliers/{rut}/profile`
- `demo`: usa fixture alineado al contrato real

## Degradación honesta
- Si no hay awards visibles:
  - se mantiene header registral
  - snapshot con `awards_count = 0`
  - empty states en organismos y adjudicaciones
- Si RUPE o DGI no tienen evidencia utilizable:
  - se muestra el estado visible y su nota
  - no se infiere una señal positiva
- Si la cobertura es limitada:
  - `evidence_summary` queda visible
  - no se inventan bloques editoriales

## Entry / navegación del slice
- Vista standalone accesible por `rut`
- Ruta real expuesta:
  - `/supplier-v2`
  - `/supplier-v2/`
  - `/supplier-v2/index.html`
- link a `graph-v1` reutilizando `supplier_rut`
- no se tocó navegación global en esta sesión

## Confirmación explícita
En esta sesión no se tocaron `/app/`, `/product/`, `graph-v1` ni backend existente.
Los cambios quedaron acotados al slice `supplier_web_v2` y su documentación local.
