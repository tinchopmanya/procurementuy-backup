# Observable Intelligence Core Baseline

## Estado

Este documento congela la verdad actual del nucleo reusable de `observable intelligence` como baseline estable.

Decision de cierre:

- `core_baseline_frozen`

La decision aplica al nucleo reusable. No implica congelar los adapters verticales ni las surfaces publicas de producto.

## Proposito del nucleo

El nucleo existe para componer lecturas observables, coverage-aware y evidence-first de manera reusable entre verticales, sin depender de una semantica de dominio concreta.

Su responsabilidad es:

- ofrecer contratos comunes para coverage, warnings, disclaimers, actions, evidence, signals, blocks y overview
- ofrecer builders deterministas para componer esos contratos
- ofrecer helpers neutrales para lenguaje base, summary compuesto base, notes base e insufficiency markers

No es responsabilidad del nucleo:

- decidir lenguaje de negocio visible por vertical
- definir logica procurement-specific, institucional-specific o de otra vertical
- definir surfaces publicas
- resolver persistencia o matching soberano de identidad

## Frontera core vs adapter

### Core reusable

El core reusable incluye:

- contratos en `apps/api/app/schemas/observable_intelligence.py`
- builders comunes en `apps/api/app/services/observable_intelligence.py`
- lenguaje base neutral en `apps/api/app/services/observable_intelligence_language.py`
- summary compuesto base neutral en `apps/api/app/services/observable_intelligence_summary.py`
- notes y insufficiency markers neutrales en `apps/api/app/services/observable_intelligence_notes.py`

### Adapter-specific

Los adapters siguen siendo responsables de:

- elegir fuentes y contexto de la vertical
- traducir datos del dominio a coverage, warnings, signals, evidence y blocks
- definir `strong_subject`, `partial_subject` e `insufficient_subject`
- redactar summaries vertical-specific que no deben vivir en el core
- mantener compatibilidad con contratos publicos de la vertical

### Regla practica

Si una decision puede expresarse sin mencionar tender, award, supplier, TCR, resolucion, organismo ni otra entidad de negocio concreta, probablemente pertenece al core.

Si la decision necesita lenguaje visible de negocio, fuente concreta o framing de producto, debe quedar en el adapter.

## Inventario estable del core

### Contratos

Archivo:

- `apps/api/app/schemas/observable_intelligence.py`

Componentes:

- `ObservableCoverageSummary`
- `ObservableWarning`
- `ObservableDisclaimer`
- `ObservableAction`
- `ObservableEvidenceReference`
- `ObservableSignal`
- `ObservableInsightBlock`
- `ObservableDeepLink`
- `ObservableIntelligenceOverview`
- `ObservableIntelligenceAdapterPreview`

### Builders comunes

Archivo:

- `apps/api/app/services/observable_intelligence.py`

Componentes:

- `ObservableIntelligenceBuilder.dedupe_text_values`
- `build_coverage_summary`
- `build_warning`
- `build_warnings`
- `build_disclaimer`
- `build_disclaimers`
- `build_action`
- `build_deep_link`
- `build_evidence_reference`
- `build_signal`
- `build_insight_block`
- `build_intelligence_overview`

### Lenguaje base neutral

Archivo:

- `apps/api/app/services/observable_intelligence_language.py`

Componentes:

- normalizacion de niveles
- summary base por `strong / partial / insufficient`
- drill-down note base
- disclaimers base
- labels base de acciones y deep links
- warnings base de falta de contexto, heuristica y detalle parcial
- notes base de observaciones visibles

### Summary compuesto base

Archivo:

- `apps/api/app/services/observable_intelligence_summary.py`

Componentes:

- `resolve_summary_level`
- `build_overview_summary`

Responsabilidad:

- resolver nivel compuesto base desde `coverage_level` y `confidence_level`
- agregar un sufijo neutral segun warnings, signals, evidencia visible e insufficiency markers

### Notes e insufficiency markers base

Archivo:

- `apps/api/app/services/observable_intelligence_notes.py`

Componentes:

- `insufficient_note`
- `partial_note`
- `missing_context_note`
- `visible_evidence_note`
- `limited_comparability_note`
- `no_observed_signal_note`
- `count_markers`

## Adapters validados

### Adapter de licitaciones

Archivo principal:

- `apps/api/app/services/product.py`

Que valida:

- uso del core en un flujo rico de tender, benchmark, pricing, risk, concentration e import proxy
- preservacion de contratos publicos de producto
- composicion reusable del `observable_intelligence overview`

### Adapter institucional TCR

Archivo principal:

- `apps/api/app/services/observable_intelligence_institutional.py`

Que valida:

- uso del core fuera del flujo tender/award/docs clasico
- soporte de coverage, warnings, evidence, signals y overview sobre una semantica institucional distinta
- adapter read-only y de bajo riesgo

## Invariantes del core

Las siguientes reglas se consideran baseline estable:

1. El core debe seguir siendo deterministico.
2. El core no debe depender de una vertical concreta.
3. El core no debe imponer copy de negocio visible.
4. El core debe poder operar con adapters read-only.
5. El core debe preservar contratos comunes aunque cambie la vertical.
6. El core debe seguir siendo testeable con fixtures pequenos.

## Que queda fuera del core

Esto sigue explicitamente fuera del core:

- endpoints publicos de producto
- `product-v2`
- `graph-v1`
- adapters y contracts publicos vertical-specific
- matching soberano, identidad v3.1, backfill y apply
- demo y labs visibles

## Como una vertical consume el core

Flujo recomendado:

1. Recolectar contexto y fuentes de la vertical.
2. Traducir ese contexto a:
   - `coverage`
   - `warnings`
   - `disclaimers`
   - `evidence`
   - `signals`
   - `notes`
3. Usar el core para:
   - normalizar lenguaje base
   - resolver summary compuesto base
   - construir overview, blocks y deep links
4. Mantener en adapter:
   - los summaries utiles para usuario final
   - el framing de la vertical
   - las referencias visibles de negocio

## Guia corta para crear un adapter nuevo

Checklist minimo:

1. Elegir un contexto read-only y de bajo riesgo.
2. Definir claramente:
   - `context_type`
   - `context_key`
   - `context_label`
3. Traducir las fuentes del dominio a coverage, warnings y evidence.
4. Usar `ObservableIntelligenceSummaryBuilder` para el summary compuesto base.
5. Usar `ObservableIntelligenceNotes` solo para notes neutrales.
6. Dejar el lenguaje vertical-specific en el adapter.
7. Exponer primero un endpoint interno o de inspeccion antes de abrir surface publica.

## Regla de cambios futuros

### Cambios additive

Se consideran additive:

- agregar nuevos helpers neutrales
- agregar nuevos adapters
- agregar nuevos signals o blocks en un adapter
- agregar nuevos tests del core

### Cambios breaking

Se consideran breaking:

- cambiar forma o significado de los contratos comunes
- cambiar el significado base de `strong / partial / insufficient`
- mover semantica visible de negocio al core
- introducir dependencias de vertical dentro de schemas o builders comunes

### Cambios vertical-only

Se consideran vertical-only:

- cambiar summaries visibles de una vertical
- agregar coverage notes o deep links propios de una vertical
- ajustar framing institucional, procurement-specific o similar

## Criterios para tocar el core

Solo conviene tocar el core si se cumple al menos una de estas:

- dos adapters distintos repiten la misma decision neutral
- la decision puede expresarse sin lenguaje de dominio
- la extraccion mejora testabilidad y no rompe contratos comunes

Si no se cumple eso, la decision debe quedarse en el adapter.

## Estado de congelamiento

El baseline estable del nucleo puede considerarse congelado para la etapa actual porque:

- los contratos comunes ya estan explicitados
- la composicion reusable ya esta validada
- el lenguaje base, summaries base y notes base ya estan neutralizados
- existen dos adapters validados con semanticas distintas

Lo siguiente ya no es consolidacion del nucleo, sino uso controlado del baseline en futuras verticales.
