# Procurement Intelligence UY

Base operativa de procurement intelligence para Uruguay, con foco actual en volver operable y entendible el flujo end-to-end sobre llamados vigentes de ARCE.

## Estado actual

Este repo continua desde Milestone 1 completado, alineado con el roadmap maestro vigente `roadmap_master_uy_public_sector_core_2026-04-13_v2_consolidated.md`.

La base actual ya cubre un flujo operativo minimo:

- API en FastAPI
- PostgreSQL 16 como fuente principal de verdad
- ingesta raw-first desde ARCE llamados vigentes
- snapshots reproducibles con hash y metadata
- documentos asociados a tenders
- texto documental por pagina para PDF, HTML, DOCX, ODT, XLSX y ODS
- extraccion estructurada deterministic-first con evidencia
- scoring, alerts y workflow tasks explicables
- UI minima en `apps/web` servida por la API en `/app/`
- product surface inicial separada en `apps/product_web` servida por la API en `/product/`
- filtros y orden basicos para operacion diaria
- dashboard operativo explicable en `#/ops` con funnel, descargas, origenes, issues y lineage simple
- discovery/governance lite en `#/discovery` con catalogo, score, decisiones, queue y rechazados
- procurement enrichment M7 con supplier view en `#/suppliers`, detalle de tender enriquecido, RUPE real, BCU real y TCR/DGI con trazabilidad honesta
- M7.4 con acquisition de supplier evidence en llamados vigentes, panel por documento en tender detail y KPIs de evidencia en `#/ops`
- M7.5 con extraction legacy/archive para `doc`, `xls`, `zip`, `rar` y `7z` cuando el contenedor dispone de tooling de lectura
- M7.6 con promotion de supplier evidence a strong facts y visibilidad de strongest fact por documento en tender detail
- M7.7 con linker-grade supplier facts, bajando strong facts genericos y degradando evidencia no name-like a `supplier_terms_only`
- M7.8 con linker-grade tax id extraction para pares nombre+RUT en resoluciones, tablas y filas tabulares de adjudicacion
- M7.9 con adjudication evidence targeting explicable en `#/discovery`, `#/ops` y tender detail, sin relajar el linker conservador
- M7.10 con persistencia de source metadata (`source_title`, `source_label`, `source_link_text`, `source_link_context`) y archive-entry evidence surfacing estructurado en API/UI/Ops
- M7.11 con metadata-driven evidence prioritization para reordenar `extract_document_text`, `extract_structured_facts` y `supplier_evidence_documents` usando metadata de adjunto y archive entries
- M7.12 con adjudication resolution discrimination para separar adjudicacion real de prorroga/ampliacion/modificacion, aprobacion de pliego/llamado y aclaracion/circular sin tocar el linker conservador
- carga defensiva en UI para que Inbox/Ops no caigan por una sola request fallida
- paginacion y orden client-side en Inbox, Alerts, Tasks y descargas recientes de Ops
- estados de loading, empty y error en vistas principales
- M9 con surface de producto separada de la UI operacional, consumiendo solo:
  - `GET /api/v1/product/tenders`
  - `GET /api/v1/product/tenders/{id}`
  - `GET /api/v1/product/filters/options`
- P-SUP con supplier profile de producto en `/product/`, consumiendo solo:
  - `GET /api/v1/product/suppliers/{rut}/profile`
  - `supplier_summary` dentro de `GET /api/v1/product/tenders/{id}`
- P-TAX con taxonomias y faceting inicial en `/product/`, consumiendo solo:
  - `GET /api/v1/product/taxonomies/{type}/tree`
- P-ALERT con persistencia minima de producto en `/product/`, consumiendo solo:
  - `GET /api/v1/product/alerts/profiles`
  - `POST /api/v1/product/alerts/profiles`
  - `DELETE /api/v1/product/alerts/profiles/{id}`
  - `GET /api/v1/product/watches`
  - `POST /api/v1/product/watches`
  - `DELETE /api/v1/product/watches/{id}`
  - `POST /api/v1/product/alerts/preview`
- P-DOCQA-LITE con summary y Q&A documental evidence-first en `/product/`, consumiendo solo:
  - `GET /api/v1/product/documents/{id}/summary`
  - `POST /api/v1/product/documents/{id}/ask`
- P-DOCQA-RICH con retrieval y ranking documental mejorados en `/product/`, manteniendo el mismo boundary:
  - `GET /api/v1/product/documents/{id}/summary`
  - `POST /api/v1/product/documents/{id}/ask`
- P-DOCQA-STRUCTURED con segmentos y secciones documentales persistidas como base reusable:
  - `extract_document_segments`
  - `GET /api/v1/product/documents/{id}/summary`
  - `POST /api/v1/product/documents/{id}/ask`
- P-DOCQA-HYBRID-LITE con retrieval híbrido liviano sobre la capa persistida:
  - `GET /api/v1/product/documents/{id}/summary`
  - `POST /api/v1/product/documents/{id}/ask`
- P-DOCQA-SECTION-GROUNDING con grounding más estable por sección/rango sobre documentos segmentados:
  - `GET /api/v1/product/documents/{id}/summary`
  - `POST /api/v1/product/documents/{id}/ask`

Fuera de alcance por ahora:

- nuevos verticales
- OCR y LLM
- embeddings
- auth compleja o multiusuario pesado
- proyeccion real a Neo4j

La infraestructura de Neo4j y MinIO sigue presente como base del milestone anterior, pero este milestone no agrega complejidad sobre esos componentes.

## Objetivo del milestone 1 completado

Dejar una base funcional, simple y mantenible para iterar:

- API en FastAPI
- PostgreSQL 16 como fuente principal de verdad
- Neo4j 5 como proyeccion
- MinIO como almacenamiento S3-compatible
- Alembic para migraciones
- pytest para pruebas basicas
- Docker Compose para entorno local

## Estructura

```text
apps/
  api/
  worker/
  web/
libs/
  contracts/
  db/
  utils/
infra/
  docker/
scripts/
```

## Requisitos

- Docker Desktop
- Python 3.12+

## Variables de entorno

1. Copiar `.env.example` a `.env`
2. Ajustar valores si hace falta

En PowerShell:

```powershell
Copy-Item .env.example .env
```

## Levantar el stack completo

```powershell
docker compose up --build
```

Servicios principales:

- API: `http://localhost:8000`
- Web operativa: `http://localhost:8000/app/`
- Web operativa paralela UX/UI v2: `http://localhost:8000/app-v2/`
- Web de producto: `http://localhost:8000/product/`
- Web de producto paralela UX/UI v2: `http://localhost:8000/product-v2/`
- Graph visual procurement v1: `http://localhost:8000/graph-v1/`
- Swagger: `http://localhost:8000/docs`
- PostgreSQL: `localhost:5432`
- Neo4j Browser: `http://localhost:7474`
- MinIO Console: `http://localhost:9001`

## Health checks

- `GET /api/v1/health`
- `GET /api/v1/health/db`
- `GET /api/v1/health/neo4j`
- `GET /api/v1/health/ui-version`
- `GET /api/v1/tenders`
- `GET /api/v1/product/tenders`
- `GET /api/v1/product/suppliers/{rut}/profile`
- `GET /api/v1/product/taxonomies/{type}/tree`
- `GET /api/v1/product/alerts/profiles`
- `GET /api/v1/product/watches`
- `GET /api/v1/product/documents/{id}/summary`
- `POST /api/v1/product/documents/{id}/ask`
- `GET /api/v1/alerts`
- `GET /api/v1/tasks`
- `GET /api/v1/tenders/{id}/score`
- `GET /app/`
- `GET /app-v2/`
- `GET /product-v2/`
- `GET /graph-v1/`

Ejemplos:

```powershell
Invoke-RestMethod http://localhost:8000/api/v1/health
Invoke-RestMethod http://localhost:8000/api/v1/health/db
Invoke-RestMethod http://localhost:8000/api/v1/health/neo4j
Invoke-RestMethod http://localhost:8000/api/v1/tenders
Invoke-RestMethod http://localhost:8000/api/v1/product/tenders
Invoke-RestMethod http://localhost:8000/api/v1/alerts
Invoke-RestMethod http://localhost:8000/api/v1/tasks
```

## Migraciones

Con Docker:

```powershell
docker compose run --rm api alembic upgrade head
```

Si cambiaste archivos de migracion o el contenedor `api` venia corriendo con una imagen anterior, el camino mas reproducible es:

```powershell
docker compose up -d --build api
docker compose exec -T api alembic upgrade head
docker compose exec -T api alembic current
```

Eso evita quedar con una imagen vieja de `api` ejecutando una cadena de migraciones desactualizada contra PostgreSQL.

Local con virtualenv:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -e .
alembic upgrade head
```

## Tests

Local:

```powershell
pytest
```

Si ejecutas pruebas de UI que usan `fastapi.testclient` (por ejemplo `tests/test_web_ui.py` y `tests/test_product_web_ui.py`), instala extras de desarrollo:

```powershell
pip install -e ".[dev]"
```

Nota: el proyecto requiere Python 3.12+; en entornos cloud con Python menor o sin salida a internet, esas pruebas pueden quedar en `skip` o no instalar dependencias de dev.

Con Docker:

```powershell
docker compose run --rm api pytest
```


Tests directos de servicio para graph live (sin `httpx`, sin `TestClient`):

```powershell
pytest tests/test_graph_api.py -q
```

Cobertura de estos tests:

- contrato `nodes[]`, `edges[]`, `meta`
- caso base con relaciones reales de fixture
- caso sin datos (respuesta vacía consistente)
- filtros (`ocid`) y reflejo en `meta.filters`
- deduplicación de nodos/aristas
- defaults robustos ante campos faltantes (`label/status`)

Smoke tests browser/runtime para harness demo v2 (local):

Prerequisitos mínimos:

- Python 3.12+
- `pip install -e ".[dev]"`
- `pip install playwright`
- `python -m playwright install chromium`

Comando:

```powershell
pytest tests/test_v2_demo_smoke.py -q
```

Cobertura actual de smoke (sin depender del backend real):

- `/app-v2/?demo=complete`
- `/app-v2/?demo=empty`
- `/app-v2/?demo=error`
- `/app-v2/?demo=no-documents#/tender/demo-tender-001`
- `/app-v2/?demo=no-evidence#/tender/demo-tender-001`
- `/product-v2/?demo=complete`
- `/product-v2/?demo=incomplete`
- `/product-v2/?demo=partial-extraction#/tender/demo-product-001`
- `/product-v2/?demo=no-evidence#/tender/demo-product-001`
- `/product-v2/?demo=error`

Limitación cloud: en entornos sin `playwright`/browser o sin runtime Python 3.12 compatible, estos smoke tests quedan en `skip`; en local sí son reproducibles.

## Surface de producto

La surface de `/product/` sigue separada de `/app/` y consume solo contratos de producto.

Version paralela para experimentacion UX/UI sin tocar originales:

- `/app-v2/` (copia paralela del dashboard operativo)
- `/product-v2/` (copia paralela de la surface de producto)
- ambas mantienen cableado real a endpoints y dejan `ENABLE_DEMO_DATA = false` por defecto

Validacion recomendada de shells v2:

```powershell
pytest tests/test_v2_shell_static_contracts.py -q
pytest tests/test_web_ui.py tests/test_product_web_ui.py -q
```

Activar demo data manualmente (solo v2, opcional):

1. Abrir `apps/web_v2/index.html` o `apps/product_web_v2/index.html`
2. Cambiar `const ENABLE_DEMO_DATA = false;` a `true`
3. Completar `DEMO_API_RESPONSES` con payloads de prueba
4. Volver a `false` para regresar al fetch real contra endpoints productivos/locales

Notas de UX/UI v2 (iteración paralela):

- Capa de adapters/view-models v2 (reduce acoplamiento a payload crudo):
  - `apps/web_v2/adapters.js` (`window.WebV2Adapters`)
  - `apps/product_web_v2/adapters.js` (`window.ProductV2Adapters`)
  - normaliza tender list item, tender detail, documentos, evidencia, summary/answer y filtros antes de renderizar
  - misma capa se usa para datos live y para escenarios demo/harness
  - fallbacks consistentes para null/empty/missing fields y flags derivados para estados de UI

- `apps/web_v2/index.html`: priorización visual en inbox con badges de decisión (`Seguir`, `Revisar`, `Descartar`) y resumen ejecutivo más visible en detalle.
- `apps/web_v2/index.html`: persistencia de contexto por hash en inbox (`search`, `order`, `selected`) para volver al listado sin perder foco.
- `apps/web_v2/index.html`: estados UX explícitos (`loading`, `empty`, `error`, `no-documents`, `no-evidence`, `partial-extraction`) en el flujo de inbox/detalle.
- `apps/product_web_v2/index.html`: layout más sobrio/premium, mejor jerarquía visual y métricas ejecutivas en explorer y detalle.
- `apps/product_web_v2/index.html`: mejoras funcionales reales en v2:
  - sorting client-side (`score_bucket` default, `published_desc`, `deadline_asc`)
  - resaltado del tender seleccionado
  - persistencia de filtros/contexto en hash (`#/tenders?...`)
  - estados UX explícitos (`loading`, `error`, `no-documents`, `no-evidence`, `partial-extraction`)
  - evidence panel agrupado por tipo de evidencia y quick-jumps a secciones clave (`evidence`, `documents`, `items`)
- estas mejoras viven solo en v2; `/app/` y `/product/` permanecen intactos.

Harness demo/QA reproducible (opt-in, solo v2):

- default sin `demo`: fetch real activo (camino normal)
- escenarios disponibles por URL/hash:
  - `http://localhost:8000/app-v2/?demo=complete`
  - `http://localhost:8000/app-v2/?demo=incomplete`
  - `http://localhost:8000/app-v2/?demo=partial-extraction`
  - `http://localhost:8000/app-v2/?demo=no-documents`
  - `http://localhost:8000/app-v2/?demo=no-evidence`
  - `http://localhost:8000/app-v2/?demo=empty`
  - `http://localhost:8000/app-v2/?demo=error`
  - `http://localhost:8000/product-v2/?demo=complete`
  - `http://localhost:8000/product-v2/?demo=incomplete`
  - `http://localhost:8000/product-v2/?demo=partial-extraction`
  - `http://localhost:8000/product-v2/?demo=no-documents`
  - `http://localhost:8000/product-v2/?demo=no-evidence`
  - `http://localhost:8000/product-v2/?demo=empty`
  - `http://localhost:8000/product-v2/?demo=error`

Para volver al camino real, quitar `demo` del URL/hash.

Flujos hoy visibles:

- `#/tenders`
- `#/tender/<external_id>`
- `#/supplier/<rut>`
- tender dossier / decision workspace dentro de `#/tender/<external_id>`:
  - decision sugerida (`Seguir`, `Revisar`, `Descartar`)
  - cobertura documental y faltantes importantes
  - snapshot supplier/historico cuando existe
  - siguientes acciones hacia grafo, evidencia y documentos
- summary documental por documento dentro de `#/tender/<external_id>`
- pregunta simple evidence-first por documento dentro de `#/tender/<external_id>`

Faceting inicial disponible:

- `procurement_type` desde taxonomia de producto util hoy
- `org_hierarchy` como nodos flat por organismo mientras no exista jerarquia completa inciso/UE
- `sice` visible como carril futuro, devolviendo estructura consistente aunque todavia no tenga nodos

Persistencia minima disponible:

- guardar el filtro actual como `saved search` + `alert profile`
- previsualizar match count actual
- crear y quitar `watch` por tender
- listar perfiles y watches del workspace actual

Q&A documental disponible:

- abrir summary documental desde el detalle de tender
- hacer una pregunta simple por documento
- ver respuesta con snippets y paginas trazables
- ver ranking, score, source, seccion y ventana de grounding cuando el backend lo puede detectar
- reutilizar segmentos/secciones persistidos cuando el reproceso documental ya corrio
- priorizar segmentos persistidos y facts antes de caer a fallback por pagina
- agrupar evidencia por seccion/rango cuando existe soporte cercano
- degradacion honesta cuando no hay evidencia suficiente

Regla de boundary:

- `/product/` no usa `/api/v1/tenders`
- `/product/` no usa `/api/v1/suppliers/*`
- cualquier dato nuevo para producto debe entrar por `api/v1/product/*`

## Ingesta ARCE current calls

Aplicar migraciones:

```powershell
alembic upgrade head
```

Ejecutar la ingesta operativa minima:

```powershell
ingest_arce_current_calls --start-date 2026-03-29 --end-date 2026-04-07
```

Alternativa equivalente:

```powershell
python -m worker.jobs.ingest_arce_current_calls --start-date 2026-03-29 --end-date 2026-04-07
```

El job consulta la interfaz XML oficial de ARCE para llamados vigentes, guarda el snapshot raw completo en PostgreSQL con hash SHA-256 y genera `raw_records` por oportunidad antes de actualizar la representacion minima en `tenders`.

## Descarga de documentos ARCE

Comando real del job:

```powershell
docker compose exec -T api fetch_tender_documents
```

Alternativas equivalentes:

```powershell
docker compose exec -T api python -m worker.jobs.fetch_tender_documents
docker compose exec -T api fetch_tender_documents --limit 20
```

Como observar progreso:

```powershell
docker compose exec -T api fetch_tender_documents --limit 20
docker logs -f procurementuy-api
docker exec procurementuy-postgres psql -U procurement -d procurement_uy -c "select status, records_seen, records_written, metadata_json->>'documents_detected' as documents_detected, metadata_json->>'documents_failed' as documents_failed from ingestion_runs ir join source_systems ss on ss.id = ir.source_system_id where ss.code = 'arce_tender_documents' order by started_at desc limit 5;"
```

El job deja logs por tender y por URL de documento, emite progreso periodico y registra en `ingestion_runs.metadata_json.failed_documents` los errores por documento para poder rastrear URLs puntuales sin bloquear la corrida completa.

## M6 Lite: Dataset Discovery & Download Governance

Esta iteracion implementa una version lite de la Fase 1 del roadmap maestro para pasar de "descargar y luego ver" a "catalogar, puntuar, decidir y luego descargar", sin abrir nuevos verticales completos ni romper `procurement_uy`.

Que se agrego:

- tablas nuevas: `dataset_catalog`, `dataset_resource`, `resource_priority_score`, `download_decision`, `download_run`
- seed inicial de catalogo para `ARCE current calls`, `ARCE historico/OCDS`, `RUPE`, `BCU`, `TCR`, `MSP` y `MGAP`
- jobs `discover_resources`, `probe_resources`, `score_resources` y `decide_download`
- reglas de decision `download_now`, `priorizable_large`, `sample_only`, `hold_metadata`, `skip`
- thresholds configurables por entorno:
  - `DISCOVERY_IMMEDIATE_DOWNLOAD_MAX_MB`
  - `DISCOVERY_LARGE_FILE_THRESHOLD_MB`
  - `DISCOVERY_SAMPLE_ONLY_THRESHOLD_MB`
- API de discovery/governance y pestaña nueva `#/discovery` dentro de `/app/`

Comandos principales:

```powershell
discover_resources
probe_resources --limit 7
score_resources
decide_download
```

Alternativa equivalente:

```powershell
python -m worker.jobs.discover_resources
python -m worker.jobs.probe_resources --limit 7
python -m worker.jobs.score_resources
python -m worker.jobs.decide_download
```

Endpoints nuevos:

```powershell
Invoke-RestMethod http://localhost:8000/api/v1/discovery/catalog
Invoke-RestMethod http://localhost:8000/api/v1/discovery/catalog/{id}
Invoke-RestMethod -Method Post http://localhost:8000/api/v1/discovery/score/recalculate
Invoke-RestMethod http://localhost:8000/api/v1/downloads/queue
Invoke-RestMethod http://localhost:8000/api/v1/downloads/history
Invoke-RestMethod http://localhost:8000/api/v1/downloads/runs
Invoke-RestMethod http://localhost:8000/api/v1/downloads/rejected
Invoke-RestMethod http://localhost:8000/api/v1/ingestion/sources
```

Que parte de Fase 1 queda implementada:

- catalogo inicial de datasets y recursos
- probing liviano de metadata (`content-type`, `content-length`, `etag`, `last-modified` cuando existe)
- scoring deterministic-first y explicable
- decision explicita antes de descargar
- visualizacion operativa de governance dentro del dashboard existente

Que queda lite/parcial:

- en M6 esta capa todavia no ejecutaba la cola como fuente primaria; eso queda cerrado en M6.2
- la semilla fuera de `procurement_uy` es catalogo/triage, no vertical implementado
- no se incorporo IA soberana ni Neo4j como dependencia central para discovery
- el probing sigue siendo deliberadamente liviano y no resuelve auth, crawling profundo ni muestreo binario real

## M6.1: Governance-aware downloader integration

Esta iteracion cierra el primer loop real entre discovery/governance y el downloader operativo de `procurement_uy`, sin reescribir `fetch_tender_documents` ni abrir otro frontend.

Que cambia de forma efectiva:

- `fetch_tender_documents` ahora consulta governance por documento antes de bajar el binario
- los documentos chicos y operativos de procurement (`pdf`, `doc`, `docx`, `xls`, `xlsx`, `odt`, `ods`, `rtf`) pueden quedar `download_now`
- `.zip`, `.7z` y archivos grandes respetan politica explicita antes de descargar
- cada decision ejecutada queda trazada en `download_run`
- cada corrida deja estados operativos enriquecidos en `ingestion_runs.metadata_json`

Politicas efectivamente respetadas por el downloader:

- `download_now`
- `priorizable_large`
- `sample_only`
- `hold_metadata`
- `skip`

Estados operativos visibles:

- `downloaded`
- `unchanged`
- `failed`
- `timeout`
- `deferred_large_file`
- `blocked_by_policy`
- `sample_only`
- `skipped`

Que ve Ops/UI a partir de M6.1:

- contadores nuevos en `GET /api/v1/admin/operations/summary` para `timeout_documents`, `deferred_large_file_documents`, `blocked_by_policy_documents`, `sample_only_documents`
- `GET /api/v1/admin/downloads/recent` muestra estados gobernados cuando existen en los runs nuevos
- `GET /api/v1/admin/issues` agrega `governed_documents`
- `#/ops` muestra "Gobernados por policy" y resume diferidos, bloqueados, sample-only y timeouts

Validacion real cerrada para M6.1:

- reconstruccion del stack Docker con `docker compose up -d --build api worker`
- `/app/` servido por el contenedor actualizado con `window.__APP_VERSION__ = "2026-04-13-m7.11-prioritization-1";`
- `/api/v1/health/ui-version` devuelve `2026-04-13-m7.11-prioritization-1`
- corrida controlada del downloader sobre DB aislada con evidencia de:
  - un documento `download_now`
  - un documento `priorizable_large` -> `deferred_large_file`
  - un documento `hold_metadata` -> `blocked_by_policy`

Que sigue faltando para considerarlo fully operational:

- terminar de migrar el camino operativo para que toda descarga nueva entre por `execute_download_queue` y dejar `fetch_tender_documents` solo como transicion/compatibilidad
- agregar priorizacion/reintento operativo de grandes diferidos desde la misma UI o desde jobs dedicados
- definir politica soberana de muestra real para `sample_only`

## M6.2: Queue-driven download execution

Esta iteracion vuelve soberana la cola de governance sin rehacer todo el downloader: `download_decision` pasa a actuar como cola operativa real y `download_run` pasa a representar intentos concretos con claim, lifecycle y resultado.

Que cambia de forma efectiva:

- `download_decision` ahora guarda estado operativo de cola: `pending`, `running`, `completed`, `failed`, `partial`, `blocked`, `deferred`
- `download_decision` mantiene `execution_fingerprint`, `claimed_at`, `claimed_by`, `last_run_id`, `last_run_at` y `last_run_status`
- `download_run` ahora registra intentos reales con `status` normalizado, `result_status` detallado y `decision_id`
- nuevo job recomendado: `execute_download_queue`
- claiming simple y robusto por update atomico sobre decisiones elegibles para evitar doble ejecucion
- retry y override minimos por API sin abrir auth compleja ni otro frontend
- `#/discovery` ahora muestra cola pendiente, activos, completados, fallidos, bloqueados, diferidos y pending large files

Camino recomendado vs transicional:

- recomendado para descargas gobernadas nuevas de `procurement_uy`: `execute_download_queue`
- transicional y todavia soportado: `fetch_tender_documents`, que sigue consultando governance inline para no romper el pipeline actual

Comandos principales:

```powershell
execute_download_queue --limit 10
python -m worker.jobs.execute_download_queue --limit 10 --worker-name procurement-queue-1
```

Inspeccion operativa:

```powershell
Invoke-RestMethod http://localhost:8000/api/v1/downloads/queue
Invoke-RestMethod http://localhost:8000/api/v1/downloads/runs
Invoke-RestMethod http://localhost:8000/api/v1/downloads/history
Invoke-RestMethod -Method Post "http://localhost:8000/api/v1/downloads/queue/execute?limit=10"
Invoke-RestMethod -Method Post "http://localhost:8000/api/v1/downloads/{decision_id}/retry"
Invoke-RestMethod -Method Post "http://localhost:8000/api/v1/downloads/{decision_id}/override?decision=hold_metadata&reason=manual_hold"
```

Que resuelve M6.2:

- listar pendientes reales desde `download_decision`
- reclamar trabajo elegible (`download_now`) sin doble claim
- persistir `download_run` real en `running` y luego en estado terminal claro
- soportar reruns seguros con `retry`
- mantener visibilidad en API/UI sin abrir otro frontend

Validacion cerrada para M6.2:

- tests focalizados de queue, discovery, downloader legado y UI en verde
- `19 passed` en `tests/test_discovery.py`, `tests/test_download_queue.py`, `tests/test_tender_documents.py`, `tests/test_web_ui.py`
- validacion controlada sobre DB aislada con evidencia de:
  - decision `pending -> running -> completed`
  - segundo `execute_download_queue` no vuelve a reclamar un item ya completado
  - `retry` lo vuelve a `pending` y el rerun termina `unchanged`
  - `GET /api/v1/downloads/queue`, `GET /api/v1/downloads/runs` y `POST /api/v1/downloads/queue/execute` reflejan el estado real
- validacion del entrypoint del worker con `python -m worker.jobs.execute_download_queue --help`

Hotfix UI 2026-04-12:

- causa raiz detectada en `apps/web/index.html`: texto con backticks crudos dentro de un template literal HTML en `renderDiscoveryView()`
- eso rompia el parser JS en `/app/` con `Uncaught SyntaxError: unexpected token: identifier`
- se reemplazaron esos backticks por etiquetas `<code>...</code>` en la vista Discovery
- se hizo barrido del mismo patron en `apps/web/index.html` y se corrigieron los otros casos equivalentes
- se agrego test de regresion para asegurar que `/app/` sirve la copia de Discovery con `<code>` y sin secuencias como `` `download_decision` ``

Que sigue faltando:

- mover mas casos de ejecucion documental al worker de cola hasta que `fetch_tender_documents` quede puramente legado
- priorizacion soberana y retry operativo de `priorizable_large`
- politica real de muestreo binario para `sample_only`
- validacion manual final sobre stack Docker / base viva con datos del entorno

## M7: Procurement enrichment real

Esta iteracion sube el valor real de `procurement_uy` sin abrir nuevos verticales: agrega una capa minima pero operativa para proveedores, certificados, cotizaciones y resoluciones contextuales.

Que se agrego:

- tablas nuevas: `suppliers`, `dgi_certificate_checks`, `fx_rates`, `tcr_resolutions`, `supplier_award_history`
- migraciones:
  - `20260412_0013_procurement_enrichment_real.py`
  - `20260412_0014_supplier_awards_history.py`
- jobs:
  - `sync_rupe_snapshot`
  - `sync_dgi_certificate_status`
  - `sync_bcu_fx_rates`
  - `sync_tcr_resolutions`
  - `sync_arce_awards_history`
- endpoints:
  - `GET /api/v1/suppliers`
  - `GET /api/v1/suppliers/{tax_id}`
  - `GET /api/v1/suppliers/{tax_id}/awards`
  - `GET /api/v1/tenders/{id}/enrichment`
  - `POST /api/v1/admin/enrichment/rupe/sync`
  - `POST /api/v1/admin/enrichment/dgi/sync`
  - `POST /api/v1/admin/enrichment/bcu/sync`
  - `POST /api/v1/admin/enrichment/tcr/sync`
  - `POST /api/v1/admin/enrichment/awards-history/sync`
- UI nueva dentro de `/app/`:
  - `#/suppliers`
  - detalle de tender con supplier context, monto normalizado y senales TCR
  - supplier link explicable en tender detail cuando existe evidencia suficiente
  - panel `Supplier evidence by document` con documentos que aportan evidencia, evidencia buyer-side y documentos sin evidencia

Que parte quedo real:

- RUPE:
  - snapshot vigente usable por `sync_rupe_snapshot`
  - upsert sobre `suppliers` por `tax_id`
  - se guardan `name`, `normalized_name`, `rupe_status`, domicilio/localidad/departamento y metadata de snapshot
  - `rupe_snapshot_id` y `rupe_updated_at` dejan trazabilidad
- BCU:
  - `sync_bcu_fx_rates` toma cotizaciones vigentes del portal oficial
  - se persisten tasas por `rate_date` y `currency_code`
  - `GET /api/v1/tenders` y `GET /api/v1/tenders/{id}/enrichment` exponen `amount_uyu` cuando existe fact estructurado y cotizacion para esa fecha
- TCR:
  - `sync_tcr_resolutions` indexa resoluciones y PDF desde el portal oficial
  - el matching hoy es heuristico por nombre de organismo y se muestra como tal
- Supplier view:
  - identidad base
  - estado RUPE
  - ultimo estado DGI consultado
  - awards history soberana desde ARCE/OCDS historico cuando fue sincronizada
  - conteos de tenders/awards asociados
  - organismos frecuentes, ultima actividad y monto historico UYU cuando existen
  - evidencia visible por fuente

Que parte quedo parcial o transicional:

- RUPE:
  - el full sync ya quedo viable sobre Docker con la imagen actual, pero requirio endurecer batching por limite de parametros de Postgres y deduplicacion intra-batch por `tax_id`
  - `--limit` se mantiene como herramienta operativa para corridas acotadas, no como requisito para que funcione el backfill completo
  - la trazabilidad de snapshot es real; el link fila-a-fila a `raw_records` queda por ahora en `null`
- DGI:
  - la capa de cache y auditoria es real
  - la respuesta oficial observada hoy en validacion viva devuelve fault SOAP (`Internal Error`) y se persiste como `official_service_fault`
  - `GET /api/v1/suppliers/{tax_id}` expone `dgi_status_note` para dejar claro que el estado esta degradado y no es usable como senal positiva
  - no se finge un certificado valido cuando el servicio oficial no lo devuelve
- BCU:
  - por ahora el sync esta enfocado en cotizacion vigente y monedas operativas detectables en el portal
  - el origen oficial de BCU requirio fallback de transporte `degraded_unverified_tls` en Docker por cadena TLS no validable desde el contenedor; queda trazado en metadata y no se oculta
  - `UI` y `UR` siguen explicitadas como no convertidas
- TCR:
  - la indexacion minima es real, pero el matching no pretende precision perfecta ni evidencia concluyente
- Awards history:
  - `sync_arce_awards_history` consume el dataset soberano `arce-datos-historicos-de-compras` publicado en CKAN y persiste adjudicaciones en `supplier_award_history`
  - `GET /api/v1/suppliers/{tax_id}/awards` usa esa historia soberana como fuente primaria y facts documentales como fallback
  - el endpoint ahora devuelve por defecto los 100 awards mas recientes para no degradar API/UI en proveedores con miles de adjudicaciones
  - tender enrichment ya expone `historical_award_count`, `historical_amount_uyu` y `historical_last_activity_at` cuando el tender actual tiene supplier vinculado por facts
  - sigue siendo un slice parcial: hoy validamos 2025 en vivo; la completitud historica depende de sincronizar mas anos y de que el tender actual tenga `supplier_tax_id` extraido
- Supplier link en tenders vigentes:
  - `GET /api/v1/tenders/{id}/enrichment` ahora intenta resolver supplier de forma conservadora y trazable
  - orden de resolucion:
    - `fact_tax_id`: `supplier_tax_id` o `award_supplier_tax_id` ya extraido
    - `fact_name_exact_rupe`: nombre exacto en facts contra un unico supplier RUPE
    - `document_text_tax_id`: RUT/RUC identificado en texto del documento con etiqueta fuerte de supplier
    - `document_text_name_exact_rupe`: nombre exacto desde texto del documento contra un unico supplier RUPE
  - cada supplier en tender enrichment expone `link_basis`, `link_confidence`, `link_note` y `source_snippet`
  - el resolver evita links obvios del comprador/organismo y nombres genericos
  - si no hay evidencia suficiente, el tender detail sigue mostrando `suppliers=[]` y la UI lo presenta como `Sin supplier asociado con evidencia suficiente`
- Supplier evidence acquisition en llamados vigentes:
  - `extract_document_text` ya no queda limitado a PDF; procesa tambien `text/html`, `text/plain`, `docx`, `odt`, `xlsx` y `ods`
  - la persistencia de `document_page_text` quedo idempotente por `document_id + page_number`, evitando fallos por reruns o solapes
  - `extract_structured_facts` amplió patrones para `supplier_tax_id` y `supplier_name` sobre frases de oferente/adjudicatario/contratista
  - `GET /api/v1/tenders/{id}/enrichment` expone `supplier_evidence_documents` para ver que archivo aportó facts, solo terminos, contexto buyer-side o nada
  - `#/ops` ahora muestra `Docs con supplier evidence` y `Tenders con supplier evidence`
  - `#/discovery` marca recursos/documentos candidatos a supplier evidence con `supplier_evidence_candidate` y `supplier_evidence_hint`
  - `buyer_context_only` deja visible cuando el documento tiene terminos tipo supplier pero en realidad corresponde a instrucciones del organismo comprador
- Legacy & archive evidence extraction:
  - `doc` y `xls` se procesan con heuristica de `printable strings` para capturar texto operativo sin OCR ni dependencias pesadas
  - `zip` se abre de forma nativa y recorre adjuntos soportados embebidos (`pdf`, `txt`, `html`, `doc`, `docx`, `xls`, `xlsx`, `odt`, `ods`, `rtf`)
  - `rar` y `7z` se procesan via `bsdtar`/`7z` cuando el contenedor tiene esas utilidades
  - cada page text embebido deja trazabilidad con prefijo `[archive entry: ...]` y método `zip_archive_embedded::...`, `rar_archive_embedded::...` o `7z_archive_embedded::...`
  - estados nuevos visibles por documento: `completed_partial`, `archive_no_supported_entries`, `archive_entries_unreadable`, `archive_tool_unavailable`

- Supplier evidence to strong facts:
  - `extract_structured_facts` ahora tambien procesa documentos con `text_extraction_status=completed_partial`
  - se agregaron facts mas fuertes y trazables para contexto de adjudicacion: `award_supplier_tax_id` y `award_supplier_name`
  - la extraccion prioriza frases como `proveedor adjudicatario`, `empresa adjudicataria`, `oferente`, `contratista`, `se adjudica a` y lineas con `RUT`
  - `GET /api/v1/tenders/{id}/enrichment` expone por documento `strongest_supplier_fact_name`, `strongest_supplier_fact_confidence` y `strongest_supplier_fact_snippet`
  - la UI de tender detail muestra ese strongest fact para distinguir evidencia fuerte de `supplier_terms_only`
  - la politica de matching no se relajo: subir facts fuertes no implica linkear supplier si la identidad sigue siendo ambigua o parece buyer-side
- Linker-grade supplier facts:
  - `award_supplier_name` y `supplier_name` ahora pasan por filtros `name-like` mas estrictos antes de persistirse como facts fuertes
  - se recortan candidatos por stop markers como `RUT`, `en concepto`, `forma de pago`, `cumplimiento`, `personal asignado`
  - se rechazan frases contractuales genericas y valores que no parecen razon social o nombre de persona/proveedor
  - tender enrichment agrega `strongest_supplier_fact_value`, `strongest_supplier_fact_grade` y `strongest_supplier_fact_reason`
  - `linker_grade` queda reservado para evidencia utilizable por el linker conservador; `strong_candidate` deja visible evidencia fuerte pero todavia no resoluble
- Linker-grade tax id extraction:
  - se agrego una pasada especifica para pares `nombre + RUT` en lineas/tablas con contexto de adjudicacion
  - esa pasada prioriza filas tipo `Proveedor adjudicatario | RUT` y variantes tabulares con `|`, `;`, tabs o columnas por espacios
  - cuando encuentra el par, genera `award_supplier_tax_id` y `award_supplier_name` con confidence alta y snippet comun
  - tender enrichment ahora prioriza `award_supplier_tax_id` como strongest fact cuando comparte evidencia con el nombre
- Adjudication evidence targeting:
  - se agrego un helper compartido de targeting documental para clasificar `adjudication_candidate`, `supplier_evidence_candidate`, `low_value_document` y sus hints/reasons
  - `ensure_procurement_document_governance` ahora persiste esas banderas en `download_decision`/queue para documentos operativos de procurement
  - `extract_document_text` prioriza entries embebidas de archives usando esas heuristicas, favoreciendo resoluciones, cuadros comparativos, ofertas y entries con `RUT`/`proveedor`
  - `GET /api/v1/tenders/{id}/enrichment` expone por documento `adjudication_candidate`, `adjudication_hint`, `low_value_document`, `low_value_reason` y `targeting_entry_name`
  - `#/ops` agrega KPIs `documents_adjudication_candidates` y `documents_low_value`
  - `#/discovery` muestra la etiqueta operativa nueva por recurso: `adjudication_candidate`, `supplier_evidence_candidate`, `low_value_document` o `baseline`
- Source metadata & archive-entry evidence surfacing:
  - `documents.metadata_json` ahora persiste metadata de origen del adjunto ARCE: `source_title`, `source_label`, `source_link_text`, `source_link_context`
  - `document_page_text.metadata_json` persiste metadata estructurada por entry embebida: `archive_entry_name`, `archive_entry_ext`, `archive_entry_rank`, `targeting_bucket`, `targeting_reasons`
  - `extract_document_text` resume tambien a nivel documento `archive_prioritized_entry_name`, `archive_prioritized_entry_bucket` y `archive_entry_summaries`
  - `GET /api/v1/documents/{id}` expone `metadata_json` del adjunto y `GET /api/v1/documents/{id}/text` expone `metadata_json` por pagina
  - `GET /api/v1/tenders/{id}/enrichment` muestra `source_title`, `source_label`, `source_link_context`, `targeting_entry_name`, `targeting_entry_bucket`, `targeting_entry_rank` y `targeting_reasons`
  - `#/ops` agrega `Docs con archive metadata` y `#/discovery` puede seguir clasificando adjuntos genericos usando metadata de origen en vez de depender solo del file name
- Metadata-driven evidence prioritization:
  - se agrega una prioridad efectiva por documento que combina `source_title`, `source_label`, `source_link_text`, `source_link_context` y `archive_entry_summaries`
  - `extract_document_text` y `extract_structured_facts` ahora aplican esa prioridad antes del `limit`, en vez de depender solo de recencia
  - `supplier_evidence_documents` en tender enrichment tambien se ordena con la misma logica para mostrar primero evidencia realmente util
  - el orden favorece `adjudication_candidate`, luego `supplier_evidence_candidate`, y deja `baseline/low_value_document` atras sin tocar el linker conservador

Comandos principales:

```powershell
sync_rupe_snapshot
sync_rupe_snapshot --limit 1000
sync_dgi_certificate_status --tax-id 216684990015 --force
sync_bcu_fx_rates
sync_tcr_resolutions --query Ministerio --limit-per-query 5
sync_arce_awards_history --year 2025
```

Alternativa equivalente:

```powershell
python -m worker.jobs.sync_rupe_snapshot --limit 1000
python -m worker.jobs.sync_dgi_certificate_status --tax-id 216684990015 --force
python -m worker.jobs.sync_bcu_fx_rates
python -m worker.jobs.sync_tcr_resolutions --query Ministerio --limit-per-query 5
python -m worker.jobs.sync_arce_awards_history --year 2025
```

Validacion real cerrada en esta iteracion:

- migracion real sobre PostgreSQL vivo:
  - `docker compose up -d --build api worker`
  - `docker compose exec -T api alembic upgrade head`
  - `docker compose exec -T api alembic current` -> `20260412_0014`
- RUPE real:
  - `docker compose exec -T api python -m worker.jobs.sync_rupe_snapshot` completo sobre fuente viva
  - resultado observado: `seen=115305`, `written=115294`
  - `source_snapshots.metadata_json` dejo `records_seen`, `records_written` y `sync_completed_at`
- BCU real:
  - `docker compose exec -T api python -m worker.jobs.sync_bcu_fx_rates`
  - persistio cotizaciones vivas para `USD` y `EUR` con `rate_date=2026-04-10`
  - `fx_rates.metadata_json.transport_mode` quedo en `degraded_unverified_tls`
- TCR real:
  - `docker compose exec -T api python -m worker.jobs.sync_tcr_resolutions --query Ministerio --limit-per-query 1`
  - persistio la resolucion `39546` con PDF oficial
- Awards history soberana:
  - `docker compose exec -T api python -m worker.jobs.sync_arce_awards_history --year 2025`
  - persistio `seen=140144`, `written=140144` sobre el ZIP oficial `ocds-2025.zip`
- DGI real:
  - `docker compose exec -T api python -m worker.jobs.sync_dgi_certificate_status --tax-id 216684990015 --force`
  - dejo un check real contra el endpoint oficial con fault SOAP persistido como `official_service_fault`
- Supplier API real:
  - `GET /api/v1/suppliers?limit=3` devolvio suppliers RUPE reales sin actividad y sin romper el listado
  - `GET /api/v1/suppliers/210231300018` devolvio RUPE real, `award_count=1630`, `historical_amount_uyu=275624244.93` y organismos frecuentes
  - `GET /api/v1/suppliers/210231300018/awards?limit=5` devolvio adjudicaciones soberanas reales desde ARCE/OCDS historico
- Tender API real:
  - `GET /api/v1/tenders?limit=3` siguio respondiendo con enrichment compatible y sin romper el pipeline actual
  - `GET /api/v1/tenders/{id}/enrichment` sigue mostrando supplier history cuando el tender actual tiene `supplier_tax_id`; en los llamados vigentes hoy ese link sigue siendo parcial
  - tras M7.3 el endpoint ya soporta resolucion conservadora por facts o texto, pero en una muestra viva de 30 tenders recientes `resolved_count=0`: no se detecto aun evidencia suficiente para linkear suppliers reales sin forzar heuristica
- Validacion viva M7.4:
  - `docker compose up -d --build api worker`
  - `docker compose exec -T api python -m worker.jobs.extract_document_text --limit 300`
  - `docker compose exec -T api python -m worker.jobs.extract_structured_facts --limit 300`
  - corrida viva observada: `documents_seen=300`, `documents_extracted=215`, `pages_written=1765`, `facts_written=357`
  - `documents_with_text` subio de `148` a `363`
  - `documents_with_supplier_evidence` subio de `120` a `276`
  - `tenders_with_supplier_evidence` subio de `117` a `168`
  - se confirmo extraccion viva no-PDF para `text/html`, `docx`, `odt`, `xlsx`, `ods`
  - la muestra viva de 30 tenders recientes volvio a `resolved_count=0` despues de endurecer exclusion buyer-side; esto es correcto y evita falsos positivos como `BANCO DE PREVISION SOCIAL` capturado desde instrucciones de facturacion
  - `GET /api/v1/tenders/arce-current-calls:1330812/enrichment` ahora muestra `supplier_evidence_documents` con `buyer_context_only` y `suppliers=[]`
- Validacion viva M7.5:
  - imagen Docker rebuild con `libarchive-tools` y `p7zip-full`, dejando `bsdtar` y `7z` disponibles dentro de `api/worker`
  - corrida controlada real sobre 20 documentos pendientes legacy/archive:
    - `doc`: completado
    - `xls`: completado
    - `zip`: completado con 5-35 paginas embebidas segun archivo
    - `rar`: completado con 18-63 paginas embebidas segun archivo
    - `7z`: `completed_partial` con `205` paginas y `2` entry issues en un caso real
  - despues de esa corrida:
    - `documents_with_text`: `363 -> 608`
    - `documents_with_supplier_evidence`: `276 -> 410`
    - `tenders_with_supplier_evidence`: `168 -> 202`
  - ejemplos vivos:
    - `GET /api/v1/tenders/arce-current-calls:1327529/enrichment` muestra `pliego_1327529.zip` con `supplier_terms_only`
    - `GET /api/v1/tenders/arce-current-calls:1328234/enrichment` muestra `pliego_1328234.7z` con `completed_partial` y `supplier_terms_only`
  - en una muestra viva de 50 tenders recientes el resolver siguio en `resolved_count=0`; la ganancia vino por mejor acquisition/evidence, no por matching mas laxo
- Validacion viva M7.6:
  - `docker compose exec -T api python -m worker.jobs.extract_structured_facts --limit 700`
  - corrida viva observada: `documents_seen=620`, `facts_written=755`
  - en PostgreSQL quedaron visibles facts fuertes nuevos, incluyendo `award_supplier_name=104`, `supplier_name=167` y `supplier_tax_id=13`
  - sobre documentos legacy/archive ya procesados quedaron facts fuertes observables en `doc`, `zip` y `rar`
  - `GET /api/v1/tenders/arce-current-calls:1328234/enrichment` ahora expone `strongest_supplier_fact_name=award_supplier_name`, `strongest_supplier_fact_confidence=0.95` y snippet visible por documento
  - en una muestra viva de 50 tenders recientes el resolver siguio en `resolved_count=0`
  - conclusion honesta: M7.6 mejoro el pasaje de evidencia a facts fuertes y la explicabilidad en API/UI, pero una parte relevante de `award_supplier_name` sigue viniendo de texto contractual generico; todavia no todo strong fact es linker-grade
- Validacion viva M7.7:
  - `docker compose up -d --build api worker`
  - `docker compose exec -T api python -m worker.jobs.extract_structured_facts --limit 700`
  - corrida viva observada: `documents_seen=620`, `facts_written=664`
  - los facts ruidosos bajaron despues del hardening semantico:
    - `award_supplier_name`: `104 -> 74`
    - `supplier_name`: `167 -> 106`
  - `supplier_tax_id` se mantuvo en `13`, lo que confirma que el avance vino por poda de ruido y no por matching mas laxo
  - caso vivo relevante: `GET /api/v1/tenders/arce-current-calls:1328234/enrichment`
    - antes mostraba strongest fact generico
    - ahora queda en `supplier_terms_only` con `strongest_supplier_fact_* = null`
  - en la muestra viva de `50` tenders recientes el linker conservador siguio en `resolved_count=0`
  - conclusion honesta: M7.7 mejoro la calidad linker-grade reduciendo falsos strong facts, pero aun faltan mas casos con `award_supplier_tax_id` o razon social explicitamente resoluble
- Validacion M7.8:
  - tests:
    - `pytest tests/test_structured_facts.py tests/test_enrichment.py -q`
    - `pytest tests/test_document_text.py tests/test_admin.py tests/test_web_ui.py tests/test_discovery.py tests/test_tender_documents.py -q`
  - validacion controlada:
    - `extract_structured_facts` sobre `Resolucion de adjudicacion / Proveedor adjudicatario | RUT / ACME SA | 216684990015` devuelve:
      - `award_supplier_tax_id=216684990015`
      - `award_supplier_name=ACME SA`
      - `confidence=0.995`
    - tender enrichment controlado deja:
      - `source_fact=award_supplier_tax_id`
      - `strongest_supplier_fact_name=award_supplier_tax_id`
      - `strongest_supplier_fact_grade=linker_grade`
      - `strongest_supplier_fact_reason=RUT explicito en contexto de adjudicacion.`
  - validacion viva:
    - `docker compose up -d --build api worker`
    - `docker compose exec -T api python -m worker.jobs.extract_structured_facts --limit 700`
    - corrida viva observada: `documents_seen=620`, `facts_written=565`
    - fact counts vivos tras el endurecimiento:
      - `award_supplier_name=74`
      - `supplier_name=106`
      - `supplier_tax_id=13`
      - `award_supplier_tax_id` sigue sin aparecer en la muestra viva reciente
    - en la muestra viva de `50` tenders recientes el linker conservador siguio en `resolved_count=0`
  - conclusion honesta: M7.8 mejora el camino linker-grade para evidencia tabular/resolutiva cuando existe, pero la base viva actual sigue aportando pocos pares nombre+RUT explicitos en llamados recientes
- Validacion M7.9:
  - tests:
    - `pytest tests/test_discovery.py tests/test_admin.py tests/test_enrichment.py tests/test_document_text.py tests/test_web_ui.py -q`
    - `pytest tests/test_structured_facts.py tests/test_tender_documents.py -q`
  - rebuild vivo:
    - `docker compose up -d --build api worker`
    - `docker compose exec -T api alembic upgrade head`
    - `docker compose exec -T api alembic current`
  - corrida controlada viva:
    - `docker compose exec -T api python -m worker.jobs.extract_document_text --limit 120`
    - `docker compose exec -T api python -m worker.jobs.extract_structured_facts --limit 120`
    - resultado observado: `documents_seen=120`, `documents_extracted=104`, `pages_written=1365`, `facts_written=17`
  - API viva:
    - `GET /api/v1/admin/operations/summary` ahora devuelve `documents_adjudication_candidates=11` y `documents_low_value=622`
    - `GET /api/v1/tenders/arce-current-calls:1307102/enrichment` ya muestra `targeting_entry_name` para evidencia embebida de archives
    - `GET /api/v1/tenders/arce-current-calls:1330518/enrichment` muestra documentos `adjudication_candidate` sin inventar supplier link
  - medicion honesta:
    - en una muestra viva de 120 documentos recientes se observaron `100 baseline`, `17 low_value_document` y `3 supplier_evidence_candidate`
    - los documentos con strong facts historicos siguen apareciendo mayormente dentro de `pliego`/adjuntos genericos; el targeting mejora seleccion y trazabilidad, pero no crea evidencia de adjudicacion donde la fuente no la trae explicita
- Validacion M7.10:
  - tests en verde:
    - `pytest tests/test_discovery.py tests/test_admin.py tests/test_document_text.py tests/test_enrichment.py -q`
    - `pytest tests/test_structured_facts.py tests/test_web_ui.py tests/test_tender_documents.py -q`
  - validacion viva sobre Docker rebuildado:
    - `docker compose up -d --build api worker`
    - `docker compose exec -T api alembic heads` -> `20260413_0015 (head)`
    - `docker compose exec -T api alembic upgrade head`
    - `docker compose exec -T api python -m worker.jobs.fetch_tender_documents --limit 20` -> `tenders_seen=20`, `documents_detected=31`, `documents_written=0`
    - `docker compose exec -T api python -m worker.jobs.extract_document_text --limit 80` -> `documents_seen=80`, `documents_extracted=76`, `pages_written=762`
  - evidencia viva:
    - `GET /api/v1/admin/operations/summary` devuelve `documents_adjudication_candidates=11`, `documents_with_archive_entry_metadata=8`, `documents_low_value=622`, `documents_with_supplier_evidence=410`
    - `GET /api/v1/documents/2c8a233d-0821-4773-8c5f-614cd3982fa8` devuelve `metadata_json` con `source_title=Pliego principal`, `source_label=Pliego principal`, `source_link_text=pedido_1330774.odt`, `source_link_context=xml:compra/nombre_pliego`
    - `GET /api/v1/documents/50aef5ab-fe03-4131-96f4-80aeddf74726/text` devuelve `metadata_json` por pagina con `archive_entry_name=REQUISITOS APERTURAS y OFERTAS- Obras - copia.pdf`, `archive_entry_rank=1`, `targeting_bucket=supplier_evidence_candidate`
    - `GET /api/v1/tenders/arce-current-calls:1307102/enrichment` ya muestra `source_title`, `targeting_entry_name`, `targeting_entry_bucket`, `targeting_entry_rank` y `targeting_reasons`
  - conclusion honesta:
    - M7.10 mejora clasificacion y trazabilidad de adjuntos con nombre externo generico gracias a metadata de origen y archive entries persistidas
    - no relaja el matching ni crea supplier links nuevos por si mismo; el valor agregado es seleccionar y explicar mejor donde esta la evidencia util
- Validacion M7.11:
  - tests en verde:
    - `pytest tests/test_document_text.py tests/test_structured_facts.py tests/test_enrichment.py tests/test_discovery.py tests/test_admin.py -q`
    - `pytest tests/test_web_ui.py tests/test_tender_documents.py -q`
  - validacion viva sobre Docker rebuildado:
    - `docker compose up -d --build api worker`
    - `docker compose exec -T api alembic heads` -> `20260413_0015 (head)`
    - `docker compose exec -T api alembic current` -> `20260413_0015 (head)`
    - `docker compose exec -T api python -m worker.jobs.extract_document_text --limit 80` -> `documents_seen=80`, `documents_extracted=75`, `pages_written=574`
    - `docker compose exec -T api python -m worker.jobs.extract_structured_facts --limit 80` -> `documents_seen=80`, `facts_written=91`
  - comparacion viva naive vs metadata-driven sobre la base actual:
    - top 80 de `extract_document_text` por orden viejo: `76 baseline`, `2 supplier_evidence_candidate`, `2 low_value_document`
    - top 80 con prioridad M7.11: `11 adjudication_candidate`, `20 supplier_evidence_candidate`, `49 baseline`
    - top 80 de `extract_structured_facts` por orden viejo: `49 baseline`, `19 supplier_evidence_candidate`, `11 adjudication_candidate`, `1 low_value_document`
    - top 80 con prioridad M7.11: `50 baseline`, `19 supplier_evidence_candidate`, `11 adjudication_candidate`
  - impacto honesto sobre facts linker-grade en muestra viva:
    - lote naive: `docs_with_award_supplier_tax_id=0`, `docs_with_award_pair=0`, `docs_with_linker_grade_tax_fact=1`
    - lote priorizado: `docs_with_award_supplier_tax_id=0`, `docs_with_award_pair=0`, `docs_with_linker_grade_tax_fact=1`
  - conclusion honesta:
    - M7.11 mejora claramente la seleccion del lote documental para `extract_document_text`
    - en `extract_structured_facts` la muestra viva reciente sigue limitada por la escasez de adjudicaciones con `RUT` explicito; no hubo salto observable todavia en `award_supplier_tax_id`
    - la mejora viene de priorizacion, no de matching mas laxo
- Validacion M7.12:
  - fix previo obligatorio:
    - `apps/api/app/core/ui.py` ahora expone `APP_VERSION = "2026-04-13-m7.11-prioritization-1"`
    - `tests/test_web_ui.py` valida el string nuevo en `/api/v1/health/ui-version` y en `window.__APP_VERSION__`
  - discriminacion fina nueva:
    - `classify_document_targeting(...)` ya no trata `resolucion` como sinónimo de adjudicacion
    - ahora expone `resolution_classification` y `resolution_reason` con buckets deterministas: `real_adjudication`, `prorroga_ampliacion_modificacion`, `aprobacion_pliego_o_llamado`, `aclaracion_o_circular`, `resolution_generic`, `generic_formulario`
    - la prioridad efectiva de `extract_document_text`, `extract_structured_facts` y `supplier_evidence_documents` usa esa discriminacion para despromover documentos administrativos parecidos a adjudicacion
  - surfaced en API/UI/Ops:
    - `GET /api/v1/downloads/queue` ahora incluye `resolution_classification` y `resolution_reason`
    - `GET /api/v1/tenders/{id}/enrichment` expone `resolution_classification`, `resolution_reason` y `targeting_entry_resolution_classification` por documento de evidencia supplier
    - `GET /api/v1/admin/operations/summary` agrega `documents_administrative_resolution_like`
    - `#/ops`, `#/discovery` y tender detail muestran la clasificacion nueva y sus razones
  - tests en verde:
    - `pytest tests/test_web_ui.py tests/test_discovery.py tests/test_admin.py tests/test_document_text.py tests/test_structured_facts.py tests/test_enrichment.py -q`
  - validacion viva:
    - `docker compose up -d --build api worker`
    - `docker compose exec -T api alembic current` -> `20260413_0015 (head)`
    - `docker compose exec -T api python -m worker.jobs.extract_document_text --limit 80` -> `documents_seen=80`, `documents_extracted=75`, `pages_written=618`
    - `docker compose exec -T api python -m worker.jobs.extract_structured_facts --limit 80` -> `documents_seen=80`, `facts_written=87`
    - `GET /api/v1/health/ui-version` devuelve `2026-04-13-m7.11-prioritization-1`
    - `GET /api/v1/admin/operations/summary` devuelve `documents_adjudication_candidates=0`, `documents_administrative_resolution_like=670`, `documents_with_archive_entry_metadata=8`
    - `GET /api/v1/tenders/arce-current-calls:1307102/enrichment` ya muestra `resolution_classification=aclaracion_o_circular`, `resolution_reason=nombre/titulo sugiere circular` y `targeting_entry_resolution_classification=aclaracion_o_circular`
  - conclusion honesta:
    - M7.12 mejora la discriminacion y la explicabilidad de resoluciones/documentos administrativos en la muestra viva reciente
    - la mejora observada viene de mejor clasificacion y seleccion, no de matching mas laxo
    - la fuente viva reciente sigue trayendo muy poca adjudicacion con `RUT` explicito; por eso todavia no aparece salto visible en `award_supplier_tax_id`
- tests nuevos:
  - `tests/test_enrichment.py` cubre syncs controlados y endpoints de supplier/tender enrichment
  - se agregaron regresiones para fallback BCU degradado, chunking RUPE y deduplicacion intra-batch
  - M7.2 agrega regresion para awards history soberana y capado defensivo del endpoint de awards
  - M7.3 agrega regresiones para resolucion de supplier por texto de documento y para evitar linkear el RUT del comprador como si fuera supplier
  - M7.4 agrega regresiones para rerun idempotente de `extract_document_text`, extraccion no-PDF y exclusion de facts buyer-side
  - M7.5 agrega regresiones para `doc`, `xls` y `zip` con adjuntos embebidos
  - M7.6 agrega regresiones para `award_supplier_tax_id`, `award_supplier_name`, documentos `completed_partial` y strongest fact visible en tender enrichment
  - M7.7 agrega regresiones para rechazo de `award_supplier_name` generico y para clasificacion API de strongest fact linker-grade vs ruido contractual
  - M7.8 agrega regresiones para extraccion tabular `award_supplier_tax_id + award_supplier_name` y para prioridad de `tax_id` como strongest fact en tender enrichment
- M7.10 agrega regresiones para metadata de origen del adjunto, metadata estructurada por archive entry y surfaced fields nuevos en discovery/admin/document APIs/tender enrichment
- M7.11 agrega regresiones para aplicar prioridad efectiva antes del `limit` en `extract_document_text` y `extract_structured_facts`, y para mantener arriba la evidencia supplier mas util en tender enrichment
- M7.12 agrega regresiones para `APP_VERSION` vigente y para discriminar adjudicacion real vs prorroga/aclaracion/pliego dentro de queue, ops, tender enrichment y prioridades documentales

Hardening adicional vigente al 2026-04-09:

- unicidad real de `documents` por `tender_id + source_url`
- deduplicacion en migracion y deduplicacion defensiva durante la corrida
- metadata operativa en `ingestion_runs` para `documents_written`, `documents_failed`, `documents_skipped`, `documents_deduplicated`, `documents_downloaded`, `documents_unchanged`, `documents_timeout`, `documents_deferred_large_file`, `documents_blocked_by_policy`, `documents_sample_only`, `bytes_downloaded`, `mb_downloaded`, `current_tender_external_id`, `current_document_url` y `document_events`

## Observabilidad operativa

Endpoints admin del dashboard:

```powershell
Invoke-RestMethod http://localhost:8000/api/v1/admin/operations/summary
Invoke-RestMethod http://localhost:8000/api/v1/admin/pipeline/funnel
Invoke-RestMethod http://localhost:8000/api/v1/admin/downloads/recent
Invoke-RestMethod http://localhost:8000/api/v1/admin/downloads/by-source
Invoke-RestMethod http://localhost:8000/api/v1/admin/downloads/by-type
Invoke-RestMethod http://localhost:8000/api/v1/admin/issues
```

Endpoints utiles para inspeccion documental:

```powershell
Invoke-RestMethod http://localhost:8000/api/v1/documents/{document_id}
Invoke-WebRequest http://localhost:8000/api/v1/documents/{document_id}/download -OutFile documento.bin
```

Vista operativa en la UI:

```text
http://localhost:8000/app/#/ops
```

El dashboard responde de forma directa:

- cuantos tenders y documentos existen
- cuanto peso fue descargado
- que cobertura tiene cada etapa del pipeline
- de que origenes y tipos vienen los archivos
- cuales son los archivos mas pesados
- que fallos, timeouts o pendientes siguen abiertos
- como se relaciona un tender con sus documents, page text, facts, score, alerts y tasks

## Causa raiz del fallo UI visto en Inbox y Ops

La causa raiz termino siendo doble:

- `Inbox` habia quedado expuesto a HTML viejo cacheado en navegador con un bootstrap que todavia podia pedir `limit=200` a `/api/v1/tenders`, aunque el HTML actual ya usa `API_MAX_PAGE_SIZE = 100`
- `Ops` consultaba endpoints que cargaban todos los `Document` completos desde PostgreSQL, incluyendo `content_bytes`; con datos reales eso implicaba leer mas de 1 GB y `/api/v1/admin/downloads/by-source`, `/api/v1/admin/downloads/by-type` y `/api/v1/admin/issues` tardaban 31-38 segundos
- esa latencia era suficiente para que la UI terminara viendo `NetworkError` en vez de una carga normal

Corregido en esta iteracion:

- `Inbox` mantiene `limit <= 100` en el HTML servido por `/app/`
- el app shell (`/app`, `/app/`, `/app/index.html`) ya no se sirve por `StaticFiles`; ahora sale por una ruta explicita con HTMLResponse para evitar que Starlette responda `304 Not Modified` sobre el `index.html`
- la respuesta HTML del app shell ahora sale con `Cache-Control: no-store, no-cache, must-revalidate`, `Pragma: no-cache` y `Expires: 0`, sin `ETag` ni `Last-Modified`
- la version activa del frontend queda visible como `window.__APP_VERSION__ = "2026-04-13-m7.11-prioritization-1"` y tambien en `GET /api/v1/health/ui-version`
- todos los fetch base de `Inbox` quedaron centralizados en `API_MAX_PAGE_SIZE = 100` para `tenders`, `alerts` y `tasks`
- los endpoints de `Ops` dejaron de seleccionar blobs completos y pasaron a usar agregados y columnas minimas, calculando tamano con `length(content_bytes)`; tambien se optimizo `downloads/recent`
- manejo explicito de errores de red por endpoint
- carga parcial con advertencias en vez de romper toda la vista
- render defensivo para `Inbox`, `Ops`, `Alerts` y `Tasks`
- tests de regresion sobre el HTML servido y sobre las queries de `Ops` para evitar volver a seleccionar `content_bytes` completos

Como verificar la version activa del frontend:

- abrir `http://localhost:8000/app/` y confirmar en el HTML servido `window.__APP_VERSION__ = "2026-04-13-m7.11-prioritization-1"`
- revisar el status bar de la UI, que ahora muestra `ui 2026-04-13-m7.11-prioritization-1`
- consultar `GET /api/v1/health/ui-version`

## Abrir documentos desde la UI

- En el detalle del tender aparece `Abrir archivo` para el binario guardado en PostgreSQL.
- Si el documento es PDF, `GET /api/v1/documents/{id}/download` responde `inline` y el navegador lo puede abrir.
- Si es otro binario, el mismo endpoint responde como `attachment`.
- La UI tambien mantiene el link a `Abrir URL origen`.

La vista Ops resume tenders, documents, texto, facts, score, alerts, tasks y runs recientes sin agregar dependencias nuevas ni sacar a PostgreSQL del rol de source of truth.

## Worker

El worker sigue siendo deliberadamente simple: inicia dependencias compartidas, valida conectividad base y queda listo para absorber tareas asincronas futuras sin introducir complejidad prematura.

En Docker Compose local, el worker espera a que PostgreSQL y Neo4j esten `healthy` antes de arrancar. PostgreSQL sigue siendo la fuente principal de verdad y Neo4j se trata como una proyeccion; por eso el bootstrap del worker hace un retry corto de conectividad a Neo4j para absorber la ventana de arranque del contenedor sin agregar orquestacion extra.

## Web

`apps/web` contiene una UI minima, estatica y sin build step para volver operable el flujo actual.

`apps/product_web` contiene una surface de producto inicial, tambien estatica y sin build step, separada del dashboard operacional y consumiendo solo contratos `api/v1/product/*`.

Pantallas incluidas:

- inbox de oportunidades con score, buckets, filtros operativos y orden por deadline o score
- detalle de tender con deadlines destacados, facts operativos, score con razones, alerts y tasks
- vista simple de alerts con filtro minimo y navegacion al tender
- vista simple de tasks con filtro minimo y cambio de estado cuando el backend lo permite

La UI se sirve desde la misma API en `http://localhost:8000/app/` para evitar complejidad extra de despliegue o CORS en este milestone.

La nueva surface de producto se sirve desde la misma API en `http://localhost:8000/product/`, pero no comparte rutas ni payloads con la capa operacional.

Vistas operativas actuales:

- `#/inbox`
- `#/alerts`
- `#/tasks`
- `#/discovery`
- `#/ops`

Surface de producto actual:

- `http://localhost:8000/product/#/tenders`
- `http://localhost:8000/product/#/tender/{external_id}`

Validacion manual real cerrada el 2026-04-08 sobre Docker local:

- `GET /api/v1/tenders` respondiendo `200` con datos vivos
- `GET /api/v1/alerts` respondiendo `200`
- `GET /api/v1/tasks` respondiendo `200`
- `/app/#/inbox` cargando en navegador headless con API conectada y tenders visibles


## UX/UI v2 visual upgrade + Graph v1

En esta iteracion se reforzo la calidad visual de las superficies paralelas `\/app-v2\/` y `\/product-v2\/` con enfoque B2B premium dark (mejor jerarquia visual, tarjetas con mayor contraste, pills/badges mas escaneables y topbars mas pulidas), sin alterar las superficies originales `\/app\/` y `\/product\/`.

Tambien se agrega una vista separada `\/graph-v1\/` para exploracion visual de relaciones procurement estilo graph view:

- libreria elegida: `vis-network` (liviana, sin build system adicional y con force-directed physics listas para uso)
- contrato base endpoint-ready en capa adapter: `{ nodes: [], edges: [] }`
  - node: `id`, `type`, `label`, `status`, `score`, `source_ref`, `meta`
  - edge: `id`, `source`, `target`, `type`, `label`, `weight`
- demo centralizado en `apps/graph_web_v1/demo_data.js` para escenario procurement (Org, Tender, Document, Rule, Supplier, Award, Item, Evidence y relaciones `PUBLISHED`, `HAS_DOCUMENT`, `YIELDS_RULE`, `HAS_ITEM`, `BID_BY`, `AWARDED_TO`, `EVIDENCE_FROM`, `SIMILAR_TO`)

Comportamiento del grafo v1:

- physics activas y drag de nodos
- zoom/pan interactivo
- highlight de vecinos al seleccionar nodo
- de-emphasis del resto
- panel lateral de detalle de nodo

Evolucion a live endpoints:

- default actual: `fetch(buildApiUrl("/api/v1/graph/procurement"))`
- demo es opt-in (boton/query), manteniendo camino real por defecto
- para enchufar backend real, devolver payload compatible `nodes/edges` o extender `GraphV1Adapters.adaptGraphPayload`.

Live actual implementado:

- `GET /api/v1/graph/procurement` (read-only mínimo, fuente `postgres`)
- filtros opcionales: `ocid`, `tender_id`, `supplier_rut`, `org_id`, `limit`, `depth`
- contrato estable: `nodes[]`, `edges[]`, `meta { generated_at, source, filters }`


Graph v1 navegación y foco por query params:

- filtros soportados en URL: `ocid`, `tender_id`, `supplier_rut`, `org_id` (además de `limit` y `depth`)
- mini panel de foco/filtros dentro de `/graph-v1/`:
  - inputs compactos para `ocid`, `tender_id`, `supplier_rut`, `org_id`, `limit` y `depth`
  - acciones `Aplicar`, `Limpiar`, `Recargar` y `Copiar link`
  - inicializa desde `window.location.search` y mantiene el foco compartible sin editar la URL a mano
  - preserva otros query params útiles y mantiene `live` como camino por defecto
- ejemplos:
  - `http://localhost:8000/graph-v1/?tender_id=<uuid>`
  - `http://localhost:8000/graph-v1/?supplier_rut=216684990015`
  - `http://localhost:8000/graph-v1/?ocid=ocds-uy-graph-1`
  - controles UX del grafo:
      - búsqueda por `id/label`
      - rail izquierdo compacto para foco/filtros, búsqueda y toggles de tipos
      - `Fit graph`, zoom in/out, reset de selección y toggle de physics
      - contador de nodos/aristas
      - estado visible de fuente (`live`/`demo`), carga y scope actual
      - filtros visuales por tipo de nodo/arista
      - link compartible exacto del subgrafo actual via `Copiar link`
      - panel derecho estilo properties con metadata contenida y labels completos
  - deep-linking desde v2:
    - `/app-v2/` agrega acceso contextual "Ver en grafo"/"Explorar relaciones"
    - `/product-v2/` agrega "Ver en grafo" y subgrafo por proveedor

Limitaciones actuales:

- el foco depende de los identificadores disponibles en cada surface (en algunos casos solo `tender_id`)
- la apertura de detalle desde nodo usa rutas v2 cuando existe un identificador util
- `Copiar link` depende del portapapeles del navegador; si falla, la URL visible sigue siendo compartible
- `demo` sigue siendo opt-in y `live` continúa como default; no hay memoria multi-step ni vistas guardadas todavía

Demo local del grafo:

```powershell
# Levantar stack
docker compose up --build

# Abrir grafo v1
http://localhost:8000/graph-v1/

# Forzar modo demo visual
http://localhost:8000/graph-v1/?demo=procurement
```
