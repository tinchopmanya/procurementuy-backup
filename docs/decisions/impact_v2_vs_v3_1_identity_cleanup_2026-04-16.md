# Decisión: congelar baseline auditada y adoptar v3.1 como target de identidad

Estado: adoptada

Fecha de decisión: 2026-04-16

Nota de origen:

- Este documento formaliza y adapta el contenido preparado en `C:/Users/Asus/Downloads/impact_v2_vs_v3_1_identity_cleanup_2026-04-16.md`.
- El archivo externo original se preserva tal cual y no fue borrado.

## Propósito

Dejar la documentación en un estado operativo claro:

- el estado auditado actual queda congelado como baseline de trabajo
- v3.1 queda adoptado como target de arquitectura de identidad
- la transición no reabre ni invalida lo ya validado en producto y vertical
- la ejecución queda gobernada por un roadmap puente corto, no por otro roadmap gigante

## Documentos por rol

### Baseline congelada

- [audit_procurementuy_core.md](/C:/dev/procurementuy/docs/audit_procurementuy_core.md)
- [audit_procurementuy_licitaciones.md](/C:/dev/procurementuy/docs/audit_procurementuy_licitaciones.md)

Estos dos audits son el snapshot operativo de lo efectivamente verificado en repo, runtime, rutas, endpoints y tests.

### Target adoptado

Queda adoptado como set de referencia de target:

- `roadmap_mvp_licitaciones_uruguay_2026-04-16_v3_1_identity_cleanup.md`
- `prompt_codex_mvp_licitaciones_uruguay_2026-04-16_v3_1_identity_cleanup.md`
- `changelog_v3_1_identity_cleanup.md`

Ese set define el target, especialmente para identidad canónica, manejo de identificadores, reglas del resolver y alineación de grafo.

### Ejecución de transición

- [roadmap_transition_v2_frozen_to_v3_1.md](/C:/dev/procurementuy/docs/roadmaps/roadmap_transition_v2_frozen_to_v3_1.md)

Este es el documento corto que debe gobernar la migración.

## Decisión vigente

### 1. La baseline queda congelada

El estado auditado actual queda congelado como baseline operativa.

Eso implica:

- las surfaces ya verificadas siguen siendo referencia válida
- los contratos ya verificados siguen siendo baseline de regresión
- los tests ya verificados siguen siendo parte del guardrail de no regresión
- las debilidades conocidas del audit siguen siendo realidad documentada, no excusa para reescribir la narrativa del estado actual

### 2. v3.1 queda adoptado como target de identidad

v3.1 queda adoptado como target de arquitectura de identidad, en particular:

- `entity` como raíz canónica
- `entity_identifier` como hogar de los identificadores jurisdiccionales
- `supplier_view` como proyección procurement
- comportamiento explícito del resolver
- proyección Neo4j alineada a identidad canónica más vista procurement

### 3. La migración es gradual y no destructiva

La transición desde el estado actual hacia v3.1 debe ser gradual.

No debe:

- reabrir comportamiento de producto ya validado salvo bug real
- invalidar las surfaces auditadas como si no hubieran sido probadas
- reemplazar aliases de producto que hoy funcionan por contratos canónicos que rompan ergonomía externa

### 4. Los contratos externos se preservan

Los contratos y surfaces de producto se mantienen estables durante la transición.

En la práctica:

- rutas y nombres de surface siguen estables
- los aliases de producto por RUT o equivalente se mantienen donde ya existen
- el modelo interno puede cambiar, pero la ergonomía externa del producto no se rompe

## Qué queda congelado ahora

Queda congelado salvo bug real:

- `/app/`
- `/app-v2/`
- `/product/`
- `/product-v2/`
- `/graph-v1/` como surface
- `/supplier-v2/` como surface
- contratos de producto ya auditados bajo `api/v1/product/*`
- pipeline documental y capa evidence-first
- comportamiento de supplier profile ya validado como capability de producto
- la lectura auditada de qué está `integrado`, `parcial` o `prototipo aislado`

Este congelamiento es sobre la verdad de baseline, no sobre la capacidad de migrar internamente.

## Qué cambia con v3.1

El cambio estructural se concentra en la arquitectura de identidad:

- la identidad fuerte centrada en supplier deja paso a `entity` canónica
- los identificadores jurisdiccionales pasan a `entity_identifier`
- la representación procurement-facing pasa a `supplier_view`
- la resolución por identificador debe pasar por un resolver explícito
- la proyección Neo4j debe alinearse a identidad canónica más vista procurement

Esto es una transición de backend y modelo de datos, no una justificación para rediseñar toda la surface de producto.

## Qué no se puede romper

Queda explícitamente preservado durante la transición:

- aliases de producto y contratos externos
- `product-v2`
- `supplier-v2`
- `graph-v1` a nivel de surface
- la capa documental y el enfoque evidence-first
- los audits existentes como verdad congelada de lo ya validado

## Zonas de transición

### Zona congelada

Se mantiene estable:

- surfaces auditadas
- contratos auditados
- capa documental y de evidencia
- baseline actual de regresión

### Zona de transición

Se permite reescritura interna preservando comportamiento externo:

- endpoints de supplier montados sobre aliases
- joins de supplier y awards
- proyección interna del grafo
- jobs de RUPE y DGI

### Zona nueva

Se construye explícitamente como arquitectura nueva:

- `entity`
- `entity_identifier`
- `identifier_scheme_catalog`
- `entity_identifier_conflict`
- `entity_match_review`
- `supplier_view`
- resolver y reglas de normalización

## Regla operativa

Desde este punto, el trabajo debe leerse así:

- los audits definen la baseline congelada
- el set v3.1 define el target de identidad
- el roadmap puente define el orden de ejecución

No corresponde crear otro roadmap gigante para volver a decir lo mismo.
