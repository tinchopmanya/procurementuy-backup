# ROADMAP STATUS

Fecha de actualizacion: 2026-04-10

## Referencia vigente

El roadmap maestro vigente para este repo es `roadmap_master_uy_public_sector_core_2026-03-29.md`.

Este archivo de status se mantiene como vista operativa resumida y debe interpretarse alineado a esa referencia maestra.

## Estado general

Milestone 1: completado
Milestone 2A: completado
Milestone 2B: completado
Milestone 2C: completado
Milestone 3A: completado
Milestone 3B: completado
Milestone 3C: completado
Milestone 4A: completado
Milestone 4B: completado
Milestone 4C: completado
Milestone 5A: completado
Milestone 5B: completado
Milestone 5E: completado

## Milestone 1

Objetivo: bootstrap funcional y mantenible del MVP.

- [x] Estructura base del monorepo
- [x] API FastAPI con organizacion simple
- [x] Worker inicial sin complejidad innecesaria
- [x] Placeholder minimo de web
- [x] Configuracion centralizada por entorno
- [x] SQLAlchemy 2 configurado
- [x] Alembic configurado
- [x] Modelos iniciales y migracion base
- [x] Docker Compose con PostgreSQL, Neo4j, MinIO, API y worker
- [x] Endpoints de health para app, db y neo4j
- [x] Tests basicos de health
- [x] README con comandos de arranque, migraciones y pruebas

## Riesgos conocidos

- La proyeccion a Neo4j todavia no esta implementada; por ahora solo se verifica conectividad.
- No hay OCDS historico todavia.
- La extraccion estructurada sigue limitada a reglas deterministicas y a un set acotado de campos.
- El scoring actual es deterministic-first y deliberadamente simple; todavia no cubre todos los escenarios operativos.
- Las alertas actuales son una capa minima y no incluyen notificaciones externas ni workflow operativo.
- El workflow actual es una capa minima de tareas y no incorpora asignacion, SLA ni colaboracion multiusuario.
- La presentacion web actual es minima y prioriza operacion sobre refinamiento UX.
- El roadmap maestro referenciado no esta presente en este checkout; se mantuvo alineacion por instruccion del repo y estado vigente documentado.
- No existe OCR para PDFs escaneados o imagenes.
- MinIO se mantiene como infraestructura disponible, pero el source of truth sigue en PostgreSQL.

## Milestone 2A

Objetivo: acquisition/discovery corto con primera ingesta operativa raw-first desde ARCE llamados vigentes y base minima de documentos de oportunidad.

- [x] Declarar el roadmap maestro 2026-03-29 como referencia vigente
- [x] Registrar fuente inicial `arce_current_calls`
- [x] Agregar tablas minimas de `source_system`, `source_snapshot`, `ingestion_run` y `raw_record`
- [x] Implementar job `ingest_arce_current_calls`
- [x] Guardar snapshot raw reproducible con hash y metadata
- [x] Parsear y persistir una representacion minima de oportunidades en PostgreSQL
- [x] Exponer `GET /api/v1/tenders`
- [x] Cubrir parser, job y endpoint con tests reproducibles
- [x] Agregar base minima de documentos asociados a `tenders`
- [x] Implementar job `fetch_tender_documents`
- [x] Detectar y descargar pliegos y aclaraciones desde ARCE usando raw records persistidos
- [x] Persistir `source_url`, `storage_path`, `sha256`, `mime_type`, `downloaded_at` y relacion con tender
- [x] Exponer `GET /api/v1/tenders/{id}/documents`
- [x] Mantener fuera de alcance OCR, LLM, scoring y proyeccion real a Neo4j

## Milestone 2B

Objetivo: consolidar documentos como capa raw accesible y sumar la base minima de texto documental trazable sin introducir complejidad prematura.

- [x] Afinar base documental para permitir texto derivado por documento
- [x] Agregar `document_page_text` como persistencia por pagina en PostgreSQL
- [x] Implementar job `extract_document_text`
- [x] Procesar primero PDFs con texto nativo
- [x] Persistir `document_id`, `page_number`, `text_content` y `extraction_method`
- [x] Marcar status de extraccion por documento
- [x] Exponer `GET /api/v1/documents/{id}/text`
- [x] Mantener fuera de alcance OCR, parsing PDF profundo y enrichment semantico

## Milestone 2C

Objetivo: estabilizar la capa de texto documental y habilitar el primer slice de extraccion estructurada verificable sin salir del enfoque raw-first.

- [x] Afinar criterios de re-procesamiento e idempotencia de texto por documento
- [x] Agregar `extraction_run` y `extracted_fact`
- [x] Implementar extraccion estructurada deterministic-first sobre `document_page_text`
- [x] Cubrir `nro_licitacion`, `organismo`, `opening_at`, `closing_at`, `procurement_method` y `criterio_precio`
- [x] Guardar evidencia obligatoria por fact con `source_snippet`, paginas, confianza y `extractor_name`
- [x] Exponer lectura de facts por documento y por tender
- [x] Mantener fuera de alcance OCR, LLM, scoring y proyeccion real a Neo4j

## Milestone 3A

Objetivo: consolidar la extraccion estructurada verificable y ampliar cobertura sin abandonar reglas deterministicas ni evidencia trazable.

- [x] Afinar reglas y normalizacion de campos sobre formatos documentales reales
- [x] Medir cobertura y precision de facts por tipo de documento
- [x] Evaluar siguiente slice de campos estructurados sin introducir LLM u OCR
- [x] Mantener evidencia obligatoria y PostgreSQL como source of truth

## Milestone 3B

Objetivo: ampliar gradualmente la cobertura de extraccion estructurada verificable manteniendo reglas deterministicas, evidencia trazable y PostgreSQL como source of truth.

- [x] Extender el set de campos estructurados sobre documentos ARCE reales
- [x] Consolidar criterios de normalizacion y deduplicacion de facts en el extractor deterministic-first
- [x] Incorporar cobertura inicial de campos operativos de riesgo y revision
- [x] Mantener fuera de alcance OCR, LLM, scoring, embeddings y proyeccion real a Neo4j

## Milestone 3C

Objetivo: seguir ampliando cobertura verificable y mejorar observabilidad de la extraccion estructurada sin salir del enfoque deterministic-first.

- [x] Endurecer extractores y reducir false positives en facts operativos
- [x] Agregar normalizacion minima para porcentajes, plazos, fechas y garantias cuando el formato es claro
- [x] Extender `extracted_fact` incrementalmente con `fact_value_text`, `fact_value_num` y `unit`
- [x] Definir criterio simple de conflicto por confidence y pagina
- [x] Reforzar tests con fixtures mas realistas y regresiones
- [x] Mantener evidencia obligatoria y PostgreSQL como source of truth

## Milestone 4A

Objetivo: incorporar observabilidad minima y expandir cobertura verificable de facts sin abandonar el enfoque deterministic-first.

- [x] Agregar base minima de scoring deterministico y explicable por tender
- [x] Persistir `opportunity_score`, `risk_score`, buckets y razones explicables
- [x] Implementar job `score_tenders`
- [x] Usar senales ya disponibles en documentos y facts normalizados
- [x] Exponer `GET /api/v1/tenders/{id}/score`
- [x] Mantener fuera de alcance OCR, LLM, embeddings y proyeccion real a Neo4j

## Milestone 4B

Objetivo: ampliar gradualmente la utilidad del scoring explicable manteniendo simplicidad operativa y trazabilidad completa.

- [x] Agregar base minima de alertas operativas derivadas de score, facts y deadlines
- [x] Implementar job `refresh_alerts`
- [x] Persistir `alert_type`, `severity`, `message`, `payload_json` y timestamps
- [x] Exponer `GET /api/v1/alerts`
- [x] Mantener alertas totalmente explicables y PostgreSQL como source of truth

## Milestone 4C

Objetivo: consolidar la utilidad operativa de score y alertas sin introducir complejidad prematura ni salir del enfoque deterministic-first.

- [x] Agregar base minima de `workflow_task` derivada de alerts y score
- [x] Implementar job `refresh_workflow_tasks`
- [x] Exponer `GET /api/v1/tasks`
- [x] Exponer actualizacion minima de estado para tareas
- [x] Mantener fuera de alcance notificaciones externas, OCR, LLM, embeddings y proyeccion real a Neo4j

## Milestone 5A

Objetivo: implementar la base minima de presentation layer en `apps/web` para volver operable el flujo actual sin introducir complejidad prematura.

- [x] Convertir `apps/web` en una UI minima funcional
- [x] Implementar inbox de oportunidades con tenders, score visible, buckets y conteos simples de alerts/tasks
- [x] Implementar detalle de tender con datos basicos, documents, facts, score con razones, alerts y tasks
- [x] Implementar vista simple de alerts
- [x] Implementar vista simple de tasks
- [x] Conectar actualizacion minima de estado de tasks usando `PATCH /api/v1/tasks/{id}`
- [x] Mantener fuera de alcance auth compleja, multiusuario pesado, notificaciones externas y UI no respaldada por el backend actual

## Milestone 5B

Objetivo: reforzar la utilidad operativa de la presentation layer con filtros, observabilidad minima y navegacion mas efectiva sin expandir alcance tecnologico.

- [x] Incorporar filtros y busqueda operativa sobre tenders, alerts y tasks
- [x] Agregar orden minimo por deadlines y score en el inbox
- [x] Mejorar tender detail con deadlines destacados, facts operativos y score mejor presentado
- [x] Agregar estados de loading, empty y error en vistas principales
- [x] Endurecer navegacion entre inbox, tender, alerts y tasks sin agregar build tooling nuevo
- [x] Cerrar validacion manual end-to-end sobre backend levantado con esquema/migraciones alineadas
- [x] Mantener fuera de alcance notificaciones externas, OCR, LLM, embeddings y proyeccion real a Neo4j

## Milestone 5E

Objetivo: implementar un dashboard operativo explicable para entender visualmente datos, pipeline, descargas, origenes, cuellos de botella y lineage simple por tender sin introducir otra app ni depender de Neo4j.

- [x] Extender `GET /api/v1/admin/operations/summary` con KPIs y resumen de descargas
- [x] Exponer `GET /api/v1/admin/pipeline/funnel`
- [x] Exponer `GET /api/v1/admin/downloads/recent`
- [x] Exponer `GET /api/v1/admin/downloads/by-source`
- [x] Exponer `GET /api/v1/admin/downloads/by-type`
- [x] Exponer `GET /api/v1/admin/issues`
- [x] Exponer `GET /api/v1/admin/tenders/{tender_id}/lineage`
- [x] Reconvertir `#/ops` en dashboard operativo explicable con cards, funnel, descargas, origenes, tipos, archivos pesados, problemas y runs recientes
- [x] Agregar lineage simple visible en el detalle de tender
- [x] Cubrir endpoints admin nuevos/modificados con tests reproducibles
- [x] Verificar que `/app/` siga servido por la API

## Estado del milestone 5E

Implementado:

- dashboard operativo explicable en `/app/#/ops`
- cards para tenders, documents, peso total, texto, facts, score, alerts y tasks
- funnel de pipeline con cobertura y ultima actividad
- tabla de descargas recientes con estados observables desde PostgreSQL e `ingestion_runs.metadata_json`
- vista por origen y por tipo de archivo
- top de archivos mas pesados
- vista de problemas con timeouts, documentos sin texto, tenders sin facts, tenders sin score, duplicados y tipos problematicos
- lineage simple por tender visible dentro del detalle
- carga defensiva en frontend para que `Inbox` y `Ops` no caigan por una sola request fallida
- paginacion y orden client-side en `Inbox`, `Alerts`, `Tasks` y `Ops -> Descargas recientes`
- apertura de archivos guardados via `GET /api/v1/documents/{document_id}/download`
- payloads enriquecidos en tenders, alerts y tasks con mas contexto real de BD

## Correccion posterior sobre UI operativa

Causa raiz encontrada:

- `Inbox` y `Ops` hacian carga all-or-nothing con `Promise.all(...)`
- ante cualquier rechazo de `fetch` a nivel red, la pestaña completa quedaba en error generico
- no habia degradacion parcial ni advertencia por endpoint fallido

Que se corrigio:

- normalizacion de fetch usando URL absoluta del mismo origin
- manejo explicito de `NetworkError` por request
- carga parcial con advertencias visibles en UI
- render defensivo cuando faltan subsets de datos
- `Inbox` enriquecido con organismo, conteos y orden por fecha
- `Alerts` y `Tasks` enriquecidos con tender, organismo, score, documentos y resumen derivado
- `Documents` enriquecidos con tamaño, extension, dominio y `download_url`
- `Ops` enriquecido con orden/paginacion sobre descargas y links de apertura de archivo

Endpoints nuevos o ajustados:

- `GET /api/v1/tenders?limit=&offset=&order=`
- `GET /api/v1/alerts?limit=&offset=&order=`
- `GET /api/v1/tasks?limit=&offset=&order=`
- `GET /api/v1/documents/{document_id}`
- `GET /api/v1/documents/{document_id}/download`

Validacion cerrada en codigo:

- tests de tenders, alerts, tasks, documents, admin y web UI en verde
- endpoint de descarga de documento validado con contenido real de fixture PDF

Pendiente de validacion manual:

- correr la UI contra stack Docker levantado con datos vivos y revisar visualmente Inbox/Ops en navegador real

Que sigue faltando:

- validacion manual del dashboard contra una base real poblada en el entorno Docker
- capturar estados mas finos por documento individual para `unchanged`, `skipped` y `deferred` sin depender de agregados de run
- filtros operativos dentro de `#/ops` si el volumen de datos real ya lo pide

## Siguiente foco recomendado

Ejecutar una validacion manual del dashboard sobre la base real levantada en Docker y cerrar un packet corto de ajustes de microcopy, columnas y thresholds usando datos vivos.
