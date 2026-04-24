# Roadmap puente: baseline v2 congelada hacia target v3.1

## A. Decision vigente

- La baseline auditada queda congelada como referencia operativa de trabajo.
- v3.1 queda adoptado como target de arquitectura de identidad.
- La migracion sera gradual.
- Los contratos externos y aliases de producto se preservan durante la transicion.

## B. Que queda congelado

No reabrir esto salvo bug real:

- surfaces auditadas: `/app/`, `/app-v2/`, `/product/`, `/product-v2/`, `/graph-v1/`, `/supplier-v2/`
- contratos de producto auditados bajo `api/v1/product/*`
- pipeline documental actual, segmentos, facts y comportamiento evidence-first
- flujos de producto ya validados en los dos audits
- la clasificacion de que piezas estan `integrado`, `parcial` o `prototipo aislado`

## C. Que cambia con v3.1

La transicion cambia el modelo interno de identidad:

- `entity` canonica
- `entity_identifier` para identificadores jurisdiccionales
- `supplier_view` como proyeccion procurement
- resolver explicito para lookup exacto y aliases
- proyeccion Neo4j alineada a `Entity` mas `SupplierView`

El objetivo es dejar de tratar identificadores jurisdiccionales como identidad soberana del recurso.

## D. Que NO se rompe

Lo siguiente debe seguir funcionando a nivel de surface y contrato:

- aliases de producto y contratos externos
- `product-v2`
- `supplier-v2`
- `graph-v1` como surface
- la capa documental y de evidencia
- la ergonomia actual por RUT donde ya este expuesta

## E. Orden de transicion

1. Agregar las nuevas tablas de identidad y sus seeds sin remover el comportamiento externo actual.
2. Hacer backfill de los suppliers actuales hacia `entity`, `entity_identifier` y `supplier_view`.
3. Introducir resolucion por alias para los endpoints supplier-facing actuales.
4. Reescribir los jobs de RUPE y DGI para leer y refrescar sobre el nuevo modelo de identidad.
5. Rehacer la proyeccion del grafo para alinearla con identidad canonica y vista procurement.
6. Correr tests de regresion y checks de contrato despues de cada paso.

Guardrails minimos de transicion:

- el backfill debe preservar la cobertura actual de suppliers
- los normalized identifiers ambiguos deben saltarse y quedar marcados para review antes de cualquier apply más amplio
- los aliases deben preservar los response shapes actuales
- los jobs deben dejar de escribir identidad por atajos legacy
- el grafo debe mejorar o al menos preservar el comportamiento actual de la surface
- los tests de regresion deben cubrir contratos ya validados en la baseline

Estado operativo del gate de backfill:

- bloque 1: tablas y resolver base
- bloque 2: backfill aditivo
- bloque 3: comando operativo con `dry-run` / `apply`
- hardening pre-apply: los duplicated normalized identifiers no generan bindings ambiguos y quedan en carril de review
- canary apply chico validado antes de cualquier escritura más amplia
- milestone completado: aliases de lectura sobre resolver para supplier lookups, preservando contratos vivos
- milestone completado: reproyección interna de graph sobre `Entity` + `SupplierView`, preservando `graph-v1` a nivel de surface y contrato
- milestone completado: consolidación prudente de `award_price_benchmark_lab_v1` como benchmark histórico usable, con sample-size y warnings explícitos
- milestone completado: consolidación prudente de `risk_radar_web_v2` como radar operativo usable, con evidencia, coverage y warnings explícitos
- milestone completado: consolidación prudente de `competitor_concentration_lab_v1` como lectura descriptiva de concentración observada, con coverage y warnings explícitos
- siguiente milestone real: evaluar `import_cost_estimator_v1` como próximo slice acotado de contexto/costo proxy

## F. Criterio de done

La transicion a v3.1 se considera done cuando todo esto es cierto:

- existe identidad canonica poblada para los suppliers procurement actuales
- los aliases supplier-facing resuelven via el nuevo modelo de identidad
- los contratos auditados de producto siguen estables
- `supplier-v2` sigue funcionando como surface real sin regresion contractual
- `graph-v1` corre sobre la proyeccion alineada sin romper la surface
- los jobs de RUPE y DGI operan bajo las nuevas reglas
- pasan los tests de regresion y los checks de baseline
- la migracion ya no necesita identidad legacy de supplier como source of truth interno

## G. Estado de slices prudentes

Slices ya consolidados sobre la base saneada:

- `award_price_benchmark_lab_v1`
- `risk_radar_web_v2`
- `competitor_concentration_lab_v1`
- `import_cost_estimator_v1`
- `pricing_intelligence_lab_v1`

El criterio comun que queda fijado para estos slices es:

- capacidad usable y aislada
- evidencia o contexto trazable
- coverage-aware
- degradacion honesta a `partial` o `insufficient`
- sin claims exagerados ni motor opaco adicional

El milestone siguiente ya quedo cubierto con una integracion contextual y poco invasiva dentro de `product-v2`:

- endpoint compuesto `product/intelligence-overview`
- bloque `Resumen de inteligencia observable` en tender detail
- deep links a los slices aislados ya disponibles

Estado despues de la estabilizacion de drill-downs:

- `integrated_and_live`
  - `award_price_benchmark_lab_v1`
  - `import_cost_estimator_v1`
  - `pricing_intelligence_lab_v1`
- `integrated_with_live_minimum`
  - `risk_radar_web_v2`
  - `competitor_concentration_lab_v1`
- `integrated_but_demo_shell`
  - ninguno de los drill-downs actualmente enlazados desde `product-v2`

## H. Cierre de etapa: validacion UX y decision de absorcion

Despues de la validacion UX focalizada del overview, la clasificacion operativa queda asi:

- `already_well_integrated`
  - `pricing_intelligence_lab_v1`
- `absorb_more_into_product_v2`
  - `risk_radar_web_v2`
- `keep_as_drilldown`
  - `award_price_benchmark_lab_v1`
  - `import_cost_estimator_v1`
  - `competitor_concentration_lab_v1`

Con esto, la etapa de integracion prudente de slices dentro de `product-v2` puede considerarse practicamente cerrada. Lo pendiente ya no es abrir nuevas capacidades, sino:

- validar UX/manual con uso real y feedback corto
- decidir si `risk_radar_web_v2` merece una absorcion adicional dentro del detail principal
- sostener benchmark, import y concentracion como drill-downs estables mientras sigan aportando mas como profundidad que como resumen

Despues del ajuste chico de cierre en `product-v2`, la decision queda cerrada asi:

- `risk_radar_web_v2` permanece como drill-down estable de trazabilidad
- `product-v2` absorbe de forma compacta solo las dos señales que demostraron valor inmediato:
  - `plazo_corto`
  - `cobertura documental incompleta` o `sin cobertura documental`

Con esto, la etapa puede considerarse practicamente cerrada a nivel de producto y UX principal. Lo siguiente deja de ser construccion y pasa a ser validacion de uso real y priorizacion de mejoras menores.

## I. Cierre operativo de etapa

Despues de la validacion corta sobre tenders reales, la conclusion queda asi:

- `ready_for_internal_demo`

La etapa pasa a mantenimiento menor. El backlog no bloqueante queda priorizado asi:

- `P1`
  - copy mas claro cuando benchmark/import/pricing quedan `insufficient`
  - empty state mas explicito para concentracion sin universo comparable
  - fallback mas humano para organismo sin dato
- `P2`
  - reducir warnings duplicados entre overview y drill-downs
  - mejorar retorno contextual desde drill-downs al detail principal
  - refinar labels de coverage para lectura mas rapida
- `P3`
  - ampliar cobertura comparable e import context en mas tenders
  - reevaluar micro-absorciones solo si el uso real las justifica

Queda explicitamente fuera de esta etapa:

- identidad v3.1
- `graph-v1`
- backfill o apply adicional
- nuevas capacidades grandes
- rediseño visual amplio
## J. Nucleo reusable de inteligencia observable

Con la vertical licitaciones ya estable para demo interna, el milestone siguiente formaliza un nucleo reusable extraido desde esa vertical sin romper compatibilidad.

### Core reusable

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
  - dedupe comun
  - builders de coverage / warnings / disclaimers / actions / deep links
  - builders de signals y evidence references
  - builder final del overview reusable

## K. Reconstruccion pragmatica del shell comercial en integration/codex-0c8d-merge

Sobre la branch de integracion se detecto una brecha de runtime: `product-v2` y `supplier-v2` estaban montados, pero el shell comercial esperado no estaba realmente servido.

Milestone cerrado en esta branch:

- landing real en `/`
- `/access`
- `/account`
- `/pricing`
- `/help`
- `favicon.ico`
- continuidad visible shell -> `product-v2` -> `supplier-v2`
- branding visible a `PliegoClaro`

Esto deja la branch con una capa comercial minima usable y honesta para piloto, sin fingir auth externa ni billing real.

### Licitaciones-specific

- consultas sobre `Tender`, `Document`, `ExtractedFact` y `SupplierAwardHistory`
- benchmark, pricing, import proxy y concentracion como lectura procurement-specific
- endpoints `api/v1/product/*`

### Mixed via adapter

- `ProductTenderQueryService._build_observable_intelligence_overview(...)`
  actua como adapter de la vertical licitaciones hacia el nucleo
- `ProductTenderQueryService._adapt_observable_actions(...)`
- `ProductTenderQueryService._adapt_observable_deep_links(...)`

### Resultado

- el overview compuesto de licitaciones ya no depende solo de contratos implicitos dentro de `product.py`
- la vertical actual sigue funcionando como vertical donante
- queda preparada una base reusable para futuras verticales con summaries coverage-aware, warnings/disclaimers consistentes, signals trazables y deep links de inteligencia observable

## K. Validacion del nucleo con segundo adapter read-only

Para probar que el nucleo no quede demasiado pegado a licitaciones, se valida un segundo adapter read-only sobre contexto institucional TCR por organismo.

### Vertical piloto elegida

- TCR / resoluciones institucionales por organismo

### Por que

- ya existe `TcrResolution` persistido
- ya existe matching heuristico por organismo en enrichment
- obliga al nucleo a salir del flujo tender / awards / docs sin abrir una nueva surface

### Implementacion

- adapter read-only:
  - `apps/api/app/services/observable_intelligence_institutional.py`
- endpoint interno de inspeccion:
  - `GET /api/v1/internal/observable-intelligence/tcr-overview`
- wrapper reusable:
  - `ObservableIntelligenceAdapterPreview`

### Lo que valida

- el core reusable soporta coverage, warnings, disclaimers, actions, deep links, evidence references, observed signals e insight blocks con una semantica institucional distinta
- la vertical licitaciones sigue intacta y compatible

### Lo que sigue acoplado a licitaciones

- el lenguaje del overview principal en `product.py`
- la composicion publica principal sigue siendo la de la vertical donante

### Resultado

- el nucleo ya no depende solo de una semantica procurement/tender
- queda validado para futuras verticales read-only con adapters especificos

## L. Neutralizacion semantica del nucleo reusable

Con el segundo adapter ya validado, el paso siguiente baja el acoplamiento residual del nucleo a la vertical licitaciones sin reescribir contratos publicos ni abrir nuevas surfaces.

### Lo que se neutraliza en core

- helpers deterministas para:
  - labels base de coverage / confidence / severity
  - phrasing base para `strong` / `partial` / `insufficient`
  - warnings base por falta de contexto observable
  - disclaimers base read-only y complementarios
  - actions y deep links genericos de apertura de contexto / detalle
  - notas base sobre cantidad observada y ultima observacion visible
- ubicacion:
  - `apps/api/app/services/observable_intelligence_language.py`

### Lo que sigue adapter-specific

- wording procurement-specific para pricing, benchmark, import proxy, concentracion y risk summary
- wording institucional/TCR que menciona resoluciones, organismo o lectura administrativa concreta
- contratos publicos `api/v1/product/*`

### Como se aplica

- la vertical licitaciones reutiliza los helpers neutrales en el overview principal y conserva en adapter el lenguaje de negocio especifico
- el adapter institucional TCR reutiliza warnings, disclaimers, notes y summaries base neutrales, manteniendo en adapter las referencias institucionales propias

### Acoplamiento residual que queda

- el lenguaje publico principal de `product.py` sigue siendo el de la vertical donante
- los summaries mas utiles para usuario final siguen siendo vertical-specific por ahora, a proposito

### Resultado

- el nucleo reusable deja de depender del lenguaje de licitaciones incluso en summaries base, coverage y warnings genericos
- la frontera core vs adapter queda mas clara y mas facil de testear
- la compatibilidad de licitaciones y del piloto TCR se preserva

## M. Builder neutral para summaries compuestos

Con la capa de lenguaje base ya neutralizada, el siguiente paso baja el ultimo acoplamiento semantico fuerte: la frase compuesta de primer nivel que abre cada overview.

### Lo que pasa al core

- builder reusable en:
  - `apps/api/app/services/observable_intelligence_summary.py`
- responsabilidades:
  - resolver un nivel compuesto base a partir de `coverage_level` y `confidence_level`
  - agregar un sufijo neutral segun:
    - warnings visibles
    - senales observadas
    - evidencia visible
    - markers de insuficiencia

### Lo que se mantiene en adapters

- los `strong_subject`, `partial_subject` e `insufficient_subject` que sigan siendo utiles para la vertical
- summaries especificos de pricing, benchmark, import proxy, risk radar y contexto institucional

### Como se aplica

- licitaciones usa el builder neutral para el summary principal del overview, manteniendo en adapter el framing procurement-specific
- el piloto institucional TCR usa el mismo builder con subjects propios de contexto institucional

### Acoplamiento residual que queda

- el adapter publico de licitaciones sigue siendo el punto donde se decide la composicion final del overview
- el lenguaje de negocio visible para usuario final sigue siendo vertical-specific a proposito

### Resultado

- el core reusable ya no depende del dominio para coverage, warnings, labels ni summaries compuestos base
- la frontera core vs adapter queda validada con dos adapters distintos
- lo pendiente pasa a ser ergonomia y posible consolidacion adicional de helpers, no semantica estructural del nucleo

## N. Helpers neutrales para notes y insufficiency markers

Con lenguaje base y summary compuesto ya neutralizados, el ultimo cierre ergonomico del nucleo consolida notes cortas y conteo de markers para evitar pequenas decisiones repetidas en adapters.

### Lo que pasa al core

- helper reusable en:
  - `apps/api/app/services/observable_intelligence_notes.py`
- responsabilidades:
  - notes neutrales para contexto insuficiente o parcial
  - notes neutrales para evidencia visible y falta de contexto observado
  - notes neutrales para comparabilidad limitada y ausencia de senales observadas
  - conteo deterministic de insufficiency markers y partiality markers

### Lo que se mantiene en adapters

- summaries vertical-specific para pricing, benchmark, import proxy, risk radar y contexto institucional
- cualquier frase que dependa de una fuente concreta o de una semantica de negocio visible

### Como se aplica

- licitaciones reutiliza los helpers para coverage notes, import proxy insuficiente y fallback de riesgo sin senales
- TCR reutiliza los helpers para coverage notes y para el conteo de insufficiency markers

### Resultado

- el core reusable ya cubre:
  - lenguaje base
  - summary compuesto base
  - notes e insufficiency markers base
- el acoplamiento residual que queda en adapters es principalmente de negocio y no estructural
- el nucleo puede considerarse estable para congelar y documentar como base reusable

## O. Congelamiento formal del nucleo reusable

Con contratos, builders, lenguaje base, summary compuesto base y notes base ya estabilizados, el nucleo reusable queda formalmente documentado como baseline estable.

### Baseline estable

Documento principal:

- `docs/architecture/observable_intelligence_core_baseline.md`

### Que formaliza

- inventario real del core reusable
- frontera final core vs adapter
- invariantes del core
- reglas de cambio:
  - additive
  - breaking
  - vertical-only
- guia corta para crear un adapter nuevo sin contaminar el core

### Decision

- `core_baseline_frozen`

### Lo que queda fuera

- surfaces publicas
- adapters verticales
- decisiones de producto visibles
- identidad v3.1, `graph-v1`, backfill y apply

### Resultado

- la etapa de consolidacion estructural del nucleo reusable queda cerrada
- el siguiente paso ya no es extraer mas semantica del core, sino reutilizar el baseline con disciplina en una futura vertical o adapter de bajo riesgo
