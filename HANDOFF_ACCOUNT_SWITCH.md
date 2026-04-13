# HANDOFF ACCOUNT SWITCH — procurementuy

## Estado actual
- Proyecto: procurementuy
- Vertical actual: procurement_uy
- Alembic: 20260412_0014 (head)
- Stack: Docker / Postgres / Neo4j / API / worker / MinIO
- Dashboard explainable funcionando
- Discovery y Ops funcionando

## Progreso estimado
- procurement_uy operativo: ~98%
- core reusable roadmap maestro: ~71%

## Milestones cerrados
- M6 — Discovery governance lite
- M6.1 — governance-aware downloader
- M6.2 — queue-driven download execution
- M7 — procurement enrichment real
- M7.1 — hardening enrichment real
- M7.2 — supplier awards history soberana
- M7.3 — conservative supplier linking for live tenders
- M7.4 — supplier evidence acquisition
- M7.5 — legacy & archive evidence extraction
- M7.6 — supplier evidence to strong facts
- M7.7 — linker-grade supplier fact filtering
- M7.8 — linker-grade tax id extraction

## Estado funcional real
Ya existe:
- pipeline documental real
- extracción PDF + no-PDF + archives
- scoring / alerts / workflow
- dashboard explainable
- supplier view
- awards history soberana
- evidence acquisition y strong facts
- matching conservador intacto

## Gap actual
El cuello ya no es parser general, ni UI, ni matching más laxo.
El gap actual es priorizar mejor documentos/entries vivos donde aparezca evidencia de adjudicación útil:
- nombre + RUT
- contexto de adjudicación
- resoluciones / tablas / anexos relevantes

## Próximo milestone
M7.9 — adjudication evidence targeting

## Prompt siguiente
Continuar desde el estado actual del repo. No rehacer M7.x.

OBJETIVO
Ejecutar `M7.9 — adjudication evidence targeting`.

CONTEXTO ACTUAL
- M7.8 ya dejó extracción linker-grade para pares nombre + RUT en contexto fuerte
- el matching conservador sigue intacto y no debe tocarse
- la validación controlada funciona
- el gap actual está en la base viva reciente: siguen apareciendo pocos casos donde el patrón explícito nombre+RUT exista en los documentos que hoy estamos priorizando
- el cuello ya no es parser general ni UI; es targeting/priorización de evidencia

FOCO CONCRETO
1. Analizar qué tipos de documentos/entries vivos contienen con más frecuencia evidencia de adjudicación útil
2. Priorizar en el pipeline documental y/o en la lectura de entries:
   - resoluciones de adjudicación
   - cuadros/tablas de adjudicación
   - anexos con proveedor adjudicatario
   - entries embebidas en archives con nombres de archivo sugerentes
3. Agregar heurísticas explícitas de targeting por:
   - nombre del archivo
   - título del documento
   - tipo de adjunto
   - palabras clave del entry
4. Medir si el targeting mejora:
   - `award_supplier_tax_id`
   - pares nombre+RUT útiles
   - casos `linker_grade`
5. No relajar el linker conservador
6. No abrir nuevos verticales
7. No tocar search/grafo todavía

OBJETIVOS FUNCIONALES
- priorizar documentos y entries con más probabilidad de contener adjudicación real
- reflejar en API/UI/ops qué documentos quedaron marcados como:
  - adjudication_candidate
  - supplier_evidence_candidate
  - low_value_document
- mejorar la tasa de evidencia útil en la muestra viva reciente
- dejar trazabilidad de por qué un documento fue priorizado

RESTRICCIONES
- No rehacer arquitectura
- No meter OCR/LLM nuevo salvo necesidad mínima y muy justificada
- No inventar supplier links
- No romper M6.x ni M7.x
- No degradar la política conservadora de matching

VALIDACIÓN ESPERADA
1. tests nuevos o ajustados para targeting/priorización
2. al menos una corrida real o controlada donde aumenten los casos útiles o al menos mejore la tasa de targeting de documentos correctos
3. evidencia de que la mejora viene de mejor selección de evidencia, no de matching más laxo
4. documentación honesta de límites restantes

DOCUMENTACIÓN
Actualizar:
- README.md
- ROADMAP_STATUS.md

FORMATO DE ENTREGA
A. ANALISIS CORTO
B. IMPLEMENTACION
C. VALIDACION
D. DOCUMENTACION
E. SIGUIENTE PASO RECOMENDADO