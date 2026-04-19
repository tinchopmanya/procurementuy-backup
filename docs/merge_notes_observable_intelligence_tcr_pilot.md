# Merge Notes: observable_intelligence_tcr_pilot

## Vertical piloto elegida

- contexto institucional / resoluciones TCR por organismo

## Por que se eligio

- ya existe modelo persistido `TcrResolution`
- ya existe matching heuristico por organismo en enrichment
- permite validar el nucleo reusable fuera del flujo tender / award / document
- el costo es bajo porque es read-only y no requiere surface nueva

## Que se implemento

- adapter read-only en `apps/api/app/services/observable_intelligence_institutional.py`
- endpoint interno de inspeccion:
  - `GET /api/v1/internal/observable-intelligence/tcr-overview`
- wrapper reusable:
  - `ObservableIntelligenceAdapterPreview`

## Que valida del nucleo

- `coverage_summary`
- `warning`
- `disclaimer`
- `action`
- `deep_link`
- `evidence_reference`
- `observed_signal`
- `insight_block`
- `intelligence_overview`

## Que mostro sobre la frontera core vs vertical

El nucleo reusable soporta bien una semantica distinta a licitaciones cuando la vertical adapta:

- el contexto
- la heuristica de matching
- la intensidad de coverage
- los signals observados

sin obligar al core a saber de tenders, awards o facts procurement-specific.

## Que sigue algo pegado a licitaciones

- el lenguaje actual de algunos summaries del overview original en `product.py`
- la composicion principal sigue donada por licitaciones
- el uso de `product.py` como primer adapter publico sigue siendo vertical-specific por diseño

## Riesgo controlado

- no cambia contratos publicos de producto
- no toca demo
- no toca identidad v3.1
- no toca `graph-v1`
- no agrega nueva capacidad visible de producto
