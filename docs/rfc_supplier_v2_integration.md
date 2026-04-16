# RFC: supplier_v2 integration V1

## Status
Propuesto.

## Objective
Integrar `supplier_web_v2` al flujo real de ProcurementUY como una vista operativa de proveedor orientada a decision comercial rapida, sin abrir un vertical nuevo ni exigir backend nuevo de alto riesgo.

## Product goal
- Resolver la pregunta: "este proveedor tiene actividad, volumen y contexto suficiente como para dedicar tiempo comercial?"
- Usuario objetivo: analista comercial / bid manager que ya esta mirando un llamado o un proveedor identificado por RUT.
- Valor inmediato: consolidar identidad, estado registral visible, actividad historica, organismos recurrentes y adjudicaciones recientes en una sola lectura corta.

## What the isolated slice proposes
El slice aislado propone 6 bloques:
1. Header: nombre, RUT, RUPE, DGI, recencia de actividad y resumen ejecutivo.
2. Primer fold: por que importa + checks recientes RUPE/DGI.
3. Snapshot comercial: awards, monto historico, ultima actividad, recencia.
4. Top buyers.
5. Top categories.
6. Recent awards + signals/risks.

## Current backend that already exists
### Reusable now
- `GET /api/v1/product/suppliers/{rut}/profile`
  - expone `rut`, `name`, `registrations`, `awards_count`, `top_orgs`, `top_rubros`, `recent_awards`, `historical_amount_uyu`, `last_activity_at`, `evidence_summary`
- `GET /api/v1/suppliers/{tax_id}`
  - expone RUPE, DGI, `award_count`, `historical_amount_uyu`, `last_activity_at`, `frequent_organizations`, `frequent_categories`, `evidence`
- `GET /api/v1/suppliers/{tax_id}/awards`
  - expone adjudicaciones historicas recientes con organismo, fecha y montos
- `SupplierQueryService`
  - ya calcula `award_count`, `historical_amount_uyu`, `last_activity_at`, `frequent_organizations`
  - ya combina `supplier_award_history` como fuente primaria con fallback por facts
- `ProductTenderQueryService.get_supplier_profile`
  - ya arma un contrato producto-grado y ya tiene criterio de cobertura/evidence
- `graph-v1`
  - ya acepta `supplier_rut` como deep link

### Real gaps today
- `top_rubros` no es todavia una taxonomia supplier-grade confiable.
  - hoy deriva de `frequent_categories`, y esas categorias salen de `Tender.procurement_method`.
  - el propio backend ya evita mostrarlas como rubros de producto salvo casos muy basicos.
- No existe un `executive_summary` confiable en backend.
- No existen `commercial_signals` y `risk_comments` supplier-grade como contrato real.
- DGI ya existe, pero algunos estados son explicitamente degradados y no deben traducirse a "ok comercial".
- BCU no esta expuesto como supplier-grade en el contrato de producto actual.

## V1 scope
### In
- Apertura por `rut`.
- Header con:
  - `supplier_name`
  - `rut`
  - `rupe.status`
  - `rupe.checked_at`
  - `dgi.status`
  - `dgi.checked_at`
  - badge de actividad derivado desde `last_activity_at`
- Snapshot comercial con:
  - `awards_count`
  - `historical_amount_uyu`
  - `last_activity_at`
  - `recent_award_at` derivado de `recent_awards[0]`
- Top organismos:
  - hasta 5 `top_orgs`
- Adjudicaciones recientes:
  - hasta 5 `recent_awards`
- Cobertura/evidence summary:
  - `coverage`
  - `notes`
  - `sources`

### Out for V1
- `executive_summary` generado o editorializado
- `top_categories` / rubros como bloque principal
- `commercial_signals`
- `risk_comments`
- validacion BCU supplier-grade
- links globales nuevos o routing nuevo

## Honest degradation for V1
- Si no hay awards:
  - mostrar header registral
  - mostrar snapshot con `awards_count = 0`
  - ocultar/hacer empty state de top organismos y adjudicaciones
  - copy honesto: "Sin adjudicaciones visibles en la cobertura actual."
- Si RUPE no existe:
  - mostrar `Sin evidencia`
- Si DGI devuelve estado degradado:
  - mostrar el estado tal cual y la nota auditada del backend
  - no tratarlo como señal positiva
- Si `top_rubros` no es confiable:
  - no mostrar bloque de categorias en V1
- Si la identidad supplier existe solo por cobertura parcial:
  - mantener visible `evidence_summary.coverage` y `notes`

## Entry point
### Recommended V1 entry
Integrar `supplier-v2` como evolucion del supplier profile ya existente dentro de la surface de producto, no como ruta nueva paralela.

### Why
- Ya existe contrato `GET /api/v1/product/suppliers/{rut}/profile`
- Ya existe flujo de tender detail a supplier profile en la surface de producto actual
- Evita duplicar surfaces y reduce riesgo de inconsistencia

### Identifier
- `rut`
- Normalizado a solo digitos en backend, como ya hace `ProductTenderQueryService._normalize_rut`

### Secondary entry later
- Deep link desde `graph-v1` por `supplier_rut`
- No necesario para V1 inicial

## Minimal live contract for V1
Recomendacion: reutilizar el endpoint existente y explicitar este shape minimo de UI.

```json
{
  "rut": "219999990019",
  "name": "Tecnologia Medica del Sur SAS",
  "registrations": {
    "rupe": {
      "status": "vigente",
      "checked_at": "2026-04-10T09:30:00Z",
      "note": "Registro RUPE visible en contrato de producto."
    },
    "dgi": {
      "status": "valid",
      "checked_at": "2026-04-09T16:12:00Z",
      "note": "Consulta DGI valida y utilizable."
    },
    "bcu": {
      "status": "not_available",
      "checked_at": null,
      "note": "No expuesto en V1."
    }
  },
  "awards_count": 37,
  "top_orgs": [
    { "org_name": "ASSE", "count": 12 },
    { "org_name": "MSP", "count": 7 }
  ],
  "recent_awards": [
    {
      "tender_id": "ocds-...",
      "tender_title": "Adquisicion de monitores multiparametricos",
      "org_name": "ASSE",
      "published_at": "2026-03-10T10:00:00Z",
      "amount_uyu": 16400000,
      "amount_reference": 16400000,
      "amount_currency": "UYU",
      "source_type": "arce_ocds_historico",
      "source_url": "https://..."
    }
  ],
  "historical_amount_uyu": 128400000,
  "last_activity_at": "2026-03-28T12:00:00Z",
  "evidence_summary": {
    "coverage": "high",
    "notes": [
      "No hay rubros/categorias product-grade disponibles en el contrato actual."
    ],
    "sources": ["rupe", "dgi"]
  }
}
```

## Minimal adapter/view-model for V1
El front de `supplier-v2` deberia adaptar ese contrato a:
- `header`
  - `supplier_name`
  - `tax_id`
  - `rupe`
  - `dgi`
  - `activity`
- `snapshot`
  - `awards_count`
  - `historical_amount_uyu`
  - `last_activity_at`
  - `top_buyers` derivado de `top_orgs`
  - `flags.low_coverage`
- `related_awards`
  - desde `recent_awards`
- `coverage`
  - desde `evidence_summary`

No deberia inventar:
- resumen ejecutivo
- riesgos editoriales
- categorias/rubros no confiables

## Reuse plan
### Reuse as-is
- `ProductTenderQueryService.get_supplier_profile`
- `SupplierQueryService.get_supplier`
- `SupplierQueryService.list_supplier_awards`
- tablas `suppliers`, `dgi_certificate_checks`, `supplier_award_history`

### Minimal backend helper if needed
Solo si hace falta para simplificar la UI:
- helper pequeño de adaptacion en backend o frontend para derivar:
  - `recent_award_at`
  - `activity_badge`
  - `low_coverage`

No se justifica en V1:
- endpoint nuevo `supplier intelligence`
- motor de signals/risk comments
- taxonomia nueva de rubros supplier-grade

## Risks
### Strong data
- identidad por `rut`
- RUPE snapshot
- audit trail DGI
- awards historicos en `supplier_award_history`
- `historical_amount_uyu`
- organismos frecuentes
- recencia de actividad

### Partial data
- `top_rubros`
- cualquier lectura de categorias como producto
- DGI como señal comercial positiva en estados degradados
- recent awards provenientes de fallback por facts cuando no hay historia soberana suficiente

### Overpromise risk
- presentar DGI como "ok comercial" cuando el estado es degradado
- presentar procurement method como rubro/categoria de negocio
- inventar `signals` o `risk_comments` sin reglas product-grade y evidencia explicita
- vender `supplier-v2` como score/IA supplier cuando hoy lo fuerte es identidad + historia + cobertura

## Success criteria
`supplier-v2` V1 sirve si:
- un usuario puede abrir un supplier por `rut` desde contexto real de producto
- ve en menos de 10 segundos:
  - quien es
  - si tiene actividad visible
  - con que organismos aparece mas
  - cuales son sus adjudicaciones recientes
  - cuanta cobertura real hay
- cuando falta informacion, la UI degrada sin inventar bloques
- la V1 se monta sobre contratos existentes o cambios minimos, sin endpoint nuevo grande

## Explicit non-goals for this RFC
- no registrar rutas nuevas
- no tocar `product-v2`, `graph-v1`, `/app/` ni backend en esta sesion
- no definir copy final de marketing
- no diseñar signals/risk engine supplier-grade
