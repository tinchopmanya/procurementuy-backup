# What Can I Test Now

Fecha base: 2026-04-14
Estado de validacion tecnica:
- `pytest -q` real ejecutado: `92 passed`
- validacion mas reciente post P-TAX: `94 passed`
- validacion mas reciente post P-ALERT: `96 passed`
- validacion mas reciente post P-DOCQA-LITE: `99 passed`
- validacion mas reciente post P-DOCQA-RICH: `101 passed`
- validacion mas reciente post P-DOCQA-STRUCTURED: `104 passed`
- validacion mas reciente post P-DOCQA-HYBRID-LITE: `106 passed`
- validacion mas reciente post P-DOCQA-SECTION-GROUNDING: `108 passed`

## Antes De Empezar

Prerequisitos:
- Docker Desktop
- puertos libres `8000`, `5432`, `7474`, `9000`, `9001`
- `.env` presente

Arranque recomendado:

```powershell
docker compose up --build
```

Si queres asegurar migraciones:

```powershell
docker compose run --rm api alembic upgrade head
```

URLs base:
- API: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`
- UI: `http://localhost:8000/app/`
- Product UI: `http://localhost:8000/product/`
- Neo4j Browser: `http://localhost:7474`
- MinIO Console: `http://localhost:9001`

Health checks utiles:

```powershell
Invoke-RestMethod http://localhost:8000/api/v1/health
Invoke-RestMethod http://localhost:8000/api/v1/health/db
Invoke-RestMethod http://localhost:8000/api/v1/health/neo4j
Invoke-RestMethod http://localhost:8000/api/v1/health/ui-version
```

## Dashboard Operativo / Nucleo

### 1. Inbox operativo

URL:
- `http://localhost:8000/app/#/inbox`

Que ves:
- listado de tenders
- score bucket
- deadlines
- counts de alerts y tasks
- acceso a tender detail

Que datos alimentan esta pantalla:
- `/api/v1/tenders`
- `/api/v1/alerts`
- `/api/v1/tasks`

De que parte del core sale:
- `tenders`
- `tender_scores`
- `alerts`
- `workflow_tasks`

Limitaciones actuales:
- no es una product surface separada
- no hay workspace por cliente
- filtros todavia son operativos, no de producto final

Prueba manual:
1. abrir `#/inbox`
2. confirmar que carga sin error general
3. usar busqueda
4. cambiar orden
5. abrir un tender desde la lista

### 2. Tender detail

URL:
- desde Inbox, click en un tender
- ruta hash esperada: `http://localhost:8000/app/#/tender/<tender_id>`

Que ves:
- datos basicos del tender
- documentos
- facts
- score
- alerts
- tasks
- lineage simple
- enrichment supplier cuando existe

Que datos alimentan esta pantalla:
- `/api/v1/tenders/{id}/documents`
- `/api/v1/tenders/{id}/facts`
- `/api/v1/tenders/{id}/score`
- `/api/v1/tenders/{id}/enrichment`
- `/api/v1/admin/tenders/{id}/lineage`

De que parte del core sale:
- documents
- document page text
- extracted facts
- scoring
- workflow
- enrichment procurement

Limitaciones actuales:
- sin contrato `product/tenders/{id}`
- mezcla detalle operativo y detalle de producto en una sola vista

Prueba manual:
1. abrir un tender desde Inbox
2. verificar que aparezcan documentos
3. abrir un documento PDF si existe
4. revisar facts y score reasons
5. revisar panel supplier evidence by document

### 3. Alerts

URL:
- `http://localhost:8000/app/#/alerts`

Que ves:
- alertas operativas listadas
- severidad
- navegacion al tender relacionado

Que datos alimentan esta pantalla:
- `/api/v1/alerts`

De que parte del core sale:
- `alerts`

Limitaciones actuales:
- no hay saved searches
- no hay alert profiles
- no hay delivery externo

Prueba manual:
1. abrir `#/alerts`
2. filtrar por severidad
3. buscar por texto
4. abrir un tender vinculado

### 4. Tasks

URL:
- `http://localhost:8000/app/#/tasks`

Que ves:
- workflow tasks
- estado
- cambio de status desde UI

Que datos alimentan esta pantalla:
- `/api/v1/tasks`
- `PATCH /api/v1/tasks/{id}`

De que parte del core sale:
- `workflow_tasks`

Limitaciones actuales:
- no hay asignacion por usuario
- no hay SLA
- no hay boundary de workspace

Prueba manual:
1. abrir `#/tasks`
2. filtrar por estado
3. cambiar estado de una task
4. confirmar que la UI refresca

### 5. Ops dashboard

URL:
- `http://localhost:8000/app/#/ops`

Que ves:
- KPIs de pipeline
- funnel
- descargas recientes
- descargas por origen
- descargas por tipo
- issues
- archivos pesados

Que datos alimentan esta pantalla:
- `/api/v1/admin/operations/summary`
- `/api/v1/admin/pipeline/funnel`
- `/api/v1/admin/downloads/recent`
- `/api/v1/admin/downloads/by-source`
- `/api/v1/admin/downloads/by-type`
- `/api/v1/admin/issues`

De que parte del core sale:
- ingestion runs
- documents
- text extraction
- facts
- scoring
- alerts
- tasks

Limitaciones actuales:
- no reemplaza source registry formal del roadmap v2
- no tiene score calibration dedicada

Prueba manual:
1. abrir `#/ops`
2. confirmar que las cards cargan
3. revisar tabla de descargas recientes
4. revisar issues
5. abrir tender detail desde lineage si aparece

### 6. Discovery / governance

URL:
- `http://localhost:8000/app/#/discovery`

Que ves:
- catalogo de datasets
- queue de descargas
- rechazados
- runs
- sources

Que datos alimentan esta pantalla:
- `/api/v1/discovery/catalog`
- `/api/v1/downloads/queue`
- `/api/v1/downloads/history`
- `/api/v1/downloads/runs`
- `/api/v1/downloads/rejected`
- `/api/v1/ingestion/sources`

De que parte del core sale:
- `dataset_catalog`
- `dataset_resource`
- `resource_priority_score`
- `download_decision`
- `download_run`

Limitaciones actuales:
- la queue reusable todavia esta acotada a procurement
- no hay score calibration formal guardada

Prueba manual:
1. abrir `#/discovery`
2. revisar queue y rejected
3. correr `Ejecutar queue`
4. correr `Recalcular score y decisiones`
5. volver a revisar history/runs

## Dashboard / Surface De Producto / Cliente

Estado real:
- hoy existe una product surface inicial separada del dashboard operativo
- vive en `/product/`
- consume solo `api/v1/product/*`

### 7. Product tender explorer

URL:
- `http://localhost:8000/product/#/tenders`

Que ves:
- listado paginado de tenders
- score bucket
- deadline
- organismo
- estado
- tipo de contratación
- filtros básicos
- facetas iniciales de `procurement_type`
- facetas iniciales de `org_hierarchy`
- estado honesto de `SICE` cuando no hay nodos todavía
- bloque persistente para:
  - preview de match count
  - guardar perfil simple
  - listar alert profiles
  - listar watches del workspace

Que datos alimentan esta pantalla:
- `/api/v1/product/tenders`
- `/api/v1/product/filters/options`
- `/api/v1/product/taxonomies/procurement_type/tree`
- `/api/v1/product/taxonomies/org_hierarchy/tree`
- `/api/v1/product/taxonomies/sice/tree`
- `/api/v1/product/alerts/profiles`
- `/api/v1/product/watches`
- `/api/v1/product/alerts/preview`

De que parte del core sale:
- contracts de producto sobre `tenders`, `tender_scores`, documents y facts básicos

Limitaciones actuales:
- `source_url` del tender no está disponible hoy en contrato
- `org_hierarchy` hoy es flat por organismo; no baja a inciso/UE
- `SICE` puede venir con `nodes=[]` y la UI lo muestra sin inventar facetas
- ya existe un slice mínimo de saved searches/alert profiles/watches en `/product/`
- sigue faltando delivery real y configuración más rica

Prueba manual:
1. abrir `#/tenders` dentro de `/product/`
2. aplicar filtros por organismo, tipo y estado
3. usar facetas de `procurement_type`
4. usar facetas de `org_hierarchy`
5. confirmar que `SICE` se muestra con degradación honesta si no hay nodos
6. usar búsqueda por texto
7. cambiar página
8. abrir un tender
9. en el sidebar, ejecutar preview del filtro actual
10. guardar un perfil simple
11. confirmar que aparece en la lista del workspace

### 8. Product tender detail

URL:
- `http://localhost:8000/product/#/tender/<external_id>`

Que ves:
- título
- organismo
- fechas principales
- score
- documentos asociados
- bloque evidence-first
- panel `Document Q&A y summary`
- rank, seccion y tipo de evidencia cuando aplica
- items si el contrato los expone
- link a supplier profile cuando el contrato trae `supplier_summary`

Que datos alimentan esta pantalla:
- `/api/v1/product/tenders/{id}`
- `/api/v1/product/documents/{id}/summary`
- `/api/v1/product/documents/{id}/ask`

De que parte del core sale:
- contract de producto desacoplado del dashboard operacional

Limitaciones actuales:
- `source_url` puede venir vacío y se muestra honestamente como no disponible
- items pueden venir vacíos si el backend aún no los expone para ese tender
- si el tender no tiene supplier resuelto con evidencia suficiente, no aparece navegación a supplier profile
- el Q&A documental es single-turn y lexical/simple

Prueba manual:
1. abrir un tender desde el explorer
2. verificar score, fechas y metadata base
3. revisar documentos y estado de parseo
4. abrir summary de un documento
5. hacer una pregunta simple sobre ese documento
6. confirmar que aparecen snippets y paginas trazables
7. probar una pregunta sin soporte suficiente y validar el estado honesto
8. si aparece supplier vinculado, abrir el supplier profile
9. volver al explorer

### 9. Document Q&A y summary evidence-first

URL:
- `http://localhost:8000/product/#/tender/<external_id>`

Que ves:
- selector simple por documento
- boton `Abrir summary`
- textarea para pregunta puntual
- respuesta con snippets y paginas
- rank, score, source, tipo de evidencia, seccion y ventana de grounding cuando el ranking puede explicarlo
- `segment_id` y rango de pagina cuando la evidencia viene de la capa persistida
- `match_signals` cuando el retrieval híbrido puede explicar por qué quedó arriba
- `grounding_group_id` y `grounding_reason` cuando la evidencia queda anclada a una seccion/rango
- estado de evidencia insuficiente cuando no alcanza el soporte

Que datos alimentan esta pantalla:
- `GET /api/v1/product/documents/{id}/summary`
- `POST /api/v1/product/documents/{id}/ask`

De que parte del core sale:
- `document_page_text`
- `extracted_fact`
- `document_segments`
- metadata documental ya persistida

Limitaciones actuales:
- no hay chat multi-turn
- no hay OCR nuevo
- no hay dependencia obligatoria de proveedor LLM pago
- la deteccion de seccion sigue siendo heuristica
- no hay embeddings ni vector DB; el híbrido sigue siendo liviano y determinístico
- el grounding por seccion/rango sigue siendo conservador y puede degradar a insuficiente si el soporte queda aislado

### 10. Reproceso de segmentos documentales

Comando:

```powershell
docker compose exec -T api python -m worker.jobs.extract_document_segments --limit 20
```

Que hace:
- toma `document_page_text`
- detecta headings/secciones heuristicas
- persiste `document_segments`
- deja base reusable para `summary` y `ask`

Prueba manual:
1. abrir un tender con documentos parseados
2. hacer click en `Abrir summary`
3. verificar que el summary usa hechos/snippets del documento
4. preguntar por un dato visible en el documento
5. verificar paginas, snippets y confianza
6. preguntar algo no soportado por el documento
7. confirmar el mensaje `No hay evidencia suficiente en este documento para responder esa pregunta.`

### 10. Suppliers

URL:
- `http://localhost:8000/product/#/supplier/<rut>`

Que ves:
- identidad base
- estado RUPE / DGI / BCU cuando aplica
- awards history resumida
- organismos frecuentes
- notas honestas de cobertura

Que datos alimentan esta pantalla:
- `/api/v1/product/suppliers/{rut}/profile`

De que parte del core sale:
- `suppliers`
- `supplier_award_history`
- tender enrichment agregado
- contract de producto desacoplado del shell operacional

Limitaciones actuales:
- no existe supplier search general en `/product/`
- `top_rubros` queda vacío si no hay taxonomía product-grade real
- `BCU` se muestra como no disponible en el contrato actual

Prueba manual:
1. abrir un tender dentro de `/product/`
2. si existe supplier vinculado, entrar al link del supplier
3. verificar RUPE / DGI / BCU
4. revisar awards y organismos frecuentes
5. confirmar que la pantalla sigue dentro de `/product/` y no usa endpoints legacy

### 11. Watches y alert profiles de producto

URL:
- `http://localhost:8000/product/#/tenders`
- `http://localhost:8000/product/#/tender/<external_id>`

Que ves:
- formulario simple para guardar la búsqueda actual
- preview de match count
- lista de alert profiles guardados del workspace
- creación y remoción de watch desde tender detail
- lista de watches del workspace

Que datos alimentan esta pantalla:
- `/api/v1/product/alerts/profiles`
- `/api/v1/product/watches`
- `/api/v1/product/alerts/preview`

De que parte del core sale:
- `workspaces`
- `workspace_members`
- `saved_searches`
- `alert_profiles`
- `tender_watches`

Limitaciones actuales:
- no hay notifier real ni delivery externo
- no hay login UI pesada
- el aislamiento queda acotado al carril persistente de producto y no al dominio legacy completo

Prueba manual:
1. en `#/tenders`, aplicar un filtro
2. hacer click en `Previsualizar`
3. guardar el perfil
4. confirmar que queda listado
5. abrir un tender y crear watch
6. volver al explorer y verificar el watch en la lista
7. quitar watch y borrar el perfil

## Jobs Y Flujos Que Ya Podes Probar

### Ingesta ARCE current calls

```powershell
docker compose exec -T api ingest_arce_current_calls --start-date 2026-03-29 --end-date 2026-04-07
```

### Descarga documental

```powershell
docker compose exec -T api fetch_tender_documents --limit 20
```

### Extraccion de texto

```powershell
docker compose exec -T api extract_document_text --limit 80
```

### Extraccion estructurada

```powershell
docker compose exec -T api extract_structured_facts --limit 80
```

### Discovery / governance

```powershell
docker compose exec -T api discover_resources
docker compose exec -T api probe_resources --limit 7
docker compose exec -T api score_resources
docker compose exec -T api decide_download
docker compose exec -T api execute_download_queue --limit 10
```

### Enrichment procurement

```powershell
docker compose exec -T api sync_rupe_snapshot
docker compose exec -T api sync_dgi_certificate_status --limit 10
docker compose exec -T api sync_bcu_fx_rates
docker compose exec -T api sync_tcr_resolutions
docker compose exec -T api sync_arce_awards_history
```

## Lo Que No Podes Probar Todavia Porque No Existe

- auth / login real
- workspace por cliente
- product surface separada
- endpoints `api/v1/product/*`
- graph real
- hybrid search
- saved searches / watches / alert profiles

## Comando De Validacion Rapida Del Repo

```powershell
pytest -q
```

Resultado validado en esta auditoria:
- `99 passed`
