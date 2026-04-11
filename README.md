# Procurement Intelligence UY

Base operativa de procurement intelligence para Uruguay, con foco actual en volver operable y entendible el flujo end-to-end sobre llamados vigentes de ARCE.

## Estado actual

Este repo continua desde Milestone 1 completado, alineado con el roadmap maestro vigente `roadmap_master_uy_public_sector_core_2026-03-29.md`.

La base actual ya cubre un flujo operativo minimo:

- API en FastAPI
- PostgreSQL 16 como fuente principal de verdad
- ingesta raw-first desde ARCE llamados vigentes
- snapshots reproducibles con hash y metadata
- documentos asociados a tenders
- texto nativo PDF por pagina
- extraccion estructurada deterministic-first con evidencia
- scoring, alerts y workflow tasks explicables
- UI minima en `apps/web` servida por la API en `/app/`
- filtros y orden basicos para operacion diaria
- dashboard operativo explicable en `#/ops` con funnel, descargas, origenes, issues y lineage simple
- carga defensiva en UI para que Inbox/Ops no caigan por una sola request fallida
- paginacion y orden client-side en Inbox, Alerts, Tasks y descargas recientes de Ops
- estados de loading, empty y error en vistas principales

Fuera de alcance por ahora:

- OCDS historico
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
- Swagger: `http://localhost:8000/docs`
- PostgreSQL: `localhost:5432`
- Neo4j Browser: `http://localhost:7474`
- MinIO Console: `http://localhost:9001`

## Health checks

- `GET /api/v1/health`
- `GET /api/v1/health/db`
- `GET /api/v1/health/neo4j`
- `GET /api/v1/tenders`
- `GET /api/v1/alerts`
- `GET /api/v1/tasks`
- `GET /api/v1/tenders/{id}/score`
- `GET /app/`

Ejemplos:

```powershell
Invoke-RestMethod http://localhost:8000/api/v1/health
Invoke-RestMethod http://localhost:8000/api/v1/health/db
Invoke-RestMethod http://localhost:8000/api/v1/health/neo4j
Invoke-RestMethod http://localhost:8000/api/v1/tenders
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

Con Docker:

```powershell
docker compose run --rm api pytest
```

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

Hardening adicional vigente al 2026-04-09:

- unicidad real de `documents` por `tender_id + source_url`
- deduplicacion en migracion y deduplicacion defensiva durante la corrida
- metadata operativa en `ingestion_runs` para `documents_written`, `documents_failed`, `documents_skipped`, `documents_deduplicated`, `bytes_downloaded`, `mb_downloaded`, `current_tender_external_id` y `current_document_url`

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

La causa raiz en frontend era de robustez de carga:

- `Inbox` dependia de un bootstrap global con `Promise.all(...)`
- `Ops` dependia de otro `Promise.all(...)` con varios endpoints admin
- si una sola request rechazaba el `fetch` a nivel red, la pestaña completa abortaba y quedaba el mensaje generico `NetworkError when attempting to fetch resource`
- ademas no habia degradacion parcial ni advertencias por request fallida

Corregido en esta iteracion:

- fetch normalizado con URL absoluta al mismo origin
- manejo explicito de errores de red por endpoint
- carga parcial con advertencias en vez de romper toda la vista
- render defensivo para `Inbox`, `Ops`, `Alerts` y `Tasks`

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

Pantallas incluidas:

- inbox de oportunidades con score, buckets, filtros operativos y orden por deadline o score
- detalle de tender con deadlines destacados, facts operativos, score con razones, alerts y tasks
- vista simple de alerts con filtro minimo y navegacion al tender
- vista simple de tasks con filtro minimo y cambio de estado cuando el backend lo permite

La UI se sirve desde la misma API en `http://localhost:8000/app/` para evitar complejidad extra de despliegue o CORS en este milestone.

Validacion manual real cerrada el 2026-04-08 sobre Docker local:

- `GET /api/v1/tenders` respondiendo `200` con datos vivos
- `GET /api/v1/alerts` respondiendo `200`
- `GET /api/v1/tasks` respondiendo `200`
- `/app/#/inbox` cargando en navegador headless con API conectada y tenders visibles
