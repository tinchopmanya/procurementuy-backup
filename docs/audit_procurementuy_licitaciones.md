# Auditoría de ProcurementUY como vertical de licitaciones

Fecha de auditoría: 2026-04-16

Base de evidencia de esta auditoría:

- inspección directa del repo local
- validación runtime sobre `http://localhost:8000`
- lectura de endpoints, servicios, schemas, modelos y docs vigentes
- ejecución real de checks y tests no destructivos

Convenciones de estado usadas en este documento:

- `integrado`: existe y fue verificado en runtime o test relevante
- `parcial`: existe y fue verificado, pero con cobertura incompleta o comportamiento desigual
- `prototipo aislado`: existe en el repo pero no está integrado como surface o flujo real
- `no verificado`: aparece en código o docs, pero no se confirmó en esta auditoría

## Capítulo 1. Qué es ProcurementUY (Licitaciones / Vertical)

Como vertical de licitaciones, ProcurementUY es un producto para ayudar a empresas a descubrir, entender y priorizar oportunidades de compra pública con menos fricción y más trazabilidad que una revisión manual de portales y documentos.

Explicado para alguien no técnico: no se limita a listar llamados. Intenta unir el llamado, los documentos del proceso, la evidencia extraída, el historial de adjudicaciones y el contexto del proveedor en un mismo flujo de lectura.

El flujo de usuario que hoy propone y que sí se observa en el repo es:

1. explorar llamados
2. filtrar y priorizar oportunidades
3. abrir el detalle de un tender
4. revisar documentos, cobertura y evidencia
5. abrir el perfil del proveedor cuando existe un RUT útil
6. complementar con una vista tipo graph cuando se busca contexto relacional

Sirve sobre todo para:

- empresas que ya venden al Estado
- empresas que quieren entrar al canal público y necesitan contexto
- analistas comerciales o consultores que hacen triage de oportunidades

## Capítulo 2. Propuesta de valor

La propuesta de valor real hoy es acelerar el análisis de una oportunidad pública sin pedirle al usuario que lea todo desde cero ni que confíe ciegamente en una caja negra.

Por qué es útil para una empresa que licita o quiere empezar:

- concentra información que normalmente está dispersa
- baja el tiempo para entender si un llamado amerita atención
- muestra contexto del proveedor y adjudicaciones previas
- permite una lectura evidence-first: si falta evidencia, la UI puede degradar en vez de inventar

Por qué no es solo “buscar llamados”:

- hay detalle de tender con documentos y cobertura
- hay Q&A y summary documental
- hay supplier profile por RUT
- hay graph para lectura relacional
- existe una base para alerts, watches y triage más continuo

El valor visible hoy es real, pero todavía acotado. La vertical está mejor posicionada para “decidir mejor y más rápido” que para “automatizar la decisión completa de licitar”.

## Capítulo 3. Arquitectura y tecnologías

### Implementado

Backend y contratos:

- `GET /api/v1/product/tenders`
- `GET /api/v1/product/tenders/{id}`
- `GET /api/v1/product/filters/options`
- `GET /api/v1/product/suppliers/{rut}/profile`
- `GET /api/v1/product/documents/{id}/summary`
- `POST /api/v1/product/documents/{id}/ask`
- `GET /api/v1/graph/procurement`
- `GET /api/v1/suppliers`
- `GET /api/v1/suppliers/{tax_id}`
- `GET /api/v1/suppliers/{tax_id}/awards`

Surfaces:

- `/product/`
- `/product-v2/`
- `/graph-v1/`
- `/supplier-v2/`
- `/app/` y `/app-v2/` como soporte operativo

Capas de datos usadas por esta vertical:

- tenders en PostgreSQL
- documentos descargados y persistidos
- `document_page_text`
- `document_segments`
- `extracted_facts`
- `suppliers`
- `supplier_award_history`
- scoring y decisiones sugeridas

### Integrado

Integrado de forma verificable hoy:

- browsing de tenders
- tender detail
- summary y ask documental
- supplier profile v2
- graph v1 como surface real

### Prototipo o lab

Todavía no integrados a esta vertical, aunque existen en repo:

- `award_price_benchmark_lab_v1`
- `bid_viability_simulator_v1`
- `competitor_concentration_lab_v1`
- `import_cost_estimator_v1`
- `pricing_intelligence_lab_v1`
- `risk_radar_web_v2`
- `marketing_landing_v1`

Estas piezas deben tratarse como `prototipo aislado`, no como parte ya integrada del producto de licitaciones.

## Capítulo 4. Riesgos técnicos

### Qué funciona

- tender list y tender detail
- contracts `product/*`
- supplier profile live por RUT
- graph surface y endpoint general
- summary/ask documental en contrato real

### Qué falta

- mejor correlación entre supplier, tenders, awards y graph
- más consistencia en taxonomías y rubros
- validación de surfaces nuevas con pruebas específicas
- promoción selectiva de labs según contrato live disponible

### Qué puede fallar

- datos upstream incompletos
- joins débiles cuando no hay identificador fuerte
- respuestas documentales cortas o insuficientes
- filtros o labels ruidosos

### Cobertura fuerte vs parcial

Fuerte:

- llamados y documentos persistidos
- supplier profile cuando hay RUT y historial de awards
- product browsing básico

Parcial:

- graph centrado en supplier específico
- QA documental profunda
- rubros/categorías
- enriquecimientos externos como DGI

### Riesgos de integración y de confianza del dato

El riesgo más importante hoy es de confianza del dato, no de “caída” del sistema. ProcurementUY ya puede mostrar cosas útiles, pero si se integran demasiado rápido módulos compuestos de pricing, riesgo o viabilidad, la experiencia puede sobreprometer respecto a la calidad real de los joins disponibles.

## Capítulo 5. Estado actual

### Qué está hecho y verificado hoy

Surfaces verificadas con `200`:

- `/app/`
- `/app-v2/`
- `/product/`
- `/product-v2/`
- `/graph-v1/`
- `/supplier-v2/?rut=210231300018&mode=live`

Endpoints verificados:

- `GET /api/v1/health`
- `GET /api/v1/health/db`
- `GET /api/v1/health/neo4j`
- `GET /api/v1/product/tenders?per_page=2`
- `GET /api/v1/product/filters/options`
- `GET /api/v1/product/suppliers/210231300018/profile`
- `GET /api/v1/suppliers?limit=3`
- `GET /api/v1/suppliers/210231300018`
- `GET /api/v1/graph/procurement?limit=10&depth=1`
- `GET /api/v1/graph/procurement?supplier_rut=210231300018&limit=10&depth=1`
- `GET /api/v1/product/tenders/{id}`
- `GET /api/v1/product/documents/{id}/summary`
- `POST /api/v1/product/documents/{id}/ask`

### Qué partes están integradas

- browsing y filtros básicos de producto
- tender detail
- summary/ask documental
- graph v1
- supplier-v2

### Cuáles siguen como lab aislado

- benchmark de adjudicación
- pricing intelligence
- análisis de competencia
- import cost estimator
- bid viability simulator
- risk radar
- marketing landing

### Qué verificaciones se corrieron realmente

- `pytest tests/test_health.py tests/test_graph_api.py tests/test_product_api.py tests/test_v2_shell_static_contracts.py -q`
- resultado: `42 passed`

### Hallazgos de runtime con datos reales

Para `RUT 210231300018`:

- supplier profile devolvió nombre real, awards, top organismos y monto histórico
- `evidence_summary.coverage` llegó como `high`
- `top_rubros` llegó vacío
- DGI llegó como `not_available`

Para graph:

- el endpoint general respondió con nodos y aristas
- el filtro por ese supplier real devolvió vacío

Para un tender muestreado:

- `summary` respondió `200`
- `ask` respondió `200`
- la evidencia devuelta fue escasa en esa muestra

## Capítulo 6. Cómo seguir (técnico)

Prioridad sugerida:

1. consolidar `supplier-v2`
2. mejorar joins entre tender, supplier, award y graph
3. endurecer QA documental sobre casos reales
4. recién después integrar el siguiente lab de alto valor

Orden recomendado de trabajo:

- pruebas y observabilidad de surfaces vivas
- data quality de filtros y joins
- mejor cobertura de graph
- luego integración selectiva de labs

Qué no conviene hacer todavía:

- integrar varios labs a la vez
- introducir bloques sintéticos débiles
- convertir pricing/risk/viability en promesa central antes de consolidar supplier + graph + product

## Capítulo 7. Cómo seguir (negocio)

Clientes objetivo más claros hoy:

- empresas que ya licitan
- empresas que quieren empezar a licitar
- consultoras o analistas comerciales

Propuesta comercial defendible hoy:

- discovery y triage de llamados
- lectura documental evidence-first
- contexto del proveedor por RUT

Verticales cercanas u oportunidades:

- pricing y benchmarking
- competencia y concentración
- importadores y estimación de costo
- viabilidad de oferta

Estas oportunidades son interesantes, pero hoy deben presentarse como pipeline de producto o portafolio de labs, no como capabilities plenamente integradas.

## Capítulo 8. Dashboard / qué se puede ver hoy

### Qué pantallas existen hoy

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
- `pricing_intelligence_lab_v1`
- `risk_radar_web_v2`
- `marketing_landing_v1`

### Qué puede ver hoy un cliente en un dashboard razonable

Un cliente podría ver hoy, con base real:

- listado de llamados
- detalle de oportunidad
- documentos y cobertura
- summary/ask documental
- perfil de proveedor/empresa
- vista de relaciones tipo graph

### Cuáles están más maduras

Las surfaces más logradas hoy son:

- `supplier-v2`, porque combina utilidad inmediata, claridad y un contrato live real
- `graph-v1`, porque ofrece una vista relacional muy potente y profesional, aunque todavía con cobertura desigual en algunos casos

### Cuáles faltan integrar

Faltan integrar de forma seria:

- benchmark de adjudicaciones
- pricing intelligence
- competencia y concentración
- import cost estimator
- bid viability
- risk radar

## Capítulo 9. Fuentes de datos y cómo se entrelazan

### Fuentes principales de esta vertical

- ARCE llamados vigentes `integrado`
- historial de adjudicaciones ARCE `integrado`
- documentos asociados al proceso `integrado`
- textos por página y segmentos documentales `integrado`
- facts/evidencia extraída `integrado`
- proveedores con identidad RUPE `integrado`
- DGI `parcial`
- tipos de cambio BCU `integrado`
- resoluciones TCR `parcial`
- graph/read model `parcial`
- labs de benchmark/pricing/risk `prototipo aislado`

### Cómo se conectan las fuentes

Relación base de negocio:

- `organismo` compra o convoca
- `tender` representa el llamado
- `documento` pertenece al tender
- `fact/evidence` se extrae del documento
- `supplier` se identifica por RUT o nombre normalizado
- `award` conecta tender, buyer y supplier en el historial

Joins auditados en el modelo:

- `document.tender_id -> tender.id`
- `document_page_text.document_id -> document.id`
- `document_segment.document_id -> document.id`
- `extracted_fact.document_id -> document.id`
- `supplier_award_history.supplier_tax_id` y `supplier_award_history.supplier_id`
- `supplier.tax_id`
- `tender.buyer_id -> organization.id`

### Qué parte es dato fuerte

Dato relativamente fuerte hoy:

- llamados persistidos
- documentos asociados
- adjudicaciones históricas en `supplier_award_history`
- RUT cuando existe explícitamente
- montos convertidos usando `fx_rates`

### Qué parte es enriquecimiento fuerte pero no soberano

- RUPE como identidad registral
- DGI como estado fiscal cuando está disponible
- TCR como contexto institucional adicional

### Qué parte es cobertura parcial o proxy

- facts inferidos desde texto documental
- rubros/categorías derivadas
- graph como capa de exploración
- módulos de benchmark/pricing/competencia cuando dependen de joins aún no consolidados

### Cómo se conectan scoring, dossier y graph

- el `tender` alimenta scoring y coverage en el detail de producto
- los documentos y facts alimentan summary/ask y key evidence
- el supplier profile usa joins por RUT y awards history
- el graph intenta cruzar tender, supplier y organización en una vista relacional

La conclusión técnica y comercial es la misma: la vertical ya tiene una base fuerte en llamados, documentos y suppliers, pero varios módulos más “inteligentes” todavía dependen de cobertura parcial o de joins que necesitan consolidarse antes de presentarse como producto maduro.
