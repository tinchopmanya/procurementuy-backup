# Roadmap puente: baseline v2 congelada hacia target v3.1

## A. Decisión vigente

- La baseline auditada queda congelada como referencia operativa de trabajo.
- v3.1 queda adoptado como target de arquitectura de identidad.
- La migración será gradual.
- Los contratos externos y aliases de producto se preservan durante la transición.

## B. Qué queda congelado

No reabrir esto salvo bug real:

- surfaces auditadas: `/app/`, `/app-v2/`, `/product/`, `/product-v2/`, `/graph-v1/`, `/supplier-v2/`
- contratos de producto auditados bajo `api/v1/product/*`
- pipeline documental actual, segmentos, facts y comportamiento evidence-first
- flujos de producto ya validados en los dos audits
- la clasificación de qué piezas están `integrado`, `parcial` o `prototipo aislado`

## C. Qué cambia con v3.1

La transición cambia el modelo interno de identidad:

- `entity` canónica
- `entity_identifier` para identificadores jurisdiccionales
- `supplier_view` como proyección procurement
- resolver explícito para lookup exacto y aliases
- proyección Neo4j alineada a `Entity` más `SupplierView`

El objetivo es dejar de tratar identificadores jurisdiccionales como identidad soberana del recurso.

## D. Qué NO se rompe

Lo siguiente debe seguir funcionando a nivel de surface y contrato:

- aliases de producto y contratos externos
- `product-v2`
- `supplier-v2`
- `graph-v1` como surface
- la capa documental y de evidencia
- la ergonomía actual por RUT donde ya esté expuesta

## E. Orden de transición

1. Agregar las nuevas tablas de identidad y sus seeds sin remover el comportamiento externo actual.
2. Hacer backfill de los suppliers actuales hacia `entity`, `entity_identifier` y `supplier_view`.
3. Introducir resolución por alias para los endpoints supplier-facing actuales.
4. Reescribir los jobs de RUPE y DGI para leer y refrescar sobre el nuevo modelo de identidad.
5. Rehacer la proyección del grafo para alinearla con identidad canónica y vista procurement.
6. Correr tests de regresión y checks de contrato después de cada paso.

Guardrails mínimos de transición:

- el backfill debe preservar la cobertura actual de suppliers
- los aliases deben preservar los response shapes actuales
- los jobs deben dejar de escribir identidad por atajos legacy
- el grafo debe mejorar o al menos preservar el comportamiento actual de la surface
- los tests de regresión deben cubrir contratos ya validados en la baseline

## F. Criterio de done

La transición a v3.1 se considera done cuando todo esto es cierto:

- existe identidad canónica poblada para los suppliers procurement actuales
- los aliases supplier-facing resuelven vía el nuevo modelo de identidad
- los contratos auditados de producto siguen estables
- `supplier-v2` sigue funcionando como surface real sin regresión contractual
- `graph-v1` corre sobre la proyección alineada sin romper la surface
- los jobs de RUPE y DGI operan bajo las nuevas reglas
- pasan los tests de regresión y los checks de baseline
- la migración ya no necesita identidad legacy de supplier como source of truth interno

## G. Estado de slices prudentes

Slices ya consolidados sobre la base saneada:

- `award_price_benchmark_lab_v1`
- `risk_radar_web_v2`
- `competitor_concentration_lab_v1`
- `import_cost_estimator_v1`
- `pricing_intelligence_lab_v1`

El criterio común que queda fijado para estos slices es:

- capacidad usable y aislada
- evidencia o contexto trazable
- coverage-aware
- degradación honesta a `partial` o `insufficient`
- sin claims exagerados ni motor opaco adicional

El milestone siguiente ya quedó cubierto con una integración contextual y poco invasiva dentro de `product-v2`:

- endpoint compuesto `product/intelligence-overview`
- bloque `Intelligence overview` en tender detail
- deep links a los slices/labs aislados ya disponibles

Lo que queda pendiente después de este milestone ya no es abrir otro lab aislado, sino estabilizar la experiencia principal sobre esta capa compuesta:

- validar UX/uso real de la vista integrada en `product-v2`
- decidir qué deep links deben seguir expuestos como labs y cuáles merecen absorción adicional
- cerrar el gap de live real en los slices que todavía dependen de demo shell para drill-down

Estado después de la estabilización de drill-downs:

- `integrated_and_live`
  - `award_price_benchmark_lab_v1`
  - `import_cost_estimator_v1`
  - `pricing_intelligence_lab_v1`
- `integrated_with_live_minimum`
  - `risk_radar_web_v2`
  - `competitor_concentration_lab_v1`
- `integrated_but_demo_shell`
  - ninguno de los drill-downs actualmente enlazados desde `product-v2`

Con esto, la etapa de consolidación de slices prudentes dentro de `product-v2` queda prácticamente cerrada a nivel técnico. Lo siguiente deja de ser abrir capacidades nuevas y pasa a ser consolidación de producto:

- validación UX/manual de la experiencia principal integrada
- decidir qué drill-downs se absorben más dentro de `product-v2`
- ordenar navegación y priorización de uso real sobre la experiencia principal ya unificada
