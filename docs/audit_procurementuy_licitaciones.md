# Auditoría de ProcurementUY como vertical de licitaciones

Fecha de auditoría: 2026-04-16

Base de evidencia usada en esta auditoría:

- inspección directa del repo local
- validación runtime sobre `http://localhost:8000`
- lectura de endpoints, servicios, tests y docs vigentes
- ejecución real de checks y tests no destructivos

Convenciones de estado usadas en este documento:

- `integrado`: existe y fue verificado en runtime o test relevante
- `parcial`: existe y fue verificado, pero con cobertura incompleta o comportamiento desigual
- `prototipo aislado`: existe en el repo pero no está integrado como surface o flujo real
- `no verificado`: aparece en código/docs, pero no se confirmó en esta auditoría

## Capítulo 1. Qué es ProcurementUY (Licitaciones / Vertical)

Como vertical de licitaciones, ProcurementUY es una herramienta para ayudar a empresas y operadores a entender llamados públicos, documentos, adjudicaciones y proveedores de forma más rápida y trazable que una búsqueda manual en portales oficiales.

El problema que busca resolver es doble:

- descubrir oportunidades relevantes
- reducir incertidumbre documental y comercial antes de decidir si vale la pena licitar

El flujo de usuario que hoy se ve en el repo y en runtime es este:

1. explorar llamados y filtros
2. abrir detalle de un tender
3. revisar documentos y evidencia
4. consultar supplier profile por RUT
5. complementar con vista de graph cuando haga sentido

Ese flujo existe `integrado` en varias piezas, aunque no toda la vertical está igualmente madura.

## Capítulo 2. Propuesta de valor

Para un cliente o inversor, la propuesta de valor real hoy no es “automatizar toda la decisión de licitar”, sino dar una base más usable y evidence-first para analizar oportunidades públicas.

Valor actual visible:

- centraliza tenders y documentos en una surface más operable
- baja fricción para entender un llamado sin leer todo a mano
- permite ver supplier activity y adjudicaciones históricas en una vista dedicada
- incorpora criterio conservador: cuando falta evidencia, la UI puede degradar en vez de inventar

Por qué es útil para empresas que ya licitan o quieren empezar:

- mejora velocidad de triage
- reduce dependencia de lectura manual dispersa
- aporta contexto de proveedor y adjudicaciones
- habilita saved searches, watches y alert profiles en el boundary de producto

La promesa comercial hoy debe mantenerse acotada: la vertical es `integrada` en lo esencial, pero todavía tiene cobertura desigual en graph, QA documental profundo y labs analíticos.

## Capítulo 3. Arquitectura y tecnologías

### Implementado y verificado hoy

Surfaces `integradas`:

- `/product/`
- `/product-v2/`
- `/graph-v1/`
- `/supplier-v2/`
- `/app/` y `/app-v2/` como surfaces operativas complementarias

APIs `integradas` y verificadas:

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

Capas técnicas observadas:

- read model en PostgreSQL
- servicios de `product`, `supplier`, `graph`, `document`, `alert`, `task`
- extracción documental deterministic-first
- jobs de ingestión, extracción, scoring y sincronización de evidencias externas
- surfaces estáticas desacopladas del backend por contratos HTTP

### Implementado pero con cobertura parcial

- graph de procurement `parcial`
  - endpoint y surface vivos
  - subgrafo por un `supplier_rut` real consultado devolvió vacío
- QA documental `parcial`
  - `summary` y `ask` responden
  - la muestra auditada devolvió poco grounding útil
- supplier enrichment externo `parcial`
  - RUPE aparece fuerte
  - DGI en el supplier auditado llegó como `not_available`
  - rubros frecuentes llegaron vacíos en la muestra consultada

### Prototipo o no integrado

Estas piezas existen en repo, con intención de producto, pero hoy son `prototipo aislado`:

- `award_price_benchmark_lab_v1`
- `bid_viability_simulator_v1`
- `competitor_concentration_lab_v1`
- `import_cost_estimator_v1`
- `pricing_intelligence_lab_v1`
- `risk_radar_web_v2`
- `marketing_landing_v1`

## Capítulo 4. Riesgos técnicos

### Qué funciona

- tender list y tender detail
- product boundary estable
- supplier profile live por RUT
- shells y surfaces v1/v2 principales
- graph endpoint general
- document summary/ask en contrato real

### Qué falta

- mejor cobertura y consistencia de graph sobre entidades reales
- mayor robustez en enrichment derivado
- integración gradual de labs solo donde ya exista contrato live confiable
- pruebas explícitas para surfaces nuevas como `/supplier-v2/`

### Qué puede fallar

- calidad desigual de datos upstream
- links incompletos entre tender, supplier, awards y graph
- respuestas documentales demasiado escuetas en casos con poco grounding
- bloques de UI que serían tentadores comercialmente pero aún no tienen soporte fuerte

### Cobertura fuerte vs parcial

Cobertura fuerte:

- tender browsing y product contracts básicos
- supplier profile con awards, top organismos y snapshot comercial
- surfaces principales accesibles por URL local

Cobertura parcial:

- graph orientado a supplier específico
- taxonomías/rubros
- señales o insights compuestos
- QA documental profunda en muestras variables

### Riesgo de confianza del dato

El mayor riesgo no es técnico puro sino de sobrepromesa. Hoy el sistema ya puede mostrar evidencia útil, pero no conviene vender como “inteligencia completa” lo que todavía depende de cobertura parcial, heurísticas o enlaces incompletos entre modelos.

## Capítulo 5. Estado actual

### Qué está hecho y verificado hoy

Surfaces con `200` verificado en esta auditoría:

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

### Qué partes están integradas y cuáles siguen como lab

`integrado`

- tender/product browsing
- supplier profile V2 montado como surface real
- graph v1 como surface y endpoint
- document summary/ask dentro de `/product/`

`prototipo aislado`

- benchmark de adjudicación
- viabilidad de oferta
- concentración competitiva
- estimador de costo importado
- pricing intelligence
- risk radar
- marketing landing

### Qué se verificó en datos reales

Para `RUT 210231300018`:

- supplier profile devolvió nombre real, awards, monto histórico, top organismos y awards recientes
- `evidence_summary.coverage` llegó como `high`
- `top_rubros` llegó vacío
- DGI llegó como `not_available`

Para graph:

- sin filtro de supplier devolvió nodos y aristas
- con `supplier_rut=210231300018` devolvió vacío

Para documento de un tender muestreado:

- `summary` respondió `200`
- `ask` respondió `200`
- la evidencia fue escasa en la muestra auditada

### Tests y verificaciones realmente corridos

- `pytest tests/test_health.py tests/test_graph_api.py tests/test_product_api.py tests/test_v2_shell_static_contracts.py -q`
- resultado: `42 passed`

Nota importante:

- `tests/test_v2_shell_static_contracts.py` cubre shells v2 y `graph-v1`, pero en la lectura hecha no incluye todavía una aserción específica para `/supplier-v2/`

## Capítulo 6. Cómo seguir (técnico)

Prioridad sugerida de integración:

1. consolidar `supplier-v2` como feature live ya montada
2. mejorar calidad de joins y cobertura entre tender, supplier y graph
3. endurecer QA documental evidence-first sobre casos reales
4. luego promover el siguiente slice con menor riesgo y mayor valor

Orden recomendado de trabajo:

- pruebas y observabilidad de surfaces ya montadas
- data quality de filtros, organizaciones y supplier mappings
- mejoras incrementales del graph real
- recién después integración selectiva de labs

Qué no conviene hacer todavía:

- integrar varios labs analíticos a la vez
- vender señales compuestas sin soporte de datos fuerte
- introducir bloques como `risk_comments`, `executive_summary` o insights sintéticos débiles
- romper surfaces estables para perseguir una UX nueva sin contrato más fuerte

## Capítulo 7. Cómo seguir (negocio)

Clientes objetivo más claros hoy:

- empresas que ya venden al Estado
- empresas que quieren empezar a licitar y necesitan inteligencia básica confiable
- consultoras comerciales o partners que acompañan procesos de licitación

Propuesta comercial más defendible hoy:

- discovery y triage de oportunidades
- lectura documental evidence-first
- supplier intelligence básica por RUT

Oportunidades de producto cercanas, pero no listas para integrar todas juntas:

- pricing/benchmarking
- análisis de competencia
- importadores y estimación de costo
- viabilidad de oferta

Estas líneas son prometedoras, pero hoy conviene tratarlas como portafolio de labs y no como feature set plenamente integrado.

## Capítulo 8. Dashboard / qué se puede ver hoy

### Pantallas existentes hoy

`integrado`

- dashboard operativo `/app/`
- dashboard operativo paralelo `/app-v2/`
- product surface `/product/`
- product surface paralela `/product-v2/`
- procurement graph `/graph-v1/`
- supplier profile `/supplier-v2/`

`prototipo aislado`

- `award_price_benchmark_lab_v1`
- `bid_viability_simulator_v1`
- `competitor_concentration_lab_v1`
- `import_cost_estimator_v1`
- `pricing_intelligence_lab_v1`
- `risk_radar_web_v2`
- `marketing_landing_v1`

### Qué se puede mostrar hoy en una demo real

Se puede mostrar hoy, con respaldo técnico razonable:

- exploración de tenders
- detalle de tender
- summary y ask documental con postura conservadora
- graph general
- supplier-v2 por un RUT real

Lo más maduro hoy para una demo comercial seria:

- product browsing
- supplier-v2
- separación entre surface operacional y surface de producto

Qué necesita integración o endurecimiento antes de mostrarse como capability madura:

- graph por proveedor específico
- labs de pricing/risk/import/competencia
- claims fuertes sobre cobertura documental total o inteligencia comercial compuesta
