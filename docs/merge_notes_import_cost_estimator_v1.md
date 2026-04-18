# merge_notes_import_cost_estimator_v1

## Objetivo
Consolidar `import_cost_estimator_v1` como un slice aislado y usable de `import cost proxy`, apoyado en datos reales del expediente cuando existan y degradando honestamente cuando no haya contexto importador suficiente.

## Qué quedó consolidado

### Backend live
- Endpoint real:
  - `GET /api/v1/product/import-cost-estimator?tender_id=...`
- Contrato prudente:
  - `meta`
  - `cost_proxy_summary`
  - `observed_import_context`
  - `reference_series`
  - `coverage`
  - `warnings`
  - `disclaimers`
  - `actions`

### Route aislada
- `GET /import-cost-estimator-v1`
- `GET /import-cost-estimator-v1/`
- `GET /import-cost-estimator-v1/index.html`

### Surface
- `live` pasa a ser el default
- `demo` queda como opt-in con `?mode=demo`
- la UI deja de vender landed cost exacto o viabilidad comercial
- el foco visible pasa a:
  - contexto usado
  - rango/proxy observado
  - referencias monetarias detectadas
  - coverage
  - warnings/disclaimers

## Fuente live real usada
Esta V1 no usa dataset aduanero materializado ni cálculo aduanero completo.

El live actual se construye únicamente sobre evidencia real ya disponible en el repo:
- `Tender`
- `Document`
- `DocumentPageText`
- `ExtractedFact`

El slice detecta, cuando existen en el expediente:
- referencias NCM
- país de origen
- Incoterms (`FOB`, `CIF`, `CFR`, `EXW`, `DDP`)
- referencias monetarias en `USD`

Sobre esa base arma un `proxy` de contexto importador. Si esa base no existe, responde `insufficient`.

## Mensaje de producto (prudencia)
Este slice **no** representa:
- costo landed exacto
- cotización comercial real
- liquidación aduanera
- cálculo fiscal completo

El lenguaje expuesto queda deliberadamente limitado a:
- proxy
- contexto observado
- referencia aproximada
- cobertura / matching / warnings

## Qué queda explícitamente fuera
- join real con datos de Aduanas/FTP
- matching robusto por NCM a universo importador externo
- costo exacto por régimen/tributo/logística
- simulación comercial
- score de viabilidad

## Cómo abrirlo
### Live
- `/import-cost-estimator-v1/?tender_id=<tender_id>`

### Demo
- `/import-cost-estimator-v1/?mode=demo`

### Query params mínimos
- `tender_id`
- opcional: `mode=demo`
- opcional: `api_base`

## Señal de cobertura
La V1 clasifica el resultado como:
- `strong`
- `partial`
- `insufficient`

La clasificación depende de:
- cantidad de documentos parseados
- cantidad de referencias monetarias observadas
- presencia o ausencia de NCM
- presencia o ausencia de origen
- presencia o ausencia de Incoterms

## Siguiente paso sugerido
No ampliar este slice con cálculo aduanero complejo todavía.

El siguiente slice real de producto, fuera de esta sesión, pasa a ser evaluar `pricing_intelligence_lab_v1` con el mismo estándar:
- usable
- prudente
- evidence-first
- sin claims exagerados
