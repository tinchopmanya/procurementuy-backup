# Auditoría de ProcurementUY como núcleo reusable

Fecha de auditoría: 2026-04-16

Base de evidencia de esta auditoría:

- inspección directa del repo local
- validación runtime sobre `http://localhost:8000`
- lectura de `README.md`, `ROADMAP_STATUS.md`, rutas FastAPI, servicios, schemas y modelos
- ejecución real de checks y tests no destructivos

Convenciones de estado usadas en este documento:

- `integrado`: existe y fue verificado en runtime o test relevante
- `parcial`: existe y fue verificado, pero con cobertura incompleta o comportamiento desigual
- `prototipo aislado`: existe en el repo pero no está integrado como surface o flujo real
- `no verificado`: aparece en código o docs, pero no se confirmó en esta auditoría

## Capítulo 1. Qué es ProcurementUY (Núcleo)

ProcurementUY, visto como núcleo reusable, no es solo una app de licitaciones. Es una base operativa para capturar datos públicos, conservar trazabilidad de origen, extraer evidencia de documentos, normalizar entidades y exponer esa información mediante APIs y surfaces separadas.

Explicado para alguien no técnico: el núcleo intenta transformar fuentes públicas desordenadas en una capa usable para análisis, seguimiento y decisiones. En lugar de depender de búsquedas manuales, PDFs sueltos y planillas dispersas, crea un flujo donde una entidad como un llamado, un proveedor o un documento puede verse y auditarse dentro del mismo sistema.

Capacidades transversales que hoy tiene o busca tener:

- ingestión reproducible de fuentes externas
- snapshots y raw records con trazabilidad
- modelo operacional en PostgreSQL
- documentos asociados a entidades de negocio
- extracción documental deterministic-first con evidencia
- facts y segmentos reutilizables
- contratos API para surfaces distintas
- scoring, alerts y workflow tasks explicables

Por eso no conviene describirlo solo como “una app de licitaciones”. La vertical de licitaciones es hoy su aplicación más visible, pero el valor del núcleo está en la infraestructura de datos, evidencia y read models que podría servir para otras verticales documentales o regulatorias.

Estado de esta afirmación: `parcial`. La arquitectura reusable es visible y verificada; la expansión real a otras verticales aún no fue validada en producción ni en esta auditoría.

## Capítulo 2. Propuesta de valor

Para un cliente, partner o inversor, el valor del núcleo es que ya existe una plataforma operable para convertir datos públicos y documentos complejos en un sistema navegable, explicable y extensible. Eso baja el costo de crear productos data-heavy donde el desafío principal no es el frontend sino la adquisición, unión y trazabilidad del dato.

Lo que hoy hace valioso al núcleo:

- acorta el tiempo para levantar una vertical basada en evidencia
- separa backend y surfaces por contratos relativamente claros
- privilegia trazabilidad y postura conservadora frente a datos incompletos
- ya corre localmente con stack completo verificable
- permite experimentar surfaces paralelas sin romper las originales

Más allá de licitaciones, este núcleo podría habilitar:

- supplier intelligence
- compliance documental
- monitoreo regulatorio y resoluciones
- due diligence sobre contrapartes
- dashboards B2B sobre evidencia pública y actividad histórica

Por qué puede extenderse a otras verticales:

- el patrón `source -> snapshot -> raw record -> entidad -> documento -> evidencia -> surface` ya existe
- el pipeline de jobs es reutilizable
- la capa documental y de facts no está acoplada a una sola pantalla
- el boundary `api/v1/product/*` demuestra una separación real entre operación interna y producto

Esto sigue siendo `parcial`: la capacidad de extensión está sugerida por la arquitectura, pero la única vertical realmente auditada y viva hoy es procurement público.

## Capítulo 3. Arquitectura y tecnologías

### Implementado hoy y verificado

- `FastAPI` como API principal `integrado`
  - verificado en [apps/api/app/main.py](/C:/dev/procurementuy/apps/api/app/main.py)
  - responde en `http://localhost:8000`
- `PostgreSQL 16` como fuente operacional principal `integrado`
  - verificado por `GET /api/v1/health/db`
- `Alembic` para migraciones `integrado`
  - presente en repo y alineado al modelo SQLAlchemy
- `pytest` como base de validación `integrado`
  - suite amplia presente en `tests/`
- `Docker Compose` como entorno local `integrado`
  - `api`, `postgres`, `neo4j` y `minio` estaban activos en esta auditoría
- worker/jobs Python `integrado`
  - presentes en [apps/worker/worker/jobs](/C:/dev/procurementuy/apps/worker/worker/jobs)
  - incluyen ingestión, fetch documental, extracción, scoring y sincronizaciones de enriquecimiento
- surfaces estáticas servidas desde FastAPI `integrado`
  - `/app/`
  - `/app-v2/`
  - `/product/`
  - `/product-v2/`
  - `/graph-v1/`
  - `/supplier-v2/`
- librerías compartidas `integrado`
  - `libs/contracts`
  - `libs/db`
  - `libs/utils`

### Implementado pero con cobertura parcial

- `Neo4j` `parcial`
  - infraestructura viva y health `ok`
  - el propio `README.md` lo ubica más como proyección que como fuente operativa principal
- `MinIO` `parcial`
  - levantado en local
  - no se auditó su uso profundo en esta sesión
- graph read model `parcial`
  - endpoint general responde y tiene tests
  - una consulta real por `supplier_rut` devolvió vacío
- workspace/auth foundation `parcial`
  - visible en servicios y tests
  - no se verificó un flujo real de autenticación multiusuario

### Prototipo o lab

- labs de negocio aislados en `apps/*_lab_*` y `apps/*_web_v2` no montados como rutas reales
- surfaces paralelas v2 que sirven para experimentar UX/UI sin tocar las originales

### Proyectado o no verificado

- expansión explícita a varios verticales de negocio `no verificado`
- tenancy/workspace profundo como capability de producto madura `no verificado`
- uso de Neo4j como capa central del producto `no verificado`
- OCR, embeddings, LLM y auth compleja figuran fuera de alcance actual según `README.md`

## Capítulo 4. Riesgos técnicos

### Qué funciona hoy

- stack local reproducible y usable
- health checks de infraestructura principal
- boundary `api/v1/product/*`
- pipeline documental y de extracción visible en código
- surfaces principales montadas y accesibles
- supplier profile y graph surface disponibles

### Qué falta

- endurecer data quality en filtros, organizaciones y joins
- mejorar correlación entre supplier, awards, tenders y graph
- consolidar pruebas de surface real para rutas nuevas
- promover labs solo donde exista contrato live suficiente

### Qué puede fallar

- datos upstream incompletos o ruidosos
- joins débiles entre entidades cuando falta identificador fuerte
- evidencia documental insuficiente pese a que el endpoint responda
- expectativas de negocio superiores a la cobertura real del dato

### Qué depende de integración posterior

- surfacing de taxonomías y rubros con calidad suficientemente estable
- insights compuestos como pricing, riesgo o viabilidad
- explotación visible de workspace/auth
- uso más rico del graph como capa de investigación comercial

### Cobertura fuerte vs parcial

Cobertura relativamente fuerte:

- PostgreSQL + API + surfaces básicas
- supplier profile live
- tenders/product boundary
- jobs y modelo de persistencia documental

Cobertura parcial:

- graph por proveedor
- calidad de algunos filtros
- rubros/categorías derivadas
- QA documental profunda
- claims de plataforma multi-vertical madura

### Riesgos de deuda técnica o de sobrepromesa

La deuda más delicada hoy no parece ser un gran problema de arquitectura base, sino la distancia entre una base sólida y la tentación de vender como “inteligencia completa” lo que aún tiene eslabones parciales. La plataforma está mejor posicionada para consolidar read models y uniones de datos que para abrir muchas surfaces nuevas al mismo tiempo.

## Capítulo 5. Estado actual

### Qué está hecho y verificado hoy

Entorno local usable:

- `procurementuy-api`
- `procurementuy-postgres`
- `procurementuy-neo4j`
- `procurementuy-minio`

Surfaces `integradas` y verificadas con `200`:

- `/app/`
- `/app-v2/`
- `/product/`
- `/product-v2/`
- `/graph-v1/`
- `/supplier-v2/`

Endpoints confirmados:

- `GET /api/v1/health`
- `GET /api/v1/health/db`
- `GET /api/v1/health/neo4j`
- `GET /api/v1/product/tenders`
- `GET /api/v1/product/filters/options`
- `GET /api/v1/product/suppliers/{rut}/profile`
- `GET /api/v1/suppliers`
- `GET /api/v1/suppliers/{tax_id}`
- `GET /api/v1/graph/procurement`
- `GET /api/v1/product/documents/{id}/summary`
- `POST /api/v1/product/documents/{id}/ask`

Tests confirmados en esta auditoría:

- `pytest tests/test_health.py tests/test_graph_api.py tests/test_product_api.py tests/test_v2_shell_static_contracts.py -q`
- resultado: `42 passed`

### Qué está presente solo como prototipo/lab

Existen en repo pero no están montados como rutas reales:

- `apps/award_price_benchmark_lab_v1/`
- `apps/bid_viability_simulator_v1/`
- `apps/competitor_concentration_lab_v1/`
- `apps/import_cost_estimator_v1/`
- `apps/marketing_landing_v1/`
- `apps/pricing_intelligence_lab_v1/`
- `apps/risk_radar_web_v2/`

Estado: `prototipo aislado`

### Qué está integrado realmente

- API FastAPI principal
- product boundary
- dashboard operativo
- product surface
- graph v1
- supplier-v2

### Qué está confirmado con matices

- `supplier-v2` está `integrado` y es una de las surfaces más maduras hoy
- `graph-v1` está `integrado`, pero su completitud práctica es `parcial`
- document summary/ask está `integrado`, pero con valor operativo aún `parcial` en algunas muestras

## Capítulo 6. Cómo seguir (técnico)

Orden sugerido de trabajo:

1. consolidar surfaces y contratos ya vivos
2. endurecer joins y calidad de dato
3. reforzar observabilidad y pruebas de runtime de surfaces montadas
4. recién después promover el siguiente lab con mejor fit comercial

Qué consolidar primero:

- `supplier-v2`
- `product/*`
- `graph-v1`
- data quality de organizaciones, suppliers y awards

Qué no conviene tocar ahora:

- re-arquitectura base
- expansión simultánea de muchos labs
- capas de “inteligencia” sintética sin soporte fuerte
- generalización multi-vertical antes de consolidar la vertical actual

## Capítulo 7. Cómo seguir (negocio)

El núcleo ya permite una narrativa de plataforma, pero conviene que esa narrativa sea prudente: hoy la venta más defendible es “base reusable para productos de inteligencia pública y documental”, no “plataforma cerrada y lista para cualquier vertical”.

Cómo evolucionarlo:

- fortalecer primero la vertical de licitaciones como caso de referencia
- usar supplier intelligence y graph como assets diferenciadores
- después abrir extensiones cercanas donde el mismo pipeline sirva

Verticales posibles:

- supplier intelligence
- compliance/regulatory monitoring
- due diligence sobre contrapartes
- monitoring de resoluciones, sanciones o actividad pública relacionada

Tipos de clientes o partners plausibles:

- empresas que venden al Estado
- consultoras comerciales
- cámaras empresariales
- partners de integración o distribución que consuman APIs/surfaces embebidas

## Capítulo 8. Dashboard / qué se puede ver hoy

### Qué surfaces o vistas existen hoy

`integrado`

- dashboard operativo `/app/`
- dashboard operativo paralelo `/app-v2/`
- product surface `/product/`
- product surface paralela `/product-v2/`
- graph `/graph-v1/`
- supplier profile `/supplier-v2/`

`prototipo aislado`

- `award_price_benchmark_lab_v1`
- `bid_viability_simulator_v1`
- `competitor_concentration_lab_v1`
- `import_cost_estimator_v1`
- `marketing_landing_v1`
- `pricing_intelligence_lab_v1`
- `risk_radar_web_v2`

### Qué puede mostrarse hoy en una demo

Con respaldo real hoy:

- discovery básico de tenders
- detalle de tender
- QA documental conservadora
- graph general
- supplier profile live por RUT

Las surfaces mejor logradas hoy, por valor visible y claridad, son:

- `supplier-v2`
- `graph-v1`

La primera se siente más cercana a producto utilizable; la segunda tiene mucho valor visual y conceptual, aunque todavía necesita mejor cobertura en algunos joins reales.

### Qué pantallas serían parte de un dashboard real de cliente a mediano plazo

Si el producto se consolida, un dashboard real de cliente probablemente incluiría:

- exploración y seguimiento de llamados
- detalle de oportunidad con documentos y cobertura
- vista de proveedor/empresa
- vista de relaciones tipo graph
- alertas y watches
- módulos avanzados de benchmark, pricing o riesgo solo cuando dejen de ser labs

## Capítulo 9. Fuentes de datos y cómo se entrelazan

### Fuentes relevantes del núcleo

- ARCE llamados vigentes `integrado`
- documentos del proceso descargados desde la fuente del llamado `integrado`
- snapshots y raw records de fuente `integrado`
- facts y segmentos extraídos de documentos `integrado`
- proveedores en tabla `suppliers`, con fuerte sesgo a RUPE `integrado`
- historial de adjudicaciones en `supplier_award_history` `integrado`
- chequeos DGI `parcial`
- tipos de cambio BCU en `fx_rates` `integrado`
- resoluciones TCR en `tcr_resolutions` `parcial`
- graph endpoint/read model `parcial`

### Cómo se relacionan entre sí

Cadena base auditada:

1. una fuente externa entra como `source_system`
2. cada fetch genera un `source_snapshot`
3. cada registro persistido puede quedar como `raw_record`
4. desde ahí se materializan entidades como `tender`
5. cada `tender` tiene `documents`
6. cada `document` puede producir `document_page_text`, `document_segments` y `extracted_facts`
7. esos facts ayudan a construir supplier links, señales y read models de producto
8. el supplier se enriquece con `suppliers`, `dgi_certificate_checks`, `supplier_award_history` y otras tablas auxiliares

### Qué entidad o join hace de pegamento

Joins fuertes observados:

- `document.tender_id -> tender.id`
- `document_page_text.document_id -> document.id`
- `document_segment.document_id -> document.id`
- `extracted_fact.document_id -> document.id`
- `supplier.tax_id` como identificador fuerte de proveedor
- `supplier_award_history.supplier_tax_id` y `supplier_award_history.supplier_id` para conectar historial
- `tender.source_snapshot_id` y tablas de source para trazabilidad de origen

Joins parciales o más frágiles:

- match por nombre normalizado de proveedor cuando no hay RUT explícito
- relación práctica entre supplier profile y graph en ciertos casos reales
- rubros/categorías frecuentes derivadas desde evidencia heterogénea

### Qué fuente aporta verdad fuerte

Verdad relativamente fuerte hoy:

- `tenders` y sus documentos persistidos
- `source_snapshots` y `raw_records` como trazabilidad
- `supplier_award_history` para adjudicaciones históricas
- `suppliers.tax_id` cuando existe RUT claro
- `fx_rates` para normalizar montos a UYU

### Qué fuente aporta enriquecimiento

- RUPE en `suppliers` como identidad y estado registral
- DGI como chequeo fiscal cuando está disponible
- TCR como contexto institucional adicional

### Qué fuente aporta contexto o proxy

- facts documentales inferidos o heurísticos
- segmentos de documento para QA y grounding
- graph como visualización relacional
- rubros/categorías derivadas

### Cobertura fuerte vs parcial

Cobertura fuerte:

- llamados + documentos + adjudicaciones históricas
- supplier profile por RUT cuando hay buena base de awards
- trazabilidad de snapshot y documento

Cobertura parcial:

- DGI según disponibilidad
- rubros frecuentes
- graph por supplier específico
- señales compuestas basadas en joins indirectos

La lectura correcta del núcleo hoy es esta: la base de datos fuerte ya existe y es valiosa, pero varios enriquecimientos siguen dependiendo de joins parciales o de evidencia documental contextual, no de una única fuente soberana.
