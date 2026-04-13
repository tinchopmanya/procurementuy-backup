# ROADMAP STATUS

Fecha de actualizacion: 2026-04-13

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
Milestone 6: completado (lite)
Milestone 6.1: completado
Milestone 6.2: completado
Milestone 7: operativo endurecido con awards history soberana inicial, supplier link conservador, acquisition de supplier evidence, extraction legacy/archive, promotion a strong facts, linker-grade hardening, tax-id extraction tabular, adjudication evidence targeting, source metadata surfacing y metadata-driven prioritization en llamados vigentes (M7.11)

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

- `Inbox` podia seguir expuesto a HTML viejo cacheado con un bootstrap que pedía `limit=200` a `/api/v1/tenders`
- el `index.html` del dashboard se seguia sirviendo via `StaticFiles`, por lo que Starlette podia responder `304 Not Modified` y dejar al navegador ejecutando una version vieja del app shell
- `Ops` cargaba endpoints que seleccionaban `Document` completos, incluyendo `content_bytes`, y en datos reales eso disparaba lecturas de mas de 1 GB
- esos endpoints de `Ops` (`/api/v1/admin/downloads/recent`, `/by-source`, `/by-type`, `/issues`) llegaban a 11-38 s y terminaban viendose como `NetworkError` en UI
- ante cualquier rechazo de `fetch` a nivel red, la pestaña completa quedaba en error generico
- no habia degradacion parcial ni advertencia por endpoint fallido

Que se corrigio:

- normalizacion de fetch usando URL absoluta del mismo origin
- manejo explicito de `NetworkError` por request
- carga parcial con advertencias visibles en UI
- render defensivo cuando faltan subsets de datos
- fix del bug de validacion en `Inbox`: el frontend pedia `limit=200` a `/api/v1/tenders` aunque el backend valida `limit <= 100`
- centralizacion del page size en constantes de frontend para evitar repetir numeros magicos y volver a exceder el maximo permitido
- app shell servido por rutas explicitas (`/app`, `/app/`, `/app/index.html`) con `HTMLResponse`, fuera del camino de `StaticFiles`
- `Cache-Control: no-store, no-cache, must-revalidate`, `Pragma: no-cache` y `Expires: 0` sobre el app shell, sin `ETag` ni `Last-Modified`
- `APP_VERSION` visible en HTML/JS y expuesto por `GET /api/v1/health/ui-version`
- optimizacion de queries de `Ops` para calcular tamanos con `length(content_bytes)` y leer solo columnas minimas en vez de blobs completos

## Milestone 6

Objetivo: implementar `M6 — Dataset Discovery & Download Governance Lite` alineado al roadmap maestro, sin ampliar scope a verticales nuevos completos y sin romper el pipeline operativo actual de `procurement_uy`.

- [x] Agregar tablas `dataset_catalog`, `dataset_resource`, `resource_priority_score`, `download_decision` y `download_run`
- [x] Reutilizar `SourceSystem` e `IngestionRun` como base compartida
- [x] Sembrar catalogo inicial para ARCE llamados vigentes, ARCE historico/OCDS, RUPE, BCU, TCR, MSP y MGAP
- [x] Implementar jobs `discover_resources`, `probe_resources`, `score_resources` y `decide_download`
- [x] Persistir metadata liviana por recurso: formato, tamaño, `etag`, `last-modified`, disponibilidad y errores de probe cuando aplica
- [x] Implementar scoring deterministico y explicable con ejes `vertical_relevance`, `source_quality`, `freshness`, `joinability`, `structural_richness`, `size_efficiency`
- [x] Implementar decisiones `download_now`, `priorizable_large`, `sample_only`, `hold_metadata`, `skip`
- [x] Exponer `GET /api/v1/discovery/catalog`
- [x] Exponer `GET /api/v1/discovery/catalog/{id}`
- [x] Exponer `POST /api/v1/discovery/score/recalculate`
- [x] Exponer `GET /api/v1/downloads/queue`
- [x] Exponer `GET /api/v1/downloads/history`
- [x] Exponer `GET /api/v1/downloads/rejected`
- [x] Exponer `GET /api/v1/ingestion/sources`
- [x] Agregar pestaña `#/discovery` dentro de `/app/`
- [x] Validar migracion, seed, jobs y endpoints sobre PostgreSQL real

## Estado del milestone 6

Implementado:

- catalogo lite preparado para enfoque `core x vertical x pais`
- foco operativo actual mantenido en `procurement_uy`
- triage explicito antes de descargar
- thresholds configurables para descarga inmediata, archivos grandes y sample only
- evidencias reales de decision:
  - `uy.procurement.arce.current_calls.report` clasificado `download_now`
  - `uy.finance.bcu.series.portal` clasificado `priorizable_large` usando `format_hint=zip` y `declared_size_mb=320`
  - varios catalogos HTML clasificados `hold_metadata`
- history persistida de decisiones en `download_run`
- UI reutilizada sin abrir otra app

Lite / parcial a proposito:

- no se reescribio `fetch_tender_documents`
- en M6 la gobernanza todavia no consumia la cola como fuente soberana; eso queda cubierto en M6.2
- fuera de `procurement_uy`, el catalogo es semilla de discovery y no vertical implementado
- probing deliberadamente liviano; no incorpora crawling profundo, auth compleja ni muestreo binario real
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
- test de frontend sobre `/app/` validando que los bootstrap fetch de `Inbox` y `Ops` mantengan `limit <= 100`
- test del HTML servido validando `Cache-Control: no-store, no-cache, must-revalidate`, `Pragma` y `Expires`
- test del app shell validando que ignora `If-None-Match` y `If-Modified-Since` y sigue respondiendo `200`
- test del endpoint `GET /api/v1/health/ui-version`
- test de admin validando que `Ops` no vuelva a seleccionar `documents.content_bytes` completos en scans agregados

Pendiente de validacion manual:

- correr la UI contra stack Docker levantado con datos vivos y revisar visualmente Inbox/Ops en navegador real

Que sigue faltando:

- validacion manual del dashboard contra una base real poblada en el entorno Docker
- capturar estados mas finos por documento individual para `unchanged`, `skipped` y `deferred` sin depender de agregados de run
- filtros operativos dentro de `#/ops` si el volumen de datos real ya lo pide

## Milestone 6.1

Objetivo: integrar governance con el downloader operativo real de `procurement_uy` sin reescribir todo el pipeline documental.

- [x] Hacer que `fetch_tender_documents` consulte governance por documento antes de descargar
- [x] Respetar decisiones `download_now`, `priorizable_large`, `sample_only`, `hold_metadata`, `skip`
- [x] Agregar override razonable para documentos operativos de procurement chicos (`pdf`, `doc`, `docx`, `xls`, `xlsx`, `odt`, `ods`, `rtf`) para no bloquear el vertical actual
- [x] Persistir ejecucion real por documento en `download_run`
- [x] Enriquecer `ingestion_runs.metadata_json` con estados operativos gobernados
- [x] Exponer esos estados en `Ops` por API y UI
- [x] Validar sobre stack Docker reconstruido y con corrida controlada del downloader

## Estado del milestone 6.1

Implementado:

- `fetch_tender_documents` ya no baja ciegamente todo lo detectado
- los documentos de procurement pasan por `ensure_procurement_document_governance(...)`
- `.zip` grandes quedan `priorizable_large` y se registran como `deferred_large_file`
- recursos `hold_metadata` o `skip` quedan visibles como `blocked_by_policy`
- `sample_only` queda explicitado y no bloquea el job completo
- `timeout` y `failed` quedan separados de `blocked_by_policy`
- `Ops` agrega contadores para `timeout_documents`, `deferred_large_file_documents`, `blocked_by_policy_documents`, `sample_only_documents`
- `Ops` agrega lista `governed_documents` en `/api/v1/admin/issues`
- `#/ops` muestra ahora documentos gobernados por policy

Validacion cerrada:

- tests focalizados de downloader + policy, admin y UI en verde
- `18 passed` en `tests/test_tender_documents.py`, `tests/test_admin.py`, `tests/test_web_ui.py`
- reconstruccion real del stack con `docker compose up -d --build api worker`
- `/app/` actualizado con `APP_VERSION=2026-04-11-m6.1-governance-1`
- `/api/v1/health/ui-version` actualizado
- corrida controlada del downloader sobre DB aislada con evidencia de:
  - `download_now`
  - `deferred_large_file`
  - `blocked_by_policy`

Todavia no soberano del todo:

- M6.1 seguia dejando la ejecucion principal dentro de `fetch_tender_documents`; eso queda cerrado como camino recomendado en M6.2
- no hay todavia job dedicado para reintentar o priorizar diferidos grandes desde queue
- `sample_only` queda registrado, pero la muestra binaria real sigue pendiente

## Milestone 6.2

Objetivo: implementar `M6.2 — Queue-driven download execution` para que `download_decision` actue como cola operativa real sin romper el pipeline actual de `procurement_uy`.

- [x] Convertir `download_decision` en cola operativa con estado explicito
- [x] Usar `download_run` como intento ejecutable real con `status` normalizado y `result_status` detallado
- [x] Implementar claiming atomico simple para evitar doble ejecucion
- [x] Agregar job `execute_download_queue`
- [x] Exponer `GET /api/v1/downloads/runs`
- [x] Exponer `POST /api/v1/downloads/queue/execute`
- [x] Exponer `POST /api/v1/downloads/{decision_id}/retry`
- [x] Exponer `POST /api/v1/downloads/{decision_id}/override`
- [x] Extender `#/discovery` con visibilidad de pendientes, activos, completados, fallidos, bloqueados y diferidos
- [x] Mantener `fetch_tender_documents` como camino legado/transicional sin romper compatibilidad
- [x] Validar cola + worker + estados sobre DB controlada y tests de integracion

## Estado del milestone 6.2

Implementado:

- `download_decision` ahora guarda `queue_status`, `queue_status_updated_at`, `execution_fingerprint`, `claimed_at`, `claimed_by`, `last_run_id`, `last_run_at` y `last_run_status`
- `download_run` ahora guarda `decision_id`, `status`, `result_status` y `worker_name`
- `execute_download_queue` reclama solo decisiones elegibles `download_now` y las corre como descargas reales de `procurement_uy`
- el claim es optimista/atomico por `UPDATE ... WHERE queue_status IN (...)`, suficiente para este stage sin meter microservicios ni orquestacion pesada
- `retry` devuelve una decision terminal a `pending`
- `override` permite cambiar decision y re-sincronizar la cola
- `#/discovery` ya no muestra solo triage; ahora muestra cola operativa y runs reales

Validacion cerrada:

- tests focalizados en verde: `19 passed`
- evidencia automatizada de `pending -> running -> completed`
- evidencia automatizada de que el segundo run no reclama un item ya completado
- evidencia automatizada de rerun seguro: `retry` seguido de resultado `unchanged`
- entrypoint del worker validado con `python -m worker.jobs.execute_download_queue --help`

Hotfix UI 2026-04-12:

- causa raiz del bug en `#/discovery`: backticks crudos en texto HTML dentro de un template literal JS en `apps/web/index.html`
- sintoma observado: `Uncaught SyntaxError: unexpected token: identifier app:1585:83`
- fix aplicado: reemplazo por `<code>...</code>` y barrido de otros casos equivalentes en la misma vista
- cobertura agregada: test de regresion sobre `/app/` para impedir que reaparezcan cadenas como `` `download_decision` `` dentro del app shell

Transicion honesta:

- camino recomendado nuevo: `execute_download_queue`
- camino legado/transicional que sigue funcionando: `fetch_tender_documents`
- el worker de cola hoy soporta el dataset operativo `uy.procurement.arce.documents`; otros recursos siguen visibles en governance pero no se ejecutan aun desde este worker

Falta todavia:

- mover mas caminos documentales al worker de cola hasta dejar el downloader legado fuera del camino recomendado
- priorizacion real para `priorizable_large`
- muestra binaria real para `sample_only`
- validacion manual sobre stack Docker / base viva del entorno

## Milestone 7

Objetivo: implementar `M7 - Procurement enrichment real` para subir el valor operativo de `procurement_uy` con RUPE, DGI, BCU, TCR y supplier view sin abrir nuevos verticales.

- [x] Agregar persistencia minima para `suppliers`, `dgi_certificate_checks`, `fx_rates` y `tcr_resolutions`
- [x] Agregar migracion `20260412_0013_procurement_enrichment_real`
- [x] Implementar jobs `sync_rupe_snapshot`, `sync_dgi_certificate_status`, `sync_bcu_fx_rates` y `sync_tcr_resolutions`
- [x] Exponer `GET /api/v1/suppliers`
- [x] Exponer `GET /api/v1/suppliers/{tax_id}`
- [x] Exponer `GET /api/v1/suppliers/{tax_id}/awards`
- [x] Exponer `GET /api/v1/tenders/{id}/enrichment`
- [x] Exponer endpoints admin para sync manual
- [x] Agregar supplier view dentro de `/app/` con `#/suppliers`
- [x] Enriquecer tender detail con supplier context, monto normalizado y senales TCR
- [x] Validar servicios y endpoints con tests controlados
- [x] Validar migracion real y syncs puntuales sobre PostgreSQL vivo

## Estado del milestone 7

Implementado y util:

- RUPE:
  - `suppliers` se llena por `tax_id` desde snapshot vigente
  - quedan guardados `name`, `normalized_name`, `rupe_status`, domicilio, localidad, departamento y metadata de snapshot
  - `GET /api/v1/suppliers/{tax_id}` muestra evidencia RUPE
  - el backfill completo ya corrio sobre Docker con la imagen actual
- DGI:
  - existe cache/auditoria real en `dgi_certificate_checks`
  - el sistema no repite consultas frescas innecesariamente
  - el resultado real observado hoy contra el endpoint oficial queda persistido aunque sea fault y se expone como estado degradado explicito
- BCU:
  - `fx_rates` queda poblado por fecha y moneda desde el portal oficial
  - la conversion a `amount_uyu` ya se expone cuando el tender tiene `amount_reference` estructurado y existe cotizacion para esa fecha
  - el sync deja trazado si tuvo que usar transporte degradado
- TCR:
  - `tcr_resolutions` indexa resoluciones y PDFs oficiales
  - el matching actual es heuristico por organismo y queda mostrado como senal contextual, no como evidencia concluyente
- Supplier view:
  - lista y detalle de supplier ya disponibles por API y UI
  - muestra identidad base, RUPE, DGI, actividad asociada y evidencia disponible
- Awards history soberana:
  - `supplier_award_history` persiste adjudicaciones desde el dataset oficial CKAN `arce-datos-historicos-de-compras`
  - `sync_arce_awards_history` ya corre sobre Docker vivo y procesa ZIPs OCDS historicos de ARCE
  - `GET /api/v1/suppliers/{tax_id}/awards` ahora usa historia soberana como fuente primaria y devuelve por defecto los 100 awards mas recientes
  - `GET /api/v1/suppliers/{tax_id}` ya refleja `award_count`, `historical_amount_uyu`, `frequent_organizations` y `last_activity_at` con datos historicos reales cuando existen
  - `GET /api/v1/tenders/{id}/enrichment` expone stats historicas del supplier cuando el tender actual tiene `supplier_tax_id` extraido
- Supplier link en tenders vigentes:
  - `GET /api/v1/tenders/{id}/enrichment` ahora intenta resolver supplier con base explicable y conservadora
  - el payload de cada supplier agrega `link_basis`, `link_confidence`, `link_note` y `source_snippet`
  - prioridades: `fact_tax_id` -> `fact_name_exact_rupe` -> `document_text_tax_id` -> `document_text_name_exact_rupe`
  - se evita linkear nombres genericos y casos que parecen ser del comprador/organismo
- Supplier evidence acquisition en llamados vigentes:
  - `extract_document_text` ahora procesa tambien `HTML`, `TXT`, `DOCX`, `ODT`, `XLSX` y `ODS`; ya no queda limitado a PDF nativo
  - la persistencia de `document_page_text` quedo idempotente por `(document_id, page_number)` para soportar reruns y solapes sin `UniqueViolation`
  - `structured_facts` amplia deteccion de `supplier_tax_id` y `supplier_name` para proveedor/adjudicatario/oferente/contratista
  - `GET /api/v1/tenders/{id}/enrichment` agrega `supplier_evidence_documents` para mostrar por documento si hubo `supplier_fact`, `supplier_terms_only`, `buyer_context_only` o `no_supplier_evidence`
  - `#/ops` incorpora KPIs `documents_with_supplier_evidence` y `tenders_with_supplier_evidence`
  - `#/discovery` muestra `supplier_evidence_candidate` y `supplier_evidence_hint` en la queue
- Legacy & archive evidence extraction:
  - `doc` y `xls` se procesan con heuristica de `printable strings`, sin OCR y sin dependencias Python pesadas
  - `zip` se abre de forma nativa y recorre adjuntos soportados embebidos
  - `rar` y `7z` se procesan via `bsdtar`/`7z` dentro del contenedor cuando esas utilidades estan disponibles
  - `document_page_text.text_content` deja prefijo `[archive entry: ...]` para trazabilidad de archivos internos
  - metodos nuevos observables: `zip_archive_embedded::...`, `rar_archive_embedded::...`, `7z_archive_embedded::...`
  - estados nuevos observables: `completed_partial`, `archive_no_supported_entries`, `archive_entries_unreadable`, `archive_tool_unavailable`

- Supplier evidence to strong facts:
  - `extract_structured_facts` ya procesa documentos `completed_partial` para capturar evidencia supplier fuerte dentro de archives parcialmente legibles
  - se agregan `award_supplier_tax_id` y `award_supplier_name` como facts trazables orientados a adjudicacion
  - tender enrichment ahora muestra por documento `strongest_supplier_fact_name`, `strongest_supplier_fact_confidence` y `strongest_supplier_fact_snippet`
  - la visibilidad nueva explica mejor por que un documento parece fuerte aunque todavia no alcance para linkear supplier
  - el matching conservador se mantiene sin nombre difuso ni relajacion buyer-side
- Linker-grade supplier facts:
  - los facts de nombre supplier pasan ahora por filtros `name-like` mas estrictos antes de persistirse o considerarse fuertes
  - se recortan candidatos por stop markers y se descartan frases contractuales genericas como `en concepto`, `forma de pago`, `cumplimiento`, `personal asignado`
  - tender enrichment agrega `strongest_supplier_fact_value`, `strongest_supplier_fact_grade` y `strongest_supplier_fact_reason`
  - `linker_grade` queda reservado para evidencia que el linker conservador podria usar sin relajar matching; `strong_candidate` deja visible evidencia fuerte pero aun no resoluble
- Linker-grade tax id extraction:
  - `structured_facts` agrega una pasada especifica para pares `nombre + RUT` en contexto de adjudicacion
  - se priorizan filas/tablas y lineas resolutivas con separadores `|`, `;`, tabs o columnas por espacios
  - cuando aparece el par, se generan `award_supplier_tax_id` y `award_supplier_name` con snippet comun y confidence alta
  - tender enrichment prioriza `award_supplier_tax_id` como strongest fact frente al nombre cuando ambos comparten evidencia
- Adjudication evidence targeting:
  - se agrego un helper compartido para clasificar documentos y entries como `adjudication_candidate`, `supplier_evidence_candidate`, `low_value_document` o `baseline`
  - discovery/governance documental ahora persiste esas banderas en metadata de `dataset_resource` / queue
  - `document_text` prioriza entries embebidas de archives usando esas heuristicas, favoreciendo resoluciones, cuadros comparativos, ofertas y archivos con `RUT`/`proveedor`
  - tender enrichment muestra por documento `adjudication_candidate`, `adjudication_hint`, `low_value_document`, `low_value_reason` y `targeting_entry_name`
  - ops agrega KPIs `documents_adjudication_candidates` y `documents_low_value`
- Source metadata & archive-entry evidence surfacing:
  - `documents.metadata_json` persiste metadata de origen del adjunto ARCE: `source_title`, `source_label`, `source_link_text`, `source_link_context`
  - `document_page_text.metadata_json` persiste metadata por entry embebida: `archive_entry_name`, `archive_entry_ext`, `archive_entry_rank`, `targeting_bucket`, `targeting_reasons`
  - `extract_document_text` deja tambien `archive_prioritized_entry_name`, `archive_prioritized_entry_bucket` y `archive_entry_summaries` a nivel documento
  - discovery/queue puede clasificar mejor adjuntos con nombre externo generico usando metadata de origen en vez de depender solo del file name
  - tender enrichment, document detail, document text API y ops exponen esa metadata estructurada sin depender solo del prefijo renderizado `[archive entry: ...]`
- Metadata-driven evidence prioritization:
  - se agrega una prioridad efectiva por documento que combina `source_title`, `source_label`, `source_link_text`, `source_link_context` y `archive_entry_summaries`
  - `extract_document_text` y `extract_structured_facts` ahora aplican esa prioridad antes del `limit`, en vez de depender solo de recencia
  - tender enrichment ordena `supplier_evidence_documents` con la misma logica para promover primero evidencia adjudicatoria o supplier-grade
  - la prioridad favorece `adjudication_candidate`, luego `supplier_evidence_candidate`, y deja atras `baseline/low_value_document` sin tocar el linker conservador

Validacion viva razonable cerrada:

- `docker compose up -d --build api worker`
- `docker compose exec -T api alembic upgrade head`
- `docker compose exec -T api alembic current -> 20260412_0014`
- `docker compose exec -T api python -m worker.jobs.sync_rupe_snapshot` real sobre fuente oficial con resultado `seen=115305`, `written=115294`
- `docker compose exec -T api python -m worker.jobs.sync_bcu_fx_rates` real sobre fuente oficial con cotizaciones persistidas para `USD` y `EUR` del `2026-04-10`
- `docker compose exec -T api python -m worker.jobs.sync_tcr_resolutions --query Ministerio --limit-per-query 1` real con resolucion `39546` persistida y PDF oficial
- `docker compose exec -T api python -m worker.jobs.sync_arce_awards_history --year 2025` real con `seen=140144`, `written=140144`
- `docker compose exec -T api python -m worker.jobs.sync_dgi_certificate_status --tax-id 216684990015 --force` real contra el endpoint oficial con fault SOAP persistido como `official_service_fault`
- `GET /api/v1/suppliers?limit=3` devolviendo suppliers RUPE reales sin actividad
- `GET /api/v1/suppliers/210231300018` devolviendo RUPE real, `award_count=1630`, `historical_amount_uyu=275624244.93` y organismos frecuentes
- `GET /api/v1/suppliers/210231300018/awards?limit=5` devolviendo adjudicaciones soberanas reales desde ARCE/OCDS historico
- `GET /api/v1/tenders?limit=3` respondiendo con enrichment compatible sin romper el pipeline vigente
- `GET /api/v1/tenders/f70d731b-66fa-4df6-9464-197b35ee1416/enrichment` respondiendo sin romper el detalle aunque hoy no tenga supplier linkeado
- validacion controlada M7.3:
  - un tender con texto `Proveedor adjudicatario: ACME SA RUT 216684990015` resuelve supplier con `link_basis=document_text_tax_id`, `link_confidence=0.86` y `historical_award_count=1`
  - un tender con texto de facturacion del comprador (`Razon Social: BANCO DE PREVISION SOCIAL`, `RUT: 213054160019`) no genera supplier link
- validacion viva M7.3:
  - sobre una muestra de 30 tenders recientes, el resolver conservador devolvio `resolved_count=0`
  - conclusion honesta: el codigo ya esta listo, pero el dataset vivo actual casi no trae evidencia documental suficiente de supplier en llamados vigentes
- validacion viva M7.4:
  - `docker compose up -d --build api worker`
  - `docker compose exec -T api python -m worker.jobs.extract_document_text --limit 300`
  - `docker compose exec -T api python -m worker.jobs.extract_structured_facts --limit 300`
  - corrida viva observada: `documents_seen=300`, `documents_extracted=215`, `pages_written=1765`, `facts_written=357`
  - `documents_with_text` subio de `148` a `363`
  - `documents_with_supplier_evidence` subio de `120` a `276`
  - `tenders_with_supplier_evidence` subio de `117` a `168`
  - la extraccion viva ya dejo `completed` en `text/html`, `docx`, `odt`, `xlsx` y `ods`
  - una validacion intermedia llego a `resolved_count=2`, pero resultaron falsos positivos buyer-side por datos de facturacion del organismo comprador
  - se endurecio la exclusion buyer-side y la muestra viva de 30 tenders recientes volvio a `resolved_count=0`, lo que mantiene la politica conservadora sin inventar supplier links
  - `GET /api/v1/tenders/arce-current-calls:1330812/enrichment` ahora muestra `buyer_context_only` en `supplier_evidence_documents` y deja `suppliers=[]`
- validacion viva M7.5:
  - stack Docker rebuild con `libarchive-tools` y `p7zip-full`
  - corrida controlada sobre 20 documentos reales `doc/xls/zip/rar/7z` pendientes
  - resultados observados:
    - `doc`: completado en archivos reales como `pliego_1327489.doc`
    - `xls`: completado en archivos reales como `aclar_llamado_1327958_213.xls`
    - `zip`: completado en archivos reales como `pliego_1327529.zip` con `35` paginas embebidas
    - `rar`: completado en archivos reales como `aclar_llamado_i488656_2.RAR` con `56` paginas embebidas
    - `7z`: `completed_partial` en `pliego_1328234.7z` con `205` paginas y `2` entry issues
  - impacto vivo despues de la corrida controlada:
    - `documents_with_text`: `363 -> 608`
    - `documents_with_supplier_evidence`: `276 -> 410`
    - `tenders_with_supplier_evidence`: `168 -> 202`
  - ejemplos vivos:
    - `GET /api/v1/tenders/arce-current-calls:1327529/enrichment` muestra `pliego_1327529.zip` con `supplier_terms_only`
    - `GET /api/v1/tenders/arce-current-calls:1328234/enrichment` muestra `pliego_1328234.7z` con `completed_partial` y evidencia supplier visible
  - en una muestra viva de `50` tenders recientes el resolver siguio en `resolved_count=0`
  - conclusion honesta: M7.5 gano mucha cobertura de evidencia, pero todavia no aparecen supplier links nuevos en recientes sin mas evidencia explicita
- validacion viva M7.6:
  - `docker compose exec -T api python -m worker.jobs.extract_structured_facts --limit 700`
  - corrida viva observada: `documents_seen=620`, `facts_written=755`
  - en la base quedaron visibles facts fuertes nuevos: `award_supplier_name=104`, `supplier_name=167`, `supplier_tax_id=13`
  - esos facts aparecen tambien sobre formatos legacy/archive ya incorporados en M7.5
  - `GET /api/v1/tenders/arce-current-calls:1328234/enrichment` expone `strongest_supplier_fact_name=award_supplier_name`, `strongest_supplier_fact_confidence=0.95` y snippet por documento
  - sobre una muestra viva de `50` tenders recientes el linker conservador siguio en `resolved_count=0`
  - conclusion honesta: M7.6 sube la calidad y visibilidad de facts candidatos, pero parte del texto clasificado como `award_supplier_name` sigue siendo contractual/generico y no alcanza todavia para supplier resolution automatica
- validacion viva M7.7:
  - `docker compose up -d --build api worker`
  - `docker compose exec -T api python -m worker.jobs.extract_structured_facts --limit 700`
  - corrida viva observada: `documents_seen=620`, `facts_written=664`
  - el hardening redujo ruido en facts fuertes ya persistidos:
    - `award_supplier_name`: `104 -> 74`
    - `supplier_name`: `167 -> 106`
  - `supplier_tax_id` se mantuvo en `13`
  - caso vivo relevante: `GET /api/v1/tenders/arce-current-calls:1328234/enrichment`
    - dejo de mostrar strongest fact generico
    - ahora queda en `supplier_terms_only` con `strongest_supplier_fact_* = null`
  - la muestra viva de `50` tenders recientes siguio en `resolved_count=0`
  - conclusion honesta: M7.7 mejora calidad linker-grade por poda de strong facts falsos, pero la evidencia realmente resoluble sigue siendo escasa en llamados recientes
- validacion M7.8:
  - tests en verde:
    - `tests/test_structured_facts.py`
    - `tests/test_enrichment.py`
    - `tests/test_document_text.py`
    - `tests/test_admin.py`
    - `tests/test_web_ui.py`
    - `tests/test_discovery.py`
    - `tests/test_tender_documents.py`
  - validacion controlada:
    - extraccion sobre una resolucion/tablas con `Proveedor adjudicatario | RUT / ACME SA | 216684990015` devuelve `award_supplier_tax_id` y `award_supplier_name` con `confidence=0.995`
    - tender enrichment controlado deja `source_fact=award_supplier_tax_id`, `strongest_supplier_fact_name=award_supplier_tax_id` y `strongest_supplier_fact_grade=linker_grade`
  - validacion viva:
    - `docker compose up -d --build api worker`
    - `docker compose exec -T api python -m worker.jobs.extract_structured_facts --limit 700`
    - corrida viva observada: `documents_seen=620`, `facts_written=565`
    - counts vivos: `award_supplier_name=74`, `supplier_name=106`, `supplier_tax_id=13`
  - `award_supplier_tax_id` no aparecio aun en la muestra viva reciente
  - la muestra viva de `50` tenders recientes siguio en `resolved_count=0`
  - conclusion honesta: M7.8 deja listo el camino linker-grade para pares nombre+RUT en tablas/resoluciones, pero el cuello sigue siendo la escasez de esa evidencia explicita en llamados vigentes recientes
- validacion M7.9:
  - tests en verde:
    - `tests/test_discovery.py`
    - `tests/test_admin.py`
    - `tests/test_enrichment.py`
    - `tests/test_document_text.py`
    - `tests/test_web_ui.py`
    - `tests/test_structured_facts.py`
    - `tests/test_tender_documents.py`
  - validacion viva sobre Docker rebuildado:
    - `docker compose up -d --build api worker`
    - `docker compose exec -T api alembic upgrade head`
    - `docker compose exec -T api alembic current` -> `20260412_0014 (head)`
    - `docker compose exec -T api python -m worker.jobs.extract_document_text --limit 120` -> `documents_seen=120`, `documents_extracted=104`, `pages_written=1365`
    - `docker compose exec -T api python -m worker.jobs.extract_structured_facts --limit 120` -> `facts_written=17`
  - evidencia viva:
    - `GET /api/v1/admin/operations/summary` ya devuelve `documents_adjudication_candidates=11` y `documents_low_value=622`
    - `GET /api/v1/tenders/arce-current-calls:1307102/enrichment` expone `targeting_entry_name` para evidencia embebida en archives
    - `GET /api/v1/tenders/arce-current-calls:1330518/enrichment` muestra documentos `adjudication_candidate` sin crear supplier links falsos
  - conclusion honesta:
    - en una muestra viva de `120` documentos recientes el targeting quedo en `100 baseline`, `17 low_value_document` y `3 supplier_evidence_candidate`
    - la mejora principal de M7.9 es seleccionar y explicar mejor que documentos/entries merecen prioridad; no cambia el matching ni inventa evidencia de adjudicacion explicita donde los llamados recientes no la traen
- validacion M7.10:
  - tests en verde:
    - `tests/test_discovery.py`
    - `tests/test_admin.py`
    - `tests/test_document_text.py`
    - `tests/test_enrichment.py`
    - `tests/test_structured_facts.py`
    - `tests/test_web_ui.py`
    - `tests/test_tender_documents.py`
  - validacion viva sobre Docker rebuildado:
    - `docker compose up -d --build api worker`
    - `docker compose exec -T api alembic heads` -> `20260413_0015 (head)`
    - `docker compose exec -T api alembic upgrade head`
    - `docker compose exec -T api python -m worker.jobs.fetch_tender_documents --limit 20` -> `tenders_seen=20`, `documents_detected=31`, `documents_written=0`
    - `docker compose exec -T api python -m worker.jobs.extract_document_text --limit 80` -> `documents_seen=80`, `documents_extracted=76`, `pages_written=762`
  - evidencia viva:
    - `GET /api/v1/admin/operations/summary` devuelve `documents_adjudication_candidates=11`, `documents_with_archive_entry_metadata=8`, `documents_low_value=622`
    - `GET /api/v1/documents/2c8a233d-0821-4773-8c5f-614cd3982fa8` devuelve `metadata_json` con `source_title=Pliego principal`, `source_label=Pliego principal`, `source_link_text=pedido_1330774.odt`, `source_link_context=xml:compra/nombre_pliego`
    - `GET /api/v1/documents/50aef5ab-fe03-4131-96f4-80aeddf74726/text` devuelve metadata estructurada por pagina para archive entries, incluyendo `archive_entry_name`, `archive_entry_rank` y `targeting_bucket=supplier_evidence_candidate`
    - `GET /api/v1/tenders/arce-current-calls:1307102/enrichment` ya muestra `source_title`, `targeting_entry_name`, `targeting_entry_bucket`, `targeting_entry_rank` y `targeting_reasons`
  - conclusion honesta:
    - M7.10 mejora selection/explainability para adjuntos con naming externo generico
    - no cambia el matching ni crea supplier links por si mismo; prepara mejor el terreno para targeting y priorizacion posteriores
- validacion M7.11:
  - tests en verde:
    - `tests/test_document_text.py`
    - `tests/test_structured_facts.py`
    - `tests/test_enrichment.py`
    - `tests/test_discovery.py`
    - `tests/test_admin.py`
    - `tests/test_web_ui.py`
    - `tests/test_tender_documents.py`
  - validacion viva sobre Docker rebuildado:
    - `docker compose up -d --build api worker`
    - `docker compose exec -T api alembic heads` -> `20260413_0015 (head)`
    - `docker compose exec -T api alembic current` -> `20260413_0015 (head)`
    - `docker compose exec -T api python -m worker.jobs.extract_document_text --limit 80` -> `documents_seen=80`, `documents_extracted=75`, `pages_written=574`
    - `docker compose exec -T api python -m worker.jobs.extract_structured_facts --limit 80` -> `documents_seen=80`, `facts_written=91`
  - comparacion viva naive vs metadata-driven:
    - top 80 de `extract_document_text` por orden viejo: `76 baseline`, `2 supplier_evidence_candidate`, `2 low_value_document`
    - top 80 con prioridad M7.11: `11 adjudication_candidate`, `20 supplier_evidence_candidate`, `49 baseline`
    - top 80 de `extract_structured_facts` por orden viejo: `49 baseline`, `19 supplier_evidence_candidate`, `11 adjudication_candidate`, `1 low_value_document`
    - top 80 con prioridad M7.11: `50 baseline`, `19 supplier_evidence_candidate`, `11 adjudication_candidate`
  - impacto honesto sobre facts linker-grade en muestra viva:
    - lote naive: `docs_with_award_supplier_tax_id=0`, `docs_with_award_pair=0`, `docs_with_linker_grade_tax_fact=1`
    - lote priorizado: `docs_with_award_supplier_tax_id=0`, `docs_with_award_pair=0`, `docs_with_linker_grade_tax_fact=1`
  - conclusion honesta:
    - M7.11 mejora claramente la seleccion del lote documental para `extract_document_text`
    - en `extract_structured_facts` la muestra viva reciente sigue limitada por la escasez de adjudicaciones con `RUT` explicito; no hubo salto observable aun en `award_supplier_tax_id`
    - el avance viene de priorizacion documental, no de matching mas laxo
- tests en verde:
  - `tests/test_enrichment.py`
  - `tests/test_document_text.py`
  - `tests/test_structured_facts.py`
  - `tests/test_tender_documents.py`
  - `tests/test_discovery.py`
  - `tests/test_web_ui.py`
  - M7.6 agrega regresiones para `award_supplier_tax_id`, `award_supplier_name`, documentos `completed_partial` y strongest fact visible en tender enrichment
  - M7.7 agrega regresiones para rechazo de `award_supplier_name` generico y para strongest fact linker-grade vs ruido contractual
  - M7.8 agrega regresiones para extraccion tabular `award_supplier_tax_id + award_supplier_name` y para prioridad de `tax_id` como strongest fact en tender enrichment
  - M7.10 agrega regresiones para persistencia de metadata de adjunto, metadata estructurada por archive entry y surfaced fields nuevos en admin/discovery/document APIs/tender enrichment
  - M7.11 agrega regresiones para aplicar prioridad efectiva antes del `limit` en `extract_document_text` y `extract_structured_facts`, y para mantener arriba la evidencia supplier mas util en tender enrichment

Parcial / honesto:

- RUPE:
  - el full backfill ya es viable, pero el endurecimiento requirio chunking defensivo por limite de parametros de Postgres y deduplicacion intra-batch por `tax_id`
  - `--limit` queda como herramienta operativa para corridas acotadas, no como requisito
  - la trazabilidad principal hoy queda en `source_snapshot`; el link fila-a-fila a `raw_records` no se materializa todavia
- DGI:
  - la integracion productiva no devuelve aun certificado usable en la validacion viva observada
  - `official_service_fault` se muestra como degradado con nota explicita; no se persiste como si fuera un certificado positivo
- BCU:
  - el slice implementado cubre cotizacion vigente y monedas operativas detectables; `UI` y `UR` quedan explicitamente sin conversion
  - el origen oficial de BCU sigue con problema de validacion TLS desde el contenedor; se usa fallback `degraded_unverified_tls` con trazabilidad en metadata
- TCR:
  - el parser/detail y matching ya son utiles pero siguen siendo una capa minima; no prometen precision perfecta
- Awards history:
  - el primer slice soberano ya existe y es util en supplier detail, pero por ahora validamos 2025 en vivo y no una carga historica completa multi-ano
  - tender enrichment depende todavia de que el pipeline actual extraiga `supplier_tax_id` del llamado/documento vigente; cuando ese fact falta, la API deja el supplier history vacio y lo muestra honestamente
- Supplier link en tenders vigentes:
  - el resolver conservador ya existe, pero en datos vivos sigue sin aparecer en la mayoria de los llamados porque los pliegos recientes suelen mencionar `proveedor/adjudicatario/RUT` en sentido generico o para datos del organismo comprador
  - no se activo matching por nombre difuso; solo exacto y unico contra RUPE
- aun con M7.8, parte de la evidencia embebida o promovida a fact fuerte sigue siendo contextual/generica y no alcanza para resolver supplier con confianza
- aun con M7.9, muchos documentos con facts fuertes siguen viniendo bajo nombres de archivo genericos (`pliego`, `aclaracion`) y el targeting solo puede mejorar explicabilidad/priorizacion cuando detecta señales internas o de entry
  - siguen quedando casos sin procesar o parciales en archives complejos, protegidos, muy grandes o con entries no soportados
- aun con M7.10, la metadata de origen y de archive entry mejora mucho la trazabilidad y la clasificacion, pero no sustituye evidencia de adjudicacion explicita cuando el adjunto reciente solo trae pliegos o circulares genericas
- aun con M7.11, la priorizacion basada en metadata mejora mucho la composicion del lote a procesar, pero no crea `award_supplier_tax_id` nuevos cuando la fuente viva reciente sigue sin traer RUT explicito de adjudicacion

Riesgos o ajustes detectados y cerrados durante la recuperacion:

- `GET /api/v1/suppliers` fallaba con `KeyError` para suppliers RUPE sin actividad asociada; se corrigio para que el listado soporte proveedores con `tender_count=0`
- la consola de RUPE no siempre reflejo bien el primer backfill vivo; se confirmo el estado real revisando PostgreSQL y la API del supplier

## Siguiente foco recomendado

Atacar ahora los lotes ya priorizados con targeting mas fino por resolucion/adjudicacion real: usar `source_link_context`, `archive_entry_summaries` y buckets efectivos para separar mejor resoluciones de prorroga/aprobacion de llamado vs adjudicaciones con identidad supplier. El siguiente salto de valor ya no es priorizar mejor en general, sino convertir esa mejor seleccion en mas `award_supplier_tax_id` reales sin relajar matching.
