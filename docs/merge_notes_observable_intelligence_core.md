# Merge Notes: observable_intelligence_core

## Objetivo

Formalizar un nucleo reusable de "inteligencia observable" a partir de la vertical licitaciones ya consolidada, sin abrir nuevas capacidades visibles de producto y sin romper contratos actuales.

## Que quedo en el nucleo reusable

- contratos genericos en `apps/api/app/schemas/observable_intelligence.py`
  - `ObservableCoverageSummary`
  - `ObservableWarning`
  - `ObservableDisclaimer`
  - `ObservableAction`
  - `ObservableEvidenceReference`
  - `ObservableSignal`
  - `ObservableInsightBlock`
  - `ObservableDeepLink`
  - `ObservableIntelligenceOverview`
- builders reutilizables en `apps/api/app/services/observable_intelligence.py`
  - dedupe de textos
  - builders de coverage, warnings, disclaimers, actions y deep links
  - builders de evidence references, signals e insight blocks
  - builder final de `ObservableIntelligenceOverview`

## Que sigue siendo licitaciones-specific

- queries a `Tender`, `Document`, `ExtractedFact` y `SupplierAwardHistory`
- reglas de benchmark, import proxy y concentracion sobre adjudicaciones
- logica procurement-specific dentro de `apps/api/app/services/product.py`
- contratos expuestos por `api/v1/product/*`

## Que usa adapter

- `ProductTenderQueryService._build_observable_intelligence_overview(...)`
  adapta tender/docs/awards/facts al nucleo reusable
- `ProductTenderQueryService._adapt_observable_actions(...)`
  adapta `ObservableAction[]` al contrato de overview actual
- `ProductTenderQueryService._adapt_observable_deep_links(...)`
  adapta `ObservableDeepLink[]` al contrato de overview actual

## Compatibilidad preservada

- no se cambian endpoints actuales de producto
- `product-v2` sigue consumiendo el mismo contrato visible
- los drill-downs existentes no cambian

## Para que queda preparado

Este nucleo queda listo para futuras verticales que necesiten:

- coverage-aware summaries
- warnings/disclaimers/actions consistentes
- signals trazables con evidencia
- overview compuesto con deep links y bloques de insight

sin obligar a copiar la logica de licitaciones ni a reutilizar lenguaje procurement-specific como contrato base.
