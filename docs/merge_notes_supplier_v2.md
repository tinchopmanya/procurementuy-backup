# merge_notes_supplier_v2

## Objetivo de esta entrega
Evolucionar la surface aislada `supplier-v2` para que entregue una lectura comercial más fuerte en el primer fold, manteniendo el enfoque additive-only y sin tocar backend ni surfaces existentes.

## Archivos del slice actual
- `apps/supplier_web_v2/index.html`
- `apps/supplier_web_v2/mock_data.js`
- `apps/supplier_web_v2/data_provider.js`
- `apps/supplier_web_v2/adapters.js`
- `docs/merge_notes_supplier_v2.md`

## Mejoras realizadas en esta sesión
1. **Primer fold más fuerte**
   - Cabecera con nombre, RUT, estados RUPE/DGI y badge de recencia de actividad.
   - Panel de lectura rápida “¿Por qué importa?” con concentración comercial y checks recientes.
2. **Snapshot comercial ampliado**
   - Awards, monto histórico, última actividad y recencia de adjudicaciones.
   - Degradación honesta cuando la cobertura es baja.
3. **Bloques de análisis mejorados**
   - Compradores frecuentes con volumen y monto estimado.
   - Mix de categorías con conteo y monto.
   - Adjudicaciones relevantes ordenadas por recencia.
   - Señales comerciales + riesgos/comentarios con nivel/tone.
   - Links conceptuales a `graph-v1` y `product-v2`.
4. **Adapter/view-model mejorado**
   - Normaliza header, snapshot, adjudicaciones, señales, riesgos y acciones.
   - Deriva `activityBadge`, concentración y estados vacíos/incompletos.
5. **Mock data enriquecida**
   - Añade montos por comprador/categoría, señales comerciales y comentarios de riesgo.

## Cómo abrir manualmente la surface
1. Levantar el repo como archivos estáticos (flujo local habitual del equipo).
2. Abrir `apps/supplier_web_v2/index.html`.
3. En la toolbar:
   - `demo`: carga fixtures enriquecidos.
   - `live_not_implemented`: muestra degradación con error controlado.

## Provider aislado
API expuesta:
- `window.SupplierV2DataProvider.getSupplierV2Data({ mode, supplierTaxId })`

Modos:
- `demo`: devuelve fixture local.
- `live_not_implemented`: `throw new Error("Live supplier endpoint not wired yet")`.

## Qué falta para integrar de verdad en desktop
1. Definir endpoint live de supplier intelligence (ejemplo):
   - `GET /api/v1/product/suppliers/{rut}/intelligence`
2. Acordar contrato final del payload (signals/risks/snapshot) con backend.
3. Integrar navegación real desde surfaces desktop existentes (fuera del alcance de esta sesión).

## Archivos existentes que se tocarían luego (fuera de esta sesión)
- Shell/navegación desktop para exponer `supplier-v2`.
- Context links desde `product-v2` u otras vistas operativas.
- Routing visible para apertura integrada.

## Confirmación explícita
En esta sesión no se tocaron archivos fuera del slice permitido (`apps/supplier_web_v2/*` y este documento).
