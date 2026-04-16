# Auditoría de ProcurementUY como núcleo reusable

Fecha de auditoría: 2026-04-16

Base de evidencia usada en esta auditoría:

- inspección directa del repo local
- validación runtime sobre `http://localhost:8000`
- lectura de `README.md`, `ROADMAP_STATUS.md`, rutas FastAPI, servicios y tests
- ejecución real de checks y tests no destructivos

Convenciones de estado usadas en este documento:

- `integrado`: existe y fue verificado en runtime o test relevante
- `parcial`: existe y fue verificado, pero con cobertura incompleta o comportamiento desigual
- `prototipo aislado`: existe en el repo pero no está integrado como surface o flujo real
- `no verificado`: aparece en código/docs, pero no se confirmó en esta auditoría

## Capítulo 1. Qué es ProcurementUY (Núcleo)

ProcurementUY, visto como núcleo reusable, es una base operativa para adquirir, normalizar, enriquecer y exponer información de procurement de forma auditable. Su problema central no es solo “mostrar licitaciones”, sino convertir fuentes públicas heterogéneas en un flujo usable de datos, documentos, hechos estructurados y surfaces de consulta.

El núcleo reusable busca resolver capacidades transversales que podrían servir más allá de una vertical puntual:

- ingestión reproducible de fuentes externas
- almacenamiento operacional en PostgreSQL
- extracción documental deterministic-first con evidencia
- contratos API estables para surfaces separadas
- scoring, alerts y workflow tasks explicables
- separación entre UI operativa, surface de producto y vistas especializadas

En el estado auditado hoy, el núcleo ya existe como base funcional `integrada`, pero todavía está fuertemente sesgado a procurement público de Uruguay. La parte reusable está más en la arquitectura, los contratos y el pipeline que en una abstracción completamente desacoplada del dominio.

## Capítulo 2. Propuesta de valor

Para un cliente, partner o inversor, el valor del núcleo no está en una pantalla puntual sino en la capacidad de convertir datos públicos y documentos desordenados en un sistema operable, explicable y extensible.

Lo valioso del núcleo hoy:

- reduce tiempo de entrada para levantar una vertical data-heavy
- ya trae una arquitectura operable localmente con API, worker, base relacional y surfaces web
- privilegia evidencia y trazabilidad antes que heurísticas opacas
- separa contratos de producto de la UI operativa original
- permite iterar surfaces nuevas sin rehacer backend base

Lo que habilita más allá de licitaciones:

- verticales de compliance documental
- monitoreo de proveedores y contrapartes
- analítica explicable sobre adjudicaciones, actividad y cobertura documental
- productos sectoriales que reutilicen acquisition, parsing, evidence surfacing y contratos API

Esto es `parcial`: la arquitectura reusable es visible y útil, pero la generalización a otros verticales todavía no fue verificada en esta auditoría y hoy el dominio dominante sigue siendo procurement/licitaciones.

## Capítulo 3. Arquitectura y tecnologías

### Implementado y verificado hoy

- `FastAPI` como API principal `integrado`
  - verificado en `apps/api/app/main.py`
  - responde en `http://localhost:8000`
- `PostgreSQL 16` como fuente principal de verdad `integrado`
  - declarado en `README.md`
  - verificado con `GET /api/v1/health/db`
- `Alembic` para migraciones `integrado`
  - presente en repo (`alembic`, `alembic.ini`)
  - cobertura adicional en tests presentes
- `pytest` para validación `integrado`
  - suite amplia en `tests/`
  - en esta auditoría corrieron 42 tests relevantes con éxito
- `Docker Compose` para entorno local `integrado`
  - `docker-compose.yml` presente
  - servicios levantados en esta auditoría
- worker/job pipeline Python `integrado`
  - presente en `apps/worker/worker/jobs`
  - incluye ingesta, extracción, scoring, refresh y sincronizaciones
- surfaces estáticas servidas por FastAPI `integrado`
  - `/app/`, `/app-v2/`, `/product/`, `/product-v2/`, `/graph-v1/`, `/supplier-v2/`
- capa de contratos y librerías compartidas `integrado`
  - `libs/contracts`, `libs/db`, `libs/utils`

### Implementado pero con cobertura parcial

- `Neo4j 5` `parcial`
  - infraestructura viva y health check `ok`
  - el propio `README.md` lo describe como proyección y no como fuente operativa principal
  - el endpoint graph funciona, pero no se verificó una dependencia crítica del producto sobre Neo4j
- `MinIO` `parcial`
  - contenedor presente y levantado
  - sirve como pieza de infraestructura, pero su uso directo no fue auditado en profundidad en esta sesión
- graph read model `parcial`
  - `GET /api/v1/graph/procurement` responde y tiene tests
  - para un `supplier_rut` real consultado devolvió subgrafo vacío en este entorno local
- workspace/auth foundation `parcial`
  - aparece en roadmap, servicios y tests
  - no se auditó un flujo de autenticación multiusuario real en runtime

### Proyectado o no verificado

- generalización explícita a múltiples verticales `no verificado`
- tenancy/workspace profundo orientado a features user-facing nuevas `no verificado`
- proyección fuerte a Neo4j como capa central de producto `no verificado`
- OCR, embeddings, LLM y auth compleja figuran fuera de alcance actual según `README.md`

## Capítulo 4. Riesgos técnicos

### Qué funciona hoy

- stack local reproducible con Docker
- API principal y health checks
- surfaces web montadas
- contratos `api/v1/product/*`
- pipeline y servicios de procurement evidenciados en repo
- suite de tests relevante para health, graph, product API y shells v2

### Qué falta o depende de integración posterior

- consolidar mejores puentes entre surfaces y slices aislados
- terminar de convertir labs en surfaces reales solo donde haya contrato live suficiente
- mejorar consistencia de graph sobre entidades reales consultadas
- endurecer cobertura de datos derivados como taxonomías/rubros y señales compuestas

### Qué puede fallar

- calidad de datos en la fuente o en normalización intermedia
- gaps entre lo que existe como read model y lo que una UI compuesta espera mostrar
- runtime de QA documental que responda correctamente pero con evidencia insuficiente
- endpoints o filtros que devuelvan valores ruidosos

### Cobertura fuerte vs parcial

Cobertura relativamente fuerte `integrado`:

- health de API, Postgres y Neo4j
- rutas shell principales
- contratos base de `product`
- supplier profile de producto
- presencia del pipeline worker y su estructura

Cobertura parcial:

- graph orientado a proveedor real
- data quality de filtros y taxonomías
- profundidad real de workspace/auth
- explotación visible de MinIO y Neo4j más allá de health/infraestructura

## Capítulo 5. Estado actual

### Hecho y verificado hoy

- entorno local usable con:
  - `procurementuy-api`
  - `procurementuy-postgres`
  - `procurementuy-neo4j`
  - `procurementuy-minio`
- surfaces `integradas` y respondiendo `200`:
  - `/app/`
  - `/app-v2/`
  - `/product/`
  - `/product-v2/`
  - `/graph-v1/`
  - `/supplier-v2/`
- endpoints confirmados:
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
- tests corridos en esta auditoría:
  - `pytest tests/test_health.py tests/test_graph_api.py tests/test_product_api.py tests/test_v2_shell_static_contracts.py -q`
  - resultado: `42 passed`

### Presente solo como prototipo/lab

Existen en repo pero no están montados como routes reales en `apps/api/app/main.py`:

- `apps/award_price_benchmark_lab_v1/`
- `apps/bid_viability_simulator_v1/`
- `apps/competitor_concentration_lab_v1/`
- `apps/import_cost_estimator_v1/`
- `apps/marketing_landing_v1/`
- `apps/pricing_intelligence_lab_v1/`
- `apps/risk_radar_web_v2/`

Estado: `prototipo aislado`

### Integrado realmente

- backend FastAPI
- product API boundary
- operational dashboards `/app/` y `/app-v2/`
- product surfaces `/product/` y `/product-v2/`
- graph surface `/graph-v1/`
- supplier surface `/supplier-v2/`

### Confirmado con matices

- `supplier-v2` está `integrado` como surface montada y responde con datos live para un RUT real
- `graph-v1` está `integrado`, pero la consulta por `supplier_rut=210231300018` devolvió vacío en esta auditoría, por lo que su completitud práctica es `parcial`
- document summary y ask están `integrados`, pero la muestra consultada devolvió evidencia escasa, por lo que su valor operativo actual es `parcial`

## Capítulo 6. Cómo seguir (técnico)

Orden sugerido de trabajo, basado en madurez real:

1. consolidar `supplier-v2` como primera surface derivada plenamente live
2. endurecer calidad y cobertura del boundary `product/*`
3. mejorar correlación real entre supplier profile, tenders y graph
4. recién después promover labs aislados con mejor fit comercial y menor riesgo

Qué consolidar primero:

- contratos y read models ya vivos
- data quality de filtros, organizaciones y supplier links
- pruebas de surface real para rutas montadas nuevas

Qué no conviene tocar ahora:

- re-arquitectura base de plataforma
- abstracciones nuevas de vertical sin necesidad inmediata
- bloques compuestos o “inteligencia” débil sin soporte de datos fuerte
- expansión indiscriminada de labs a producción

## Capítulo 7. Cómo seguir (negocio)

El núcleo tiene potencial como base B2B para inteligencia de procurement y compliance documental, pero hoy su mejor narrativa de negocio sigue siendo “plataforma operativa reusable para verticales de información pública y evidencia”.

Verticales o extensiones plausibles:

- procurement público
- supplier intelligence
- monitoreo regulatorio/documental
- due diligence comercial sobre contrapartes

Tipos de clientes o partners con mayor encaje potencial:

- empresas que venden al Estado
- consultoras o partners de inteligencia comercial
- cámaras, marketplaces o integradores que necesiten surfaces embedded
- entidades que quieran consumir el backend o el read model más que la UI completa

Esto debe comunicarse con cuidado: la base reusable es real, pero la amplitud multi-vertical todavía es `parcial` y no conviene venderla como totalmente cerrada.

## Capítulo 8. Dashboard / qué se puede ver hoy

### Surfaces o vistas existentes hoy

`integrado`

- `/app/`
- `/app-v2/`
- `/product/`
- `/product-v2/`
- `/graph-v1/`
- `/supplier-v2/`

`prototipo aislado`

- `award_price_benchmark_lab_v1`
- `bid_viability_simulator_v1`
- `competitor_concentration_lab_v1`
- `import_cost_estimator_v1`
- `marketing_landing_v1`
- `pricing_intelligence_lab_v1`
- `risk_radar_web_v2`

### Qué puede mostrarse hoy en una demo

Demo real y verificable hoy:

- dashboard operativo básico
- product surface con lista y detalle de tenders
- graph v1 general
- supplier-v2 por RUT real
- endpoints de summary y ask documental con postura evidence-first

Qué requiere encuadre honesto en demo:

- graph por proveedor específico, porque la cobertura observada fue parcial
- QA documental, porque puede responder con evidencia insuficiente en algunos casos
- labs no montados, porque existen como artefactos de diseño/producto pero no como surfaces integradas reales
