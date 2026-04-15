# ROADMAP STATUS

Fecha de actualizacion: 2026-04-14

## Referencia vigente

El roadmap maestro vigente para este repo es `roadmap_master_uy_public_sector_core_2026-04-13_v2_consolidated.md`.

Este archivo de status se mantiene como vista operativa resumida y debe interpretarse alineado a esa referencia maestra.

Drift relevante contra roadmap v2 al iniciar M8:

- el repo real estaba mas avanzado en `procurement_uy` que en boundary reusable de plataforma
- la UI operacional existente seguia siendo la unica surface visible; no existia `product surface` separada ni contratos `api/v1/product/*`
- no existian `workspace`, `workspace_member` ni `user_preference`
- `README.md` y este archivo seguian referenciando el roadmap 2026-03-29 como referencia principal
- Neo4j seguia presente como infraestructura/proyeccion futura, no como capacidad operativa real
- el siguiente foco natural ya no era otro `M7.x`, sino `M8 - Boundary + Workspace/Auth foundation + Product API contracts`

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
Milestone 7: operativo endurecido con awards history soberana inicial, supplier link conservador, acquisition de supplier evidence, extraction legacy/archive, promotion a strong facts, linker-grade hardening, tax-id extraction tabular, adjudication evidence targeting, source metadata surfacing, metadata-driven prioritization y adjudication resolution discrimination en llamados vigentes (M7.12)
Milestone 8: completado - boundary de plataforma, foundation minima de workspace/auth y contratos `api/v1/product/*`
Milestone 9: completado - primera product surface procurement separada de `/app/` y consumiendo solo `api/v1/product/*`
P-SUP: completado - supplier profile usable en `/product/`, consumiendo solo contratos `api/v1/product/*`
P-TAX: completado - taxonomias y faceting inicial en `/product/`, consumiendo solo contratos `api/v1/product/*`
P-ALERT: completado - saved searches, watches y alert profiles iniciales en `/product/`, usando foundation de workspace
P-DOCQA-LITE: completado - summary y Q&A documental evidence-first en `/product/`, sin dependencia obligatoria de APIs pagas ni endpoints legacy
P-DOCQA-RICH: completado - retrieval/ranking documental mejorado en `/product/`, manteniendo evidencia-first y compatibilidad de contrato
P-DOCQA-STRUCTURED: completado - segmentos y secciones documentales persistidos y reutilizados por producto
P-DOCQA-HYBRID-LITE: completado - retrieval híbrido liviano sobre segmentos persistidos, facts y fallback por pagina
Dashboard/Product v2 parallel surface: completado - copias paralelas en `/app-v2/` y `/product-v2/` para experimentar UX/UI sin tocar dashboards originales ni contratos reales
Dashboard/Product v2 validation: parcial en cloud actual - checks estaticos y de rutas declaradas cerrados; validacion runtime con `fastapi.testclient` depende de entorno Python 3.12 + extras dev (`httpx`)
Dashboard/Product v2 UX/UI: mejorado sobre superficies paralelas - lectura B2B premium, jerarquía de score/riesgo/evidencia reforzada y originales `/app/` + `/product/` intactos
Dashboard/Product v2 UX funcional: completado en superficies paralelas - estados explícitos (loading/empty/error/no-documents/no-evidence/partial-extraction), contexto listado->detalle persistido por hash y sorting operativo en explorer
Dashboard/Product v2 evidence-first: mejorado - agrupación operativa de evidencia, metadata más legible y quick-jumps por sección en tender detail de producto
Dashboard/Product v2 decision workspace: completado - tender detail con decision sugerida, cobertura documental, faltantes importantes, snapshot supplier/histórico y siguientes acciones evidence-first
Dashboard/Product v2 QA harness: completado - escenarios demo explícitos por query/hash (`complete`, `incomplete`, `partial-extraction`, `no-documents`, `no-evidence`, `empty`, `error`) con banner visible y fetch real como default
Dashboard/Product v2 smoke tests: completado (base mínima) - smoke browser/runtime sobre escenarios demo clave de `/app-v2/` y `/product-v2/`, reproducibles localmente y desacoplados del backend cambiante
Dashboard/Product v2 adapters/view-models: completado (lite) - normalización reusable para live+demo en list/detail/document/evidence/filtros, reduciendo acoplamiento de UI a payloads crudos
v2 visual upgrade: completado - refresh visual dark premium en `/app-v2/` y `/product-v2/` con mejor jerarquia ejecutiva sin alterar superficies originales
graph v1 visual procurement view: completado - nueva superficie `/graph-v1/` con force-directed graph interactivo estilo Obsidian (physics, drag, zoom/pan, focus por vecindad y panel de detalle)
graph adapters/contract scaffold: completado - capa `GraphV1Adapters` + demo centralizado con contrato endpoint-ready `{nodes, edges}`
graph v1 live endpoint mínimo: completado - `GET /api/v1/graph/procurement` read-only desde Postgres con filtros simples y `meta.source=postgres`
graph live service-level tests: completado - cobertura directa de `GraphQueryService` sin `httpx/TestClient` para contrato, filtros, vacío, deduplicación y defaults
graph v1 deep-linking and navigation controls: completado - integración de links contextuales desde `/app-v2/` y `/product-v2/`, foco por query params y controles UX de exploración en `/graph-v1/`
graph v1 focus form and shareable filters: completado - panel compacto en `/graph-v1/` para editar `ocid`, `tender_id`, `supplier_rut`, `org_id`, `limit` y `depth`, con acciones `Aplicar`, `Limpiar`, `Recargar` y `Copiar link` sincronizadas con query params
graph v1 UX/UI redesign: completado - cabecera minima, rail izquierdo operativo, canvas mas limpio con zoom flotante y panel derecho tipo properties para lectura profesional del subgrafo
P-DOCQA-SECTION-GROUNDING: completado - grounding más estable por seccion/rango sobre documentos segmentados

## Siguiente foco vigente

El foco siguiente ya no es `M7.x`.

El foco vigente despues de P-DOCQA-SECTION-GROUNDING pasa a ser:
- rollout incremental de tenancy/workspace sobre features user-facing nuevas
- o un slice posterior de `P-DOCQA` solo si sigue conservador y no obliga costo externo

No conviene volver a rehacer arquitectura base ya cerrada en M8.

Estado adicional vigente: existe una via paralela v2 para dashboard y product surface, pensada para iteracion UX/UI sin afectar `/app/` ni `/product/`.
## P-DOCQA-SECTION-GROUNDING

Objetivo: mejorar el grounding de `summary` y `ask` por seccion/rango sobre la base ya segmentada, para bajar fragilidad heuristica y preferir evidencia mejor anclada.

Implementado en P-DOCQA-SECTION-GROUNDING:

- grounding por seccion/rango:
  - agrupacion de segmentos vecinos por `section_label` y rango corto de paginas
  - priorizacion de ventanas coherentes cuando la respuesta necesita contexto cercano
  - facts concretos con herencia de grounding cuando tienen soporte local
  - penalizacion de evidencia aislada o desanclada
- payload enriquecido sin romper compatibilidad:
  - `grounding_group_id`
  - `page_window`
  - `section_confidence`
  - `grounding_reason`
  - `support_span`
- mejora visible en `/product/`:
  - evidencias con ventana de grounding
  - grupo y razon de grounding visibles
  - mejor explicacion de insuficiencia cuando el soporte queda aislado

Validacion de P-DOCQA-SECTION-GROUNDING:

- `pytest tests/test_product_api.py tests/test_product_web_ui.py -q`
- resultado: `23 passed`
- `pytest -q`
- resultado: `108 passed`
- validacion minima en Docker:
  - `docker compose up -d --build api`
  - `docker compose exec -T api alembic upgrade head`
  - `docker compose exec -T api python -m worker.jobs.extract_document_segments --limit 20`
  - `GET /product/` -> `200`
  - `GET /api/v1/product/tenders?per_page=1` -> `200`
  - `GET /api/v1/product/documents/{id}/summary` -> `200`
  - `POST /api/v1/product/documents/{id}/ask` -> `200`

Limites abiertos despues de P-DOCQA-SECTION-GROUNDING:

- el grounding sigue siendo heuristico, aunque ahora es mas estable y explicable
- sigue sin embeddings, vector DB ni providers externos obligatorios
- en documentos con estructura pobre o secciones ambiguas, la respuesta puede degradar a insuficiente por diseno

## P-DOCQA-HYBRID-LITE

Objetivo: mejorar el retrieval/ranking de `summary` y `ask` sobre la capa persistida de `document_segments`, combinando señales lexicales, estructurales y facts sin volver obligatorios embeddings, vector DB ni proveedores externos.

Implementado en P-DOCQA-HYBRID-LITE:

- ranking híbrido liviano:
  - mezcla explícita de overlap lexical, `document_segments`, `extracted_fact` y `document_page_text`
  - priorización razonable y explicable de capas:
    - `document_segments`
    - `extracted_fact`
    - `document_page_text` como fallback
  - bonus por `segment_type`, `section_label`, rango de pagina corto y headings/secciones relevantes
  - penalización de evidencia genérica o ruidosa
- payload enriquecido sin romper compatibilidad:
  - `retrieval_score`
  - `match_signals`
  - `segment_source`
  - `insufficient_evidence_reason` más preciso
- mejora visible en `/product/`:
  - evidencia mejor ordenada
  - score y source visibles
  - trazabilidad de por qué un snippet quedó arriba

Validacion de P-DOCQA-HYBRID-LITE:

- `pytest tests/test_product_api.py tests/test_product_web_ui.py -q`
- resultado: `21 passed`
- `pytest -q`
- resultado: `106 passed`
- validacion minima en Docker:
  - `docker compose up -d --build api`
  - `docker compose exec -T api alembic upgrade head`
  - `docker compose exec -T api python -m worker.jobs.extract_document_segments --limit 20`
  - `GET /product/` -> `200`
  - `GET /api/v1/product/tenders?per_page=1` -> `200`
  - `GET /api/v1/product/documents/{id}/summary` -> `200`
  - `POST /api/v1/product/documents/{id}/ask` -> `200`

Limites abiertos despues de P-DOCQA-HYBRID-LITE:

- sigue sin embeddings ni vector DB
- el ranking sigue siendo heurístico aunque ya más estable y explicable
- si un documento no trae soporte suficiente, la degradación sigue siendo conservadora por diseño

## P-DOCQA-STRUCTURED

Objetivo: materializar una capa reusable de segmentos/secciones documentales persistidos, para que `summary` y `ask` no dependan solo de heuristicas runtime.

Implementado en P-DOCQA-STRUCTURED:

- persistencia nueva:
  - tabla `document_segments`
  - asociada a `document_id`
  - `page_from` / `page_to`
  - `segment_order`
  - `segment_type`
  - `section_label`
  - `text_content`
  - `metadata_json`
- reproceso/job nuevo:
  - `extract_document_segments`
  - consume `document_page_text`
  - detecta headings/secciones heuristicas
  - materializa segmentos `section_heading`, `page_segment` y `page_excerpt`
  - es reproducible e idempotente
- integracion con producto:
  - `GET /api/v1/product/documents/{id}/summary`
  - `POST /api/v1/product/documents/{id}/ask`
  - usan primero segmentos persistidos cuando existen
  - conservan fallback honesto
- payload enriquecido sin romper compatibilidad:
  - `segment_id`
  - `segment_type`
  - `page_from`
  - `page_to`

Validacion de P-DOCQA-STRUCTURED:

- `pytest tests/test_document_text.py tests/test_product_api.py tests/test_product_web_ui.py tests/test_migrations.py -q`
- resultado: `31 passed`
- `pytest -q`
- resultado: `104 passed`
- validacion minima en Docker:
  - `docker compose up -d --build api`
  - `docker compose exec -T api alembic upgrade head`
  - `docker compose exec -T api python -m worker.jobs.extract_document_segments --limit 20`
  - `GET /product/` -> `200`
  - `GET /api/v1/product/tenders?per_page=1` -> `200`
  - `GET /api/v1/product/documents/{id}/summary` -> `200`
  - `POST /api/v1/product/documents/{id}/ask` -> `200`

Limites abiertos despues de P-DOCQA-STRUCTURED:

- la seccion detectada sigue siendo heuristica
- la tabla persistida no reemplaza todavia un parser documental semanticamente rico
- sigue sin embeddings ni vector DB

## P-DOCQA-RICH

Objetivo: mejorar retrieval y ranking documental dentro del mismo boundary de P-DOCQA-LITE, sin convertirlo en chat pesado ni depender obligatoriamente de APIs pagas.

Implementado en P-DOCQA-RICH:

- retrieval mejorado:
  - segmentacion liviana por pagina
  - heuristicas de seccion/heading
  - mezcla ponderada de `extracted_fact`, seccion detectada, segmentos y excerpt de pagina
  - penalizacion de snippets demasiado genericos
- reranking deterministico:
  - overlap lexical mas rico
  - preferencia explicita por facts cuando la pregunta apunta a entidad concreta
  - bonus por seccion relevante y evidencia estructural
- payload enriquecido sin romper compatibilidad:
  - `evidence_rank`
  - `section_label`
  - `evidence_type`
  - `insufficient_evidence_reason`
- mejora visible en `/product/`:
  - summary mas ordenado
  - evidencia con rank, seccion y tipo
  - ask con mejor explicabilidad del ranking

Validacion de P-DOCQA-RICH:

- `pytest tests/test_product_api.py tests/test_product_web_ui.py -q`
- resultado: `18 passed`
- `pytest -q`
- resultado: `101 passed`
- validacion minima en Docker:
  - `docker compose up -d --build api`
  - `docker compose exec -T api alembic upgrade head`
  - `GET /product/` -> `200`
  - `GET /api/v1/product/tenders?per_page=1` -> `200`
  - `GET /api/v1/product/documents/{id}/summary` -> `200`
  - `POST /api/v1/product/documents/{id}/ask` -> `200`

Limites abiertos despues de P-DOCQA-RICH:

- sigue sin embeddings ni hybrid search
- la deteccion de secciones es heuristica y no reemplaza una estructura documental formal
- la respuesta sigue siendo single-turn y conservadora

## P-DOCQA-LITE

Objetivo: abrir summary y Q&A documental usable en `/product/`, apoyado en evidencia ya existente y sin depender de OCR nuevo, endpoints legacy ni gasto obligatorio en APIs externas.

Implementado en P-DOCQA-LITE:

- endpoints nuevos:
  - `GET /api/v1/product/documents/{id}/summary`
  - `POST /api/v1/product/documents/{id}/ask`
- payload estable de producto:
  - summary con `key_facts`
  - answer con `evidence`
  - snippets y paginas trazables en la respuesta documental
- backend deterministic-first:
  - retrieval sobre `document_page_text`
  - priorizacion de `extracted_fact`
  - respuestas honestas cuando no hay soporte suficiente
- scope UI en `/product/`:
  - abrir summary por documento desde tender detail
  - preguntar sobre un documento puntual
  - ver snippets, paginas, loading, empty, error e insufficient evidence states honestos
- boundary preservado:
  - la UI sigue consumiendo solo `api/v1/product/*`
  - no se reutilizan payloads legacy del dashboard operacional

Validacion de P-DOCQA-LITE:

- `pytest tests/test_product_api.py tests/test_product_web_ui.py -q`
- resultado: `16 passed`
- `pytest -q`
- resultado: `99 passed`
- validacion minima en Docker:
  - `docker compose up -d --build api`
  - `docker compose exec -T api alembic upgrade head`
  - `GET /product/` -> `200`
  - `GET /api/v1/product/tenders?per_page=1` -> `200`
  - `GET /api/v1/product/documents/aa974166-39aa-4af0-9470-69e9da9c8cce/summary` -> `200`
  - `POST /api/v1/product/documents/aa974166-39aa-4af0-9470-69e9da9c8cce/ask` -> `200`
  - verificacion adicional sobre documento parseado:
    - `GET /api/v1/product/documents/8379c3a1-fc71-4456-9024-d50c860d44f4/summary` -> `200` con `4 key_facts`
    - `POST /api/v1/product/documents/8379c3a1-fc71-4456-9024-d50c860d44f4/ask` -> `200`

Limites abiertos despues de P-DOCQA-LITE:

- el retrieval sigue siendo lexical/simple; no hay hybrid search ni embeddings
- el summary sigue siendo deterministic-first y conservador; no intenta synthesis libre
- cuando la pregunta no matchea evidencia suficiente, la respuesta se degrada a insuficiente con snippets visibles

## P-ALERT

Objetivo: abrir el primer slice persistente de producto sobre la foundation minima de workspace/auth de M8, sin mezclar `/product/` con la consola operacional.

Implementado en P-ALERT:

- endpoints nuevos:
  - `GET /api/v1/product/alerts/profiles`
  - `POST /api/v1/product/alerts/profiles`
  - `DELETE /api/v1/product/alerts/profiles/{id}`
  - `GET /api/v1/product/watches`
  - `POST /api/v1/product/watches`
  - `DELETE /api/v1/product/watches/{id}`
  - `POST /api/v1/product/alerts/preview`
- persistencia minima nueva:
  - `saved_searches`
  - `alert_profiles`
  - `tender_watches`
- scope funcional en `/product/`:
  - guardar el filtro actual como perfil simple
  - previsualizar match count actual
  - listar perfiles guardados del workspace
  - crear y quitar watch sobre un tender
  - listar watches del workspace

Boundary y tenancy minima:

- se usa `workspace_id` siempre
- se asocia `workspace_member_id` cuando el contexto actual lo tiene
- no se promete aislamiento completo del dominio legacy; el slice persistente queda acotado al carril de producto

Validacion de P-ALERT:

- `pytest tests/test_product_api.py tests/test_product_web_ui.py tests/test_migrations.py tests/test_web_ui.py -q`
- resultado: `20 passed`
- `pytest -q`
- resultado: `96 passed`
- validacion minima en Docker:
  - `docker compose up -d --build api`
  - `docker compose exec -T api alembic upgrade head`
  - `GET /product/` -> `200`
  - `GET /api/v1/product/alerts/profiles` -> `200`
  - `POST /api/v1/product/alerts/preview` -> `200`
  - `POST /api/v1/product/alerts/profiles` -> `201`
  - `POST /api/v1/product/watches` -> `201`
  - `DELETE` de los elementos creados de prueba -> `204`

Limites abiertos despues de P-ALERT:

- no hay scheduler/notifier real; `channels` queda persistido pero no ejecutado
- no existe login UI pesada ni membresia avanzada
- el match count de preview usa el estado actual del explorer; no dispara notificaciones reales todavia

## P-TAX

Objetivo: abrir taxonomias y faceting inicial utiles para la surface de producto sin mezclar `/product/` con la consola operacional.

Implementado en P-TAX:

- endpoint nuevo:
  - `GET /api/v1/product/taxonomies/{type}/tree`
- tipos soportados inicialmente:
  - `procurement_type`
  - `org_hierarchy`
  - `sice`
- shape estable:
  - `{ nodes: [{ id, code, label, parent_id, children_count }] }`
- faceting inicial en `/product/`:
  - chips de `procurement_type`
  - chips de `org_hierarchy`
  - bloque visible de `sice` con degradacion honesta cuando no hay base suficiente
- la UI sigue consumiendo solo:
  - `GET /api/v1/product/tenders`
  - `GET /api/v1/product/tenders/{id}`
  - `GET /api/v1/product/filters/options`
  - `GET /api/v1/product/suppliers/{rut}/profile`
  - `GET /api/v1/product/taxonomies/{type}/tree`

Degradacion honesta actual:

- `procurement_type` sale de datos reales ya disponibles y es util hoy
- `org_hierarchy` todavia no tiene inciso/UE materializados; se expone como nodos flat por organismo
- `sice` devuelve `nodes=[]` mientras no exista una base suficientemente confiable en el contrato actual

Validacion de P-TAX:

- `pytest tests/test_product_api.py tests/test_product_web_ui.py tests/test_web_ui.py -q`
- resultado: `17 passed`
- `pytest -q`
- resultado: `94 passed`
- validacion manual minima en Docker:
  - `docker compose up -d --build api`
  - `docker compose exec -T api alembic upgrade head`
  - `GET /product/` -> `200`
  - `GET /api/v1/product/taxonomies/procurement_type/tree` -> `200`
  - `GET /api/v1/product/taxonomies/sice/tree` -> `200` con `nodes=[]`

Limites abiertos despues de P-TAX:

- `org_hierarchy` todavia no baja a inciso/unidad ejecutora
- `sice` sigue sin taxonomia explotable real en producto
- todavia no hay saved searches, watches ni alert profiles

## P-SUP

Objetivo: llevar supplier enrichment al carril de producto sin usar endpoints ni payloads legacy de la UI operacional.

Implementado en P-SUP:

- endpoint nuevo y estable:
  - `GET /api/v1/product/suppliers/{rut}/profile`
- extension formal de `GET /api/v1/product/tenders/{id}` con:
  - `supplier_summary`
- nueva ruta de producto en `/product/`:
  - `#/supplier/<rut>`
- navegacion desde tender detail a supplier profile cuando existe supplier resuelto con evidencia suficiente
- cards de producto para:
  - identidad base
  - RUPE / DGI / BCU con degradacion honesta
  - awards history resumida
  - organismos frecuentes
  - cobertura / evidencia
- manejo honesto de limites abiertos:
  - `top_rubros` queda vacio cuando no hay taxonomia supplier-grade real
  - `BCU` queda como `not_available` en el contrato actual
  - si tender detail no trae `supplier_summary`, la UI no fuerza navegacion ni consulta legacy

Validacion de P-SUP:

- `pytest tests/test_product_api.py tests/test_product_web_ui.py tests/test_web_ui.py -q`
- resultado: `15 passed`
- `pytest -q`
- resultado: `92 passed`
- validacion manual minima en Docker:
  - `docker compose up -d --build api`
  - `docker compose exec -T api alembic upgrade head`
  - `GET /product/` -> `200`
  - `GET /api/v1/product/tenders?per_page=1` -> `200`
  - `GET /api/v1/product/tenders/arce-current-calls:1330782` -> `200`
  - `GET /api/v1/product/suppliers/0000097476/profile` -> `200`

Drift / limites abiertos despues de P-SUP:

- no existe todavia supplier search general en la product surface
- `top_rubros` sigue esperando taxonomia product-grade real y no reutiliza categorias operativas
- tenancy/workspace existe como foundation, pero no como rollout completo sobre features persistentes de producto

## Milestone 8

Objetivo: ejecutar `Boundary + Workspace/Auth foundation + Product API contracts` sin rehacer el vertical actual ni mezclar producto con la UI operacional.

Implementado en M8:

- tablas nuevas:
  - `workspaces`
  - `workspace_members`
  - `user_preferences`
- foundation minima de tenancy por `workspace`
- roles iniciales:
  - `admin`
  - `member`
  - `viewer`
- contexto de desarrollo y tests por headers desacoplados:
  - `X-Workspace-Slug`
  - `X-Auth-Provider`
  - `X-Auth-Subject`
  - `X-Auth-Email`
  - `X-Auth-Display-Name`
- bootstrap local simple de workspace/member por defecto sin forzar login UI ni auth pesada
- endpoints nuevos y separados de la capa operacional:
  - `GET /api/v1/product/tenders`
  - `GET /api/v1/product/tenders/{id}`
  - `GET /api/v1/product/filters/options`
- schemas y servicios de producto separados de los payloads legacy del dashboard operacional

No implementado todavia en M8:

- login UI
- auth social
- RLS real
- `saved_search`, `tender_watch`, `alert_profile`
- nueva `product surface`

Validacion de M8:

- `pytest -q` -> `87 passed`
- `docker compose run --rm api alembic upgrade head` ejecutado en PostgreSQL del stack local

Drift que sigue abierto despues de M8:

- la `product surface` todavia no existia al cierre de M8; eso quedo resuelto luego en M9
- el vertical sigue mas maduro que el core reusable general
- Neo4j y graph siguen fuera del camino operativo

## Milestone 9

Objetivo: abrir la primera `product surface procurement` usable, separada de `/app/`, mas limpia visualmente y consumiendo solo contratos `api/v1/product/*`.

Implementado en M9:

- nueva surface de producto servida por la API en:
  - `/product`
  - `/product/`
  - `/product/index.html`
- explorer de tenders con:
  - paginacion
  - filtros basicos
  - loading, empty y error states
  - metadata visible: organismo, deadline, estado, tipo, score bucket y documentos
- tender detail evidence-first con:
  - titulo
  - organismo
  - fechas principales
  - score visible
  - documentos asociados
  - items del contrato cuando existan
  - source URL visible como `no disponible` cuando el contrato no la expone
- navegacion separada de la UI operacional actual
- sin uso de endpoints legacy:
  - no usa `/api/v1/tenders`
  - no usa `/api/v1/alerts`
  - no usa `/api/v1/tasks`
  - no usa `/api/v1/admin/*`
  - no usa `/api/v1/discovery/*`

Decision de implementacion en M9:

- se eligio servir la nueva surface desde la misma API para no meter complejidad de deploy
- se la separo fisicamente en `apps/product_web`
- se la separo funcionalmente en `/product/`
- la UI operacional existente en `/app/` quedo intacta

Validacion de M9:

- `pytest tests/test_product_api.py tests/test_product_web_ui.py tests/test_web_ui.py -q`
- `13 passed`
- `pytest -q`
- `90 passed`

Limites abiertos despues de M9:

- aun no existe supplier profile nuevo dentro de la product surface
- aun no existe taxonomia/faceting mas rica
- tenancy existe como foundation, pero no como boundary completo sobre features user-facing persistentes
- no hay doc Q&A ni saved searches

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
- `/app/` actualizado con `APP_VERSION=2026-04-13-m7.11-prioritization-1`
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
- validacion M7.12:
  - fix obligatorio previo:
    - `APP_VERSION` actualizado a `2026-04-13-m7.11-prioritization-1`
    - `tests/test_web_ui.py` actualizado para `GET /api/v1/health/ui-version` y `window.__APP_VERSION__`
  - cambio funcional:
    - `classify_document_targeting(...)` ahora separa `real_adjudication` de `prorroga_ampliacion_modificacion`, `aprobacion_pliego_o_llamado`, `aclaracion_o_circular`, `resolution_generic` y `generic_formulario`
    - la prioridad efectiva de `extract_document_text`, `extract_structured_facts` y `supplier_evidence_documents` usa esa discriminacion fina
    - Discovery, Ops y tender enrichment exponen `resolution_classification` y `resolution_reason`
  - surfaced nuevo:
    - `GET /api/v1/downloads/queue` devuelve `resolution_classification` y `resolution_reason`
    - `GET /api/v1/tenders/{id}/enrichment` devuelve `resolution_classification`, `resolution_reason` y `targeting_entry_resolution_classification`
    - `GET /api/v1/admin/operations/summary` agrega `documents_administrative_resolution_like`
  - tests en verde:
    - `pytest tests/test_web_ui.py tests/test_discovery.py tests/test_admin.py tests/test_document_text.py tests/test_structured_facts.py tests/test_enrichment.py -q`
    - resultado: `46 passed`
  - validacion viva:
    - `docker compose up -d --build api worker`
    - `docker compose exec -T api alembic current` -> `20260413_0015 (head)`
    - `docker compose exec -T api python -m worker.jobs.extract_document_text --limit 80` -> `documents_seen=80`, `documents_extracted=75`, `pages_written=618`
    - `docker compose exec -T api python -m worker.jobs.extract_structured_facts --limit 80` -> `documents_seen=80`, `facts_written=87`
    - `GET /api/v1/health/ui-version` devuelve `2026-04-13-m7.11-prioritization-1`
    - `GET /api/v1/admin/operations/summary` devuelve `documents_adjudication_candidates=0`, `documents_administrative_resolution_like=670`, `documents_with_archive_entry_metadata=8`
    - `GET /api/v1/tenders/arce-current-calls:1307102/enrichment` expone `resolution_classification=aclaracion_o_circular`, `resolution_reason=nombre/titulo sugiere circular` y `targeting_entry_resolution_classification=aclaracion_o_circular`
  - conclusion honesta:
    - M7.12 reduce la ambiguedad entre adjudicacion real y resoluciones/documentos administrativos parecidos
    - la mejora observada viene de discriminacion y seleccion, no de matching mas laxo
    - la fuente viva reciente sigue trayendo muy poca adjudicacion con `RUT` explicito; no hubo salto visible aun en `award_supplier_tax_id`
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
- M7.12 agrega regresiones para `APP_VERSION` vigente y para clasificacion fina de adjudicacion real vs prorroga/aprobacion/aclaracion/pliego en discovery, ops, tender enrichment y prioridades documentales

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
- aun con M7.12, la discriminacion fina evita inflar resoluciones administrativas como si fueran adjudicacion real, pero no puede inventar adjudicaciones utiles cuando el llamado reciente solo publica circulares, prorrogas o aprobaciones sin identidad supplier explicita

Riesgos o ajustes detectados y cerrados durante la recuperacion:

- `GET /api/v1/suppliers` fallaba con `KeyError` para suppliers RUPE sin actividad asociada; se corrigio para que el listado soporte proveedores con `tender_count=0`
- la consola de RUPE no siempre reflejo bien el primer backfill vivo; se confirmo el estado real revisando PostgreSQL y la API del supplier

## Siguiente foco recomendado

Atacar ahora los lotes ya priorizados con targeting mas fino por resolucion/adjudicacion real: usar `source_link_context`, `archive_entry_summaries` y buckets efectivos para separar mejor resoluciones de prorroga/aprobacion de llamado vs adjudicaciones con identidad supplier. El siguiente salto de valor ya no es priorizar mejor en general, sino convertir esa mejor seleccion en mas `award_supplier_tax_id` reales sin relajar matching.
