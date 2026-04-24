# Guía Pre-Migración AI7: auditoría completa de ProcurementUY

Fecha de auditoría: 2026-04-21  
Ruta canónica auditada: `C:\dev\procurementuy`  
Branch auditada: `integration/codex-0c8d-merge`

## 1. Resumen ejecutivo

- El estado actual real de ProcurementUY es `piloto guiado serio`, no `producto vendible`.
- El núcleo reusable de observable intelligence existe de verdad, está formalmente documentado y quedó congelado como baseline estable.
- La vertical licitaciones es hoy el carril visible principal del producto.
- El shell comercial existe en runtime local actual, pero una parte importante de esa capa vive todavía en cambios locales sin commit.
- La base de datos actual no es chica: la base lógica pesa ~`1.6 GB`, el volumen de Postgres ~`1.8 GB`, y existe además un dump SQL local de ~`5.2 GB`.
- La migración es segura si se preservan cuatro cosas:
  1. la branch correcta (`integration/codex-0c8d-merge`)
  2. los cambios locales no committeados
  3. `.env`
  4. un backup lógico de PostgreSQL

## 2. Estado Git y worktrees

### Ruta y branch canónicas

- `git rev-parse --show-toplevel` -> `C:/dev/procurementuy`
- `git branch --show-current` -> `integration/codex-0c8d-merge`

### Worktrees detectados

- `C:/dev/procurementuy` -> `integration/codex-0c8d-merge`
- `C:/Users/Asus/.codex/worktrees/0c8d/procurementuy` -> `codex-0c8d-procurementuy`
- `C:/Users/Asus/.codex/worktrees/6eb7/procurementuy` -> `detached HEAD`
- `C:/Users/Asus/.codex/worktrees/f9eb/procurementuy` -> `detached HEAD`

### Interpretación operativa

- La ruta canónica para trabajar y migrar es `C:\dev\procurementuy`.
- No conviene usar los worktrees en `detached HEAD`.
- No conviene migrar desde `C:\Users\Asus\.codex\worktrees\...`.

### Ramas locales importantes

- `main`
- `integration/codex-0c8d-merge`
- `codex-0c8d-procurementuy`
- `backup/codex-0c8d`
- `backup/main-antes-sync`
- `backup/main-local-before-integration`

### Remote

- `origin https://github.com/tinchopmanya/procurementuy.git`

### Commits valiosos fuera de main

Sí. La branch `integration/codex-0c8d-merge` contiene trabajo valioso fuera de `main`, incluyendo:

- merge superset de identidad endurecida + overview/core/import/pricing
- baseline congelada del core
- capas de shell comercial reconstruidas localmente

Además, `git cherry -v main integration/codex-0c8d-merge` muestra una serie larga de commits útiles todavía no integrados en `main`.

### Cambios locales sin commit

Este es el riesgo principal de migración.

#### Modificados

- `apps/api/app/main.py`
- `apps/marketing_landing_v1/index.html`
- `apps/product_web_v2/index.html`
- `apps/supplier_web_v2/adapters.js`
- `apps/supplier_web_v2/data_provider.js`
- `apps/supplier_web_v2/index.html`
- `docs/roadmaps/roadmap_transition_v2_frozen_to_v3_1.md`
- `tests/test_product_web_ui.py`
- `tests/test_v2_shell_static_contracts.py`

#### Untracked

- `CLAUDE.md`
- `apps/marketing_landing_v1/access.html`
- `apps/marketing_landing_v1/account.html`
- `apps/marketing_landing_v1/favicon.svg`
- `apps/marketing_landing_v1/help.html`
- `apps/marketing_landing_v1/pricing.html`
- `apps/marketing_landing_v1/session.js`
- `apps/marketing_landing_v1/site.css`
- `backup_identity_v31_before_apply.sql`
- `docs/merge_notes_shell_commercial_reconstruction_integration_branch.md`

### Conclusión Git

Si migrás con `git clone` solamente, no te llevás el estado real actual del shell comercial ni varias mejoras visibles.  
Para preservar la verdad actual hay que copiar el repo como carpeta o, al menos, copiar manualmente esos archivos locales.

## 3. Inventario del repo

### Carpetas principales

- `apps/`
- `libs/`
- `infra/`
- `scripts/`
- `docs/`
- `alembic/`
- `tests/`

### Apps reales

- `api`
- `award_price_benchmark_lab_v1`
- `bid_viability_simulator_v1`
- `competitor_concentration_lab_v1`
- `graph_web_v1`
- `import_cost_estimator_v1`
- `marketing_landing_v1`
- `pricing_intelligence_lab_v1`
- `product_web`
- `product_web_v2`
- `risk_radar_web_v2`
- `supplier_web_v2`
- `web`
- `web_v2`
- `worker`

### Librerías

- `libs/contracts`
- `libs/db`
- `libs/utils`

### Scripts

- `bootstrap.ps1`
- `migrate.ps1`
- `reproject_graph_v31.py`
- `run_identity_backfill.py`

### Root importante

- `.env`
- `.env.example`
- `docker-compose.yml`
- `pyproject.toml`
- `README.md`
- `ROADMAP_STATUS.md`
- `HANDOFF_ACCOUNT_SWITCH.md`
- `app_live.html`
- `backup_identity_v31_before_apply.sql`

### Archivo raro a revisar

Existe un archivo extraño en raíz:

- `e -File  Sort-Object LastWriteTime -Descending  Select-Object -First 30 FullName, LastWriteTime`

No parece parte normal del repo. Conviene decidir manualmente si se preserva o se descarta.

### Superficies visibles montadas hoy

- `/`
- `/access`
- `/account`
- `/pricing`
- `/help`
- `/app/`
- `/app-v2/`
- `/product/`
- `/product-v2/`
- `/supplier-v2/`
- `/graph-v1/`
- `/award-price-benchmark-v1/`
- `/pricing-intelligence-v1/`
- `/risk-radar-v2/`
- `/import-cost-estimator-v1/`
- `/competitor-concentration-v1/`

### Superficies on-disk pero no principales

- `bid_viability_simulator_v1` existe en `apps/`, pero no aparece montado en `main.py`.

## 4. Auditoría del núcleo reusable

### Existe o no

Sí, existe de verdad.

### Qué está frozen

El baseline formal del núcleo está congelado como:

- `core_baseline_frozen`

Fuente de verdad principal:

- `docs/architecture/observable_intelligence_core_baseline.md`

### Qué piezas tiene el núcleo

#### Contracts / schemas

- `apps/api/app/schemas/observable_intelligence.py`

Incluye contratos como:

- `ObservableIntelligenceOverview`
- `ObservableIntelligenceAdapterPreview`
- coverage
- warnings
- disclaimers
- actions
- evidence references
- signals
- insight blocks
- deep links

#### Builders

- `apps/api/app/services/observable_intelligence.py`

#### Helpers neutrales

- `apps/api/app/services/observable_intelligence_language.py`
- `apps/api/app/services/observable_intelligence_summary.py`
- `apps/api/app/services/observable_intelligence_notes.py`

### Adapters reales hoy

- licitaciones, vía `apps/api/app/services/product.py`
- institucional/TCR, vía `apps/api/app/services/observable_intelligence_institutional.py`

### Qué sigue pegado a licitaciones

- la composición visible dentro de `product.py`
- el wording/product framing de pricing, benchmark, riesgo, import proxy y concentración
- los contratos públicos `api/v1/product/*`

### ¿Es extraíble?

- reusable: sí
- extraíble como paquete/proyecto separado sin costo adicional: todavía no conviene

### Docs que mandan para el core

1. `docs/architecture/observable_intelligence_core_baseline.md`
2. `docs/roadmaps/roadmap_transition_v2_frozen_to_v3_1.md`
3. merge notes de observable intelligence en `docs/merge_notes_*`

## 5. Auditoría de la vertical licitaciones

### Qué está sólido

- `product-v2`
- tender detail
- `supplier-v2`
- `intelligence overview`
- `award_price_benchmark`
- `pricing_intelligence`
- `risk_radar`
- `competitor_concentration`
- `import_cost_estimator`
- shell comercial local

### Qué está parcial

- auth externa
- billing
- cuenta/organización self-serve real
- limpieza final de branding en `graph-v1` y algunos labs aislados

### Slices/labs existentes

- `award_price_benchmark_lab_v1`
- `pricing_intelligence_lab_v1`
- `risk_radar_web_v2`
- `import_cost_estimator_v1`
- `competitor_concentration_lab_v1`
- `graph_web_v1`
- `bid_viability_simulator_v1` en disco, no principal en runtime

### Cuáles están live

Los siguientes sí están integrados a API real y montados:

- benchmark histórico
- pricing intelligence
- risk radar
- import cost estimator
- competitor concentration

### Cuáles siguen como drill-down

Todos esos slices siguen siendo drill-downs/labs aislados, aunque ya integrados desde `product-v2`.

### Qué está integrado a product-v2

- explorer
- tender detail
- inteligencia observable
- enlaces a supplier-v2
- enlaces a graph-v1
- enlaces a benchmark, pricing, risk, import proxy y concentración

### Qué está listo para piloto

- shell local de piloto
- landing
- access/account/help/pricing
- product-v2
- supplier-v2
- drill-downs live

### Qué no está listo para vender

- auth externa real
- billing real
- gestión de organización/miembros self-serve
- coherencia de marca completa en todas las superficies secundarias

## 6. Perfil empresa / proveedor

### Endpoints reales

Endpoints de suppliers:

- `GET /api/v1/suppliers`
- `GET /api/v1/entities/{entity_id}`
- `GET /api/v1/suppliers/by-rut/{rut}`
- `GET /api/v1/suppliers/{supplier_view_id}`
- `GET /api/v1/suppliers/{supplier_view_id}/awards`

Endpoints de enriquecimiento admin:

- `POST /api/v1/admin/enrichment/rupe/sync`
- `POST /api/v1/admin/enrichment/dgi/sync`
- `POST /api/v1/admin/enrichment/bcu/sync`
- `POST /api/v1/admin/enrichment/tcr/sync`
- `POST /api/v1/admin/enrichment/awards-history/sync`

Endpoint de producto:

- `GET /api/v1/product/suppliers/{rut}/profile`

### Tablas/modelos reales

#### Enrichment

- `suppliers`
- `dgi_certificate_checks`
- `supplier_award_history`
- `tcr_resolutions`
- `fx_rates`

#### Identidad

- `entity`
- `entity_identifier`
- `supplier_view`
- `entity_identifier_conflict`
- `entity_match_review`

### Pantallas reales

- `/supplier-v2/`
- `/product-v2/#/supplier/{rut}`

### Qué integra hoy

- RUPE
- DGI
- awards history
- algo de TCR
- algo de FX vía BCU
- contexto documental/evidencia desde procurement

### Qué falta

- company profile transversal fuerte
- ownership/contacto/compliance
- importación real
- pricing/risk/import como snapshot central del proveedor

### Diagnóstico

Sigue siendo `procurement-first`.  
Todavía no es un activo central completamente transversal del producto.

## 7. Aduana / importación

### Estado real

No hay integración real de Aduana.

### Qué existe

- endpoint: `GET /api/v1/product/import-cost-estimator`
- UI: `/import-cost-estimator-v1/`
- builder en `apps/api/app/services/product.py`

### Qué tipo de integración es

Es un `proxy` basado en contexto documental observable del expediente.

Evidencia en código:

- `proxy_scope="tender_document_context"`
- `matching_basis="document_observed_import_context"`
- detección de:
  - NCM
  - origen
  - Incoterms
  - referencias monetarias en USD

### Qué faltaría para una vertical fuerte de comercio exterior

- fuente aduanera real
- modelos/tablas propios de movimientos de importación
- matching por entidad/importador
- series y costos landed reales

## 8. Runtime / Docker / DB

### Servicios de docker compose

- `postgres`
- `neo4j`
- `minio`
- `api`
- `worker`

### Estado actual de contenedores

Actualmente arriba:

- `procurementuy-postgres`
- `procurementuy-neo4j`
- `procurementuy-minio`
- `procurementuy-worker`

Actualmente no arriba:

- `procurementuy-api`

### Puertos publicados

- API: `8000`
- PostgreSQL: `5432`
- MinIO API: `9000`
- MinIO Console: `9001`

### Advertencia sobre Neo4j

En el `docker-compose.yml` actual, Neo4j no tiene puertos host publicados.  
Eso contradice al `README`, que todavía menciona `http://localhost:7474`.

Conclusión:

- Docker actual: Neo4j accesible entre contenedores
- Host local: Neo4j no queda expuesto directamente por compose

### Volúmenes

- `procurementuy_postgres_data`
- `procurementuy_neo4j_data`
- `procurementuy_minio_data`

### Tamaños aproximados de volúmenes vivos

- PostgreSQL: `1.8G`
- Neo4j: `517M`
- MinIO: `120K`

### Base de datos

- nombre: `procurement_uy`
- tamaño lógico actual: `1633 MB`

### Conteos actuales relevantes

- `tenders`: `587`
- `documents`: `1212`
- `document_page_text`: `10031`
- `extracted_facts`: `566`
- `raw_records`: `116245`
- `source_snapshots`: `9`
- `ingestion_runs`: `42`
- `suppliers`: `115481`
- `supplier_view`: `1000`
- `entity`: `1000`
- `supplier_award_history`: `140144`
- `tcr_resolutions`: `1`
- `dgi_certificate_checks`: `5`
- `fx_rates`: `2`

### Qué depende de Docker

Canonical full stack:

- postgres
- neo4j
- minio
- api
- worker

### Qué puede correr local

- `uvicorn` local para API/UI
- pero para funcionar bien necesita:
  - `PYTHONPATH`
  - DB accesible desde host
  - si se quiere usar Neo4j desde host, publicar o proveer Neo4j accesible al host

### Comandos de arranque recomendados

#### Stack Docker completo

```powershell
Set-Location C:\dev\procurementuy
docker compose up -d postgres neo4j minio
docker compose up -d --build api worker
docker compose exec -T api alembic upgrade head
docker compose ps
```

#### Uvicorn local

```powershell
Set-Location C:\dev\procurementuy
$env:PYTHONPATH="C:\dev\procurementuy\apps\api;C:\dev\procurementuy\libs\db\src;C:\dev\procurementuy\libs\utils\src;C:\dev\procurementuy"
$env:DATABASE_URL="postgresql+psycopg://<POSTGRES_USER>:<POSTGRES_PASSWORD>@localhost:5432/<POSTGRES_DB>"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir apps/api
```

### Diferencia Docker vs local

- Docker usa hostnames internos como `postgres` y `neo4j`
- local necesita `localhost` u otro host accesible
- no mezclar `api` Docker y `uvicorn` local en el mismo puerto

### Rutas verificadas en runtime local

Verificadas con `uvicorn` local sobre el working tree actual:

- `/` -> `200`
- `/access` -> `200`
- `/account` -> `200`
- `/pricing` -> `200`
- `/help` -> `200`
- `/product-v2/` -> `200`
- `/supplier-v2/` -> `200`
- `/graph-v1/` -> `200`

## 9. Backup / restore / migración

### Qué conviene backupear

#### Imprescindible

1. `.env`
2. backup lógico de PostgreSQL
3. cambios locales no committeados
4. branch correcta

#### Muy recomendable

5. `backup_identity_v31_before_apply.sql`
6. opcionalmente el volumen/proyección de Neo4j si querés cero reproyección

### Comando de backup recomendado

Custom format comprimido, más portable que copiar el volumen:

```powershell
Set-Location C:\dev\procurementuy
docker compose exec -T postgres pg_dump -U <POSTGRES_USER> -d <POSTGRES_DB> -Fc -f /tmp/procurement_uy_pre_migracion.dump
docker cp procurementuy-postgres:/tmp/procurement_uy_pre_migracion.dump .\procurement_uy_pre_migracion.dump
```

### Restore recomendado

```powershell
Set-Location C:\dev\procurementuy
docker cp .\procurement_uy_pre_migracion.dump procurementuy-postgres:/tmp/procurement_uy_pre_migracion.dump
docker compose exec -T postgres dropdb -U <POSTGRES_USER> --if-exists procurement_uy_restore
docker compose exec -T postgres createdb -U <POSTGRES_USER> procurement_uy_restore
docker compose exec -T postgres pg_restore -U <POSTGRES_USER> -d procurement_uy_restore --clean --if-exists --no-owner --no-privileges /tmp/procurement_uy_pre_migracion.dump
```

### Si querés restore sobre la DB principal

Solo hacerlo si estás seguro de reemplazarla:

```powershell
docker compose exec -T postgres pg_restore -U <POSTGRES_USER> -d <POSTGRES_DB> --clean --if-exists --no-owner --no-privileges /tmp/procurement_uy_pre_migracion.dump
```

### SQLs importantes sueltos

Sí:

- `backup_identity_v31_before_apply.sql` (~`5.2 GB`)

No detecté otros `.sql` dentro del repo además de ese.

### Qué parte de la BD es procurement-centric

- `tenders`
- `documents`
- `document_page_text`
- `document_segments`
- `extracted_facts`
- `raw_records`
- `source_snapshots`
- `supplier_award_history`
- `suppliers`

### Qué parte soporta foundation reusable

- `entity`
- `entity_identifier`
- `supplier_view`
- `workspace`
- `workspace_members`

### ¿Conviene llevar toda la BD o solo dump lógico?

Mi recomendación:

- llevar `dump lógico` sí o sí
- no hace falta copiar el volumen de Postgres si el dump queda bien
- Neo4j se puede regenerar si el script/proyección sigue funcionando
- MinIO no parece crítico hoy

### Riesgos si migrás sin ciertos volúmenes

#### Sin MinIO

- riesgo bajo en el estado actual
- el volumen está casi vacío

#### Sin Neo4j

- perdés la proyección actual del grafo
- pero no la fuente principal de verdad
- deberías reconstruir/reproyectar

#### Sin dump de Postgres

- riesgo crítico
- perdés datos reales del producto y del enriquecimiento

## 10. Roadmap real / fuentes de verdad

### Roadmap que manda hoy

1. `docs/roadmaps/roadmap_transition_v2_frozen_to_v3_1.md`
2. `docs/architecture/observable_intelligence_core_baseline.md`
3. `docs/decisions/impact_v2_vs_v3_1_identity_cleanup_2026-04-16.md`

### Docs importantes para entender el estado actual

- `docs/merge_notes_product_v2_intelligence_overview.md`
- `docs/merge_notes_product_v2_risk_signal_absorption.md`
- `docs/merge_notes_product_v2_stage_closeout.md`
- `docs/merge_notes_import_cost_estimator_v1.md`
- `docs/merge_notes_pricing_intelligence_lab_v1.md`
- `docs/merge_notes_award_price_benchmark_lab_v1.md`
- `docs/merge_notes_competitor_concentration_lab_v1.md`
- `docs/merge_notes_supplier_v2.md`
- `docs/merge_notes_observable_intelligence_core_baseline.md`

### Doc branch-local importante

Local, no committeado:

- `docs/merge_notes_shell_commercial_reconstruction_integration_branch.md`

Sirve para entender el shell comercial actual, pero no es todavía verdad persistida en Git remoto.

### Docs parcialmente desfasados

- `README.md`
- `ROADMAP_STATUS.md`
- `docs/audit_procurementuy_core.md`
- `docs/audit_procurementuy_licitaciones.md`

Sirven como contexto/historia, no como verdad única actual.

### De dónde salen los datos hoy

- llamados vigentes ARCE
- documentos de licitación
- facts y texto extraído sobre documentos
- RUPE
- DGI
- BCU
- TCR
- awards history ARCE

## 11. Checklist de migración a otra notebook

### Orden recomendado

1. Instalar Git
2. Instalar Docker Desktop
3. Instalar Python 3.12
4. Clonar el repo
5. Cambiar a `integration/codex-0c8d-merge`
6. Copiar `.env`
7. Copiar el dump lógico de PostgreSQL
8. Copiar los cambios locales no committeados o mover la carpeta completa
9. Levantar Docker base
10. Restaurar la BD
11. Levantar `api` y `worker`
12. Correr migraciones
13. Verificar rutas visibles

### Paso a paso

#### 1. Clonar

```powershell
git clone https://github.com/tinchopmanya/procurementuy.git C:\dev\procurementuy
Set-Location C:\dev\procurementuy
git checkout integration/codex-0c8d-merge
```

#### 2. Copiar manualmente

- `.env`
- `procurement_uy_pre_migracion.dump`
- los archivos locales sin commit listados arriba
- opcionalmente `backup_identity_v31_before_apply.sql`

#### 3. Levantar servicios base

```powershell
docker compose up -d postgres neo4j minio
```

#### 4. Restaurar DB

```powershell
docker compose up -d postgres
docker cp .\procurement_uy_pre_migracion.dump procurementuy-postgres:/tmp/procurement_uy_pre_migracion.dump
docker compose exec -T postgres pg_restore -U <POSTGRES_USER> -d <POSTGRES_DB> --clean --if-exists --no-owner --no-privileges /tmp/procurement_uy_pre_migracion.dump
```

#### 5. Levantar API/worker

```powershell
docker compose up -d --build api worker
docker compose exec -T api alembic upgrade head
docker compose ps
```

#### 6. Verificar runtime

```powershell
$paths = '/','/access','/account','/pricing','/help','/product-v2/','/supplier-v2/','/graph-v1/'
foreach ($p in $paths) {
  try {
    $r = Invoke-WebRequest -Uri ("http://localhost:8000" + $p) -UseBasicParsing -TimeoutSec 8
    "{0} -> {1}" -f $p,[int]$r.StatusCode
  } catch {
    "{0} -> ERROR" -f $p
  }
}
```

### Si querés usar uvicorn local

- no mezclarlo con `api` Docker sobre el mismo puerto
- setear `DATABASE_URL` hacia `localhost`
- recordar que Neo4j host no está expuesto por compose actual

## 12. Top 10 riesgos de migración

1. Migrar con `git clone` solamente y perder el shell comercial local no committeado.
2. Llevar la branch equivocada o trabajar desde un worktree no canónico.
3. No copiar `.env`.
4. No generar dump lógico de PostgreSQL.
5. Asumir que `README.md` refleja exactamente el runtime actual.
6. Creer que Neo4j está publicado al host porque el README lo sugiere.
7. Olvidar levantar `api`, porque hoy no está corriendo en Docker.
8. Restaurar solo código y olvidar que los documentos/binarios viven también en PostgreSQL.
9. No preservar `backup_identity_v31_before_apply.sql` si todavía tiene valor operativo/histórico.
10. Llevar ruido local raro de la raíz sin revisarlo antes.

## 13. Recomendación final

Sí, migrar hoy es seguro, pero solo si tratás esta migración como una copia de estado operativo, no solo como un clone de Git.

Mi recomendación concreta:

1. preservar la carpeta actual o copiar manualmente los cambios locales no committeados  
2. copiar `.env`  
3. generar y llevar un dump lógico de PostgreSQL  
4. opcionalmente ignorar MinIO  
5. reconstruir Neo4j solo si hace falta o llevar su volumen si querés estado exacto  
6. usar `integration/codex-0c8d-merge` como branch base  

Si yo fuera el arquitecto responsable, lo primero que haría antes de apagar la notebook actual sería:

- dump lógico de PostgreSQL
- copia segura de `.env`
- snapshot de los archivos locales sin commit
- prueba corta de arranque en la notebook nueva con `docker compose up -d --build api worker`

