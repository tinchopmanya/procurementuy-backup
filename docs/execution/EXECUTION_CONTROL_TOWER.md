# Execution Control Tower

Fecha base: 2026-04-13
Fuente de verdad usada para este documento:
- estado real del repo
- `ROADMAP_STATUS.md`
- `README.md`
- `roadmap_master_uy_public_sector_core_2026-04-13_v2_consolidated.md`

## Resumen Ejecutivo

Estado real del repo:
- `procurement_uy` operativo: fuerte
- core reusable general: parcial
- testing base: estable
- separacion `operational layer` vs `product surface`: pendiente
- `workspace/auth/tenancy`: no existe
- contratos `api/v1/product/*`: no existen
- Neo4j: presente como infraestructura y health, no como proyeccion operativa real
- Redis: no existe en el stack actual

Estimacion operativa:
- vertical procurement: `85%`
- nucleo reusable: `45%`

Lectura corta:
- El repo ya sirve para operar procurement hoy.
- No conviene reiniciar nada ni rehacer milestones cerrados.
- El cuello actual no es "mas procurement"; es cerrar boundary de plataforma, contratos y orden de ejecucion.

## Estado Real Por Area

### Infraestructura y ejecucion

Cerrado:
- `docker-compose.yml` con `postgres`, `neo4j`, `minio`, `api`, `worker`
- API FastAPI servida en `http://localhost:8000`
- UI servida desde la API en `http://localhost:8000/app/`
- health checks: `/api/v1/health`, `/api/v1/health/db`, `/api/v1/health/neo4j`, `/api/v1/health/ui-version`
- Alembic operativo con 15 migraciones

Parcial:
- `minio` existe en compose pero no es el path operativo principal del slice actual
- `worker` existe como bootstrap + jobs, no como orquestador generico
- `.env.example` no cubre toda la configuracion real usada por `settings.py`

Faltante:
- `Redis`
- health endpoint de `minio`
- health endpoint de `worker`
- pinning mas estricta de imagenes auxiliares

### Backend / core

Cerrado:
- acquisition raw-first ARCE current calls
- snapshots, `raw_record`, `ingestion_run`
- tender documents
- text extraction multi-formato ya ampliada
- structured facts deterministic-first con evidencia
- scoring
- alerts
- workflow tasks
- discovery/governance lite
- queue de descarga operativa
- procurement enrichment: RUPE, DGI, BCU, TCR, awards history
- supplier evidence y tender enrichment
- linker conservador preservado

Parcial:
- download queue reusable: hoy sigue acotada a procurement
- canonical layer reusable: no separada
- entity resolution reusable: no formalizada como core
- evidence layer reusable: existe en codigo, no abstraida como package/core

Faltante:
- `workspace`, `workspace_member`, `user_preference`
- `notification_delivery`
- `saved_search`, `tender_watch`, `alert_profile`
- `document_segment`
- `ModelRouter`
- `api/v1/product/*`
- graph projection real
- hybrid search

### Frontend

Existe hoy:
- `#/inbox`
- `#/alerts`
- `#/tasks`
- `#/suppliers`
- `#/discovery`
- `#/ops`
- tender detail
- supplier detail

Estado:
- dashboard operativo: fuerte
- supplier surface operativa: util
- product surface separada: no existe
- onboarding/copy de ayuda: pobre
- UX operativa: suficiente

### Testing y validacion

Estado:
- `pytest -q` real: `80 passed`

Cobertura real existente:
- health
- ingestion
- tenders
- tender documents
- document text
- structured facts
- scoring
- alerts
- workflow tasks
- discovery
- download queue
- enrichment
- admin
- web UI
- worker bootstrap

## Gap Contra Roadmap Consolidado v2

### Cerrado o casi cerrado

- Fase 1 `Dataset Discovery & Triage`
- Fase 2 `Core de ingesta`
- Fase 3A `Operational presentation`
- gran parte del slice procurement de Fases 5, 6 y 7

### Parcial

- Fase 0 `Foundations`
  - falta ADR-006 real
  - falta Redis
  - falta boundary de tenancy
- Fase 3B `Product Surface MVP`
  - no hay surface separada
  - no hay `api/v1/product/*`
- Fase 4 `Canonical + Procurement`
  - enrichment existe
  - taxonomias y boundary reusable faltan
- Fase 5 `Documents & Evidence`
  - falta `document_segment`
- Fase 6 `Structured Extraction`
  - falta `ModelRouter`
- Fase 7 `Scores, Alerts, Workflow`
  - faltan saved searches, watches y perfiles de alerta

### Faltante

- Fase 8 `Hybrid Search + Graph`
- Fases 9-11 nuevos verticales
- Fase 12 multi-pais

### Fuera de secuencia o todavia no conviene tocar

- `P-GRAPH` real
- billing / creditos / proposal generation
- automation periferica dentro del core
- verticales nuevos

## Milestones Cerrados / Parciales / Faltantes

### Cerrados

- M1 Base operativa
- M2 Ingesta raw + documentos
- M3 Texto + facts
- M4 Score + alerts + tasks
- M5 Dashboard operativo
- M6 Discovery/governance
- M6.1 Downloader gobernado
- M6.2 Queue-driven execution
- M7 Procurement enrichment hasta M7.12

### Parciales

- M8 Boundary de plataforma
- M9 Product surface separada
- M10 Ops hardening final
- M11 Extraccion reusable de core

### Faltantes

- M12 Search/graph readiness
- M13 Workspace/auth/tenancy usable
- M14 Product contracts estables

## Lista Priorizada De Siguientes Milestones

### M8 - Boundary + Contracts

Objetivo:
- fijar la frontera `core -> product`
- definir ADR-006 operativo
- crear contratos `api/v1/product/*` sin romper la UI actual

Incluye:
- contrato para tender list/detail/filter options
- contrato para supplier profile
- decision de `workspace` y tenancy
- docs ADR/min-spec

No incluye:
- auth completa de produccion
- frontend nuevo grande

Estado: `siguiente milestone recomendado`

### M9 - Product Surface Procurement

Objetivo:
- abrir una surface de producto separada del dashboard operativo

Incluye:
- tender list
- tender detail
- filtros
- supplier profile
- copy y ayuda

Dependencia:
- `M8`

### M10 - Ops Hardening

Objetivo:
- reforzar `#/ops` y `#/discovery` sin cambiar el core funcional

Incluye:
- copy explicativo
- pulido UX
- tests UI extra
- limpieza de artefactos como `app_live.html`
- tabla de validaciones manuales vivas

Dependencia:
- ninguna dura

### M11 - Reusable Core Extraction

Objetivo:
- sacar primitives compartidas de acquisition/evidence/workflow/discovery del vertical procurement

Incluye:
- empezar a mover el lenguaje del repo de `procurement-first` a `core x vertical x pais`
- dejar puntos de extension claros

Dependencia:
- `M8`

### M12 - Search / Graph Readiness

Objetivo:
- preparar, no abrir todavia, el carril de Fase 8

Gate:
- no activar `P-GRAPH` real antes de madurez Fase 8

Dependencia:
- `M11`

## Dependencias Entre Milestones

| Milestone | Depende de | Puede arrancar ya |
|---|---|---|
| M8 Boundary + Contracts | nada duro | si |
| M9 Product Surface | M8 | no |
| M10 Ops Hardening | nada duro | si |
| M11 Reusable Core Extraction | M8 | preparacion si, codigo no |
| M12 Search / Graph Readiness | M11 | no |

## Hilos Paralelos Reales

### Hilo A - Cierre de backend/core procurement

Scope:
- boundary de servicios
- encapsulacion
- contratos estables hacia producto

Activa cuando:
- se empieza `M8`

Debe esperar:
- nada

No tocar:
- linker conservador

### Hilo B - Dashboard operativo

Scope:
- `#/ops`
- `#/discovery`
- copy operativa
- testabilidad manual

Activa cuando:
- ya

Debe esperar:
- nada

No tocar:
- contratos de producto nuevos

### Hilo C - Product surface procurement

Scope:
- surface separada del dashboard operativo
- solo via API contracts

Activa cuando:
- `M8` cierre contratos

Debe esperar:
- `M8`

### Hilo D - Demo / investor layer

Scope:
- narrativa de demo
- surface mas explicativa
- zero acceso a tablas internas

Activa cuando:
- exista surface o read-model estable

Debe esperar:
- preferible despues de `M8`

### Hilo E - Core reusable / verticalizacion futura

Scope:
- preparar abstracciones
- documentar extension points
- limpiar nombres demasiado procurement-specific

Activa cuando:
- `M8` deje clara la frontera

Debe esperar:
- `M8`

## Que NO Conviene Tocar Todavia

- no reiniciar el proyecto
- no rehacer milestones cerrados
- no tocar el linker conservador
- no abrir nuevos verticales
- no abrir `P-GRAPH` real
- no mezclar billing, creditos o proposal generation dentro del core
- no meter automation periferica en el nucleo
- no hacer que frontend de producto consuma tablas internas

## Criterio De Activacion Por Hilo

- Activar `Hilo A` cuando haya capacidad de definir contratos y tenancy.
- Activar `Hilo B` ya, porque no rompe core.
- Activar `Hilo C` solo cuando existan endpoints `product/*`.
- Activar `Hilo D` cuando haya lectura estable para demo.
- Activar `Hilo E` cuando la frontera core/product ya no sea ambigua.

## Siguiente Paso Recomendado Inmediato

Hacer `M8` y `M10` en paralelo:
- `M8`: ADR-006 + contratos `api/v1/product/*` + boundary de plataforma
- `M10`: hardening documental/UX del dashboard operativo y tabla viva de prueba

Secuencia recomendada:
1. cerrar boundary y contratos
2. abrir product surface separada
3. extraer core reusable
4. recien despues preparar search/graph
