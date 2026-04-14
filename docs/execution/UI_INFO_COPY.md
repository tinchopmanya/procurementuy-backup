# UI Info Copy

Objetivo:
- textos cortos y reutilizables para info buttons, tooltips y help text
- mantener tono claro, explicable y honesto

## Principios De Copy

- no inventar precision que el sistema no tiene
- decir cuando algo es evidencia, cuando es heuristica y cuando es dato oficial degradado
- separar lenguaje para fundador, operador e inversor
- evitar prometer IA magica

## Copy Base Reutilizable

### Evidencia

- `Aca se ven datos de pliegos, resoluciones y adjuntos que fueron cruzados y validados con trazabilidad documental.`
- `Cada hecho visible deberia poder rastrearse a un documento, pagina o snippet concreto.`
- `Si una senal no tiene evidencia suficiente, la UI debe mostrarla como parcial o no concluyente.`

### Procurement enrichment

- `Este panel combina evidencia del llamado con cruces contra fuentes publicas como RUPE, BCU, TCR y adjudicaciones historicas cuando existen.`
- `El objetivo no es adivinar proveedores; es mostrar solo relaciones defendibles y explicables.`

### Estado degradado

- `La fuente oficial respondio en modo degradado o incompleto. El dato se muestra con cautela y no debe leerse como confirmacion positiva.`

## Dashboard Operativo

### Inbox

Titulo ayuda:
- `Bandeja operativa de oportunidades`

Tooltip:
- `Aca ves llamados activos con score, deadlines y senales operativas para decidir rapido que seguir, revisar o descartar.`

Help text corto:
- `Esta vista prioriza operacion diaria. No reemplaza la lectura del pliego ni una decision comercial final.`

### Tender detail

Tooltip:
- `Aca se concentra la ficha evidence-first del llamado: documentos, facts, score, alertas, tareas y contexto de proveedor cuando existe evidencia suficiente.`

Help text corto:
- `Si falta evidencia fuerte, el sistema debe dejarlo explicito en vez de forzar una conclusion.`

### Score panel

Tooltip:
- `El score actual es deterministic-first y explicable. Resume senales operativas ya detectadas; no es una decision automatica soberana.`

### Supplier evidence by document

Tooltip:
- `Este panel muestra que documento aporta evidencia usable de proveedor y cual no. Sirve para distinguir adjudicacion real de texto contractual generico o contexto del comprador.`

### Alerts

Tooltip:
- `Las alertas resumen riesgos, deadlines o condiciones que merecen atencion. Son explicables y salen del pipeline actual, no de un modelo opaco.`

### Tasks

Tooltip:
- `Las tareas convierten alertas y score en acciones operativas minimas. Hoy son una capa simple de workflow, sin asignacion avanzada ni tenancy.`

### Ops summary

Tooltip:
- `Esta vista monitorea salud de pipeline, cobertura documental, descargas, issues y cuellos de botella del sistema operativo.`

### Ops funnel

Tooltip:
- `El funnel muestra cuanto del flujo ya paso por ingesta, documentos, texto, facts, score y workflow.`

### Discovery

Tooltip:
- `Aca se ve el triage de datasets y recursos antes de descargar. La idea es catalogar, puntuar, decidir y luego bajar solo lo que aporta valor real.`

### Download queue

Tooltip:
- `La cola refleja decisiones de descarga y su estado operativo real: pendiente, corriendo, completada, bloqueada o diferida.`

## Dashboard De Producto

Nota:
- hoy no existe una surface separada del dashboard operativo
- este copy queda listo para cuando se abra sin tocar tablas internas

### Tender explorer

Tooltip:
- `Explora oportunidades por organismo, tipo, fecha y estado usando contratos API estables del core.`

### Tender summary card

Tooltip:
- `Esta tarjeta resume una oportunidad para lectura rapida: deadline, score, volumen documental y estado.`

### Supplier profile

Tooltip:
- `El perfil del proveedor cruza identidad, registros publicos, adjudicaciones historicas y actividad observable para dar contexto defendible.`

### Product trust copy

- `El producto no promete certeza donde la fuente no la trae. Prioriza evidencia verificable y memoria operativa por encima de automatizacion vistosa.`

### Product no-direct-table copy

- `Esta superficie consume contratos API del core. No depende de leer tablas internas del sistema.`

## Copy Por Persona

### Fundador

- `Hoy ya existe una base operativa real para procurement Uruguay: ingesta, documentos, evidencia, score, alertas, tareas y enrichment explicable.`
- `Lo que falta no es rehacer el vertical; es cerrar la frontera de plataforma para separar core, producto y ejecucion futura.`

### Operador

- `Usa Inbox, Tender detail, Ops y Discovery para ver que entro, que se proceso, donde hay evidencia y que necesita accion manual.`
- `Si un dato aparece como parcial o degradado, tomalo como senal para revisar, no como confirmacion automatica.`

### Potencial inversor

- `El valor defendible no esta en resumir documentos con IA. Esta en el pipeline evidence-first, la trazabilidad, el cruce de fuentes y la memoria operativa.`
- `Procurement Uruguay ya funciona como primer vertical; el siguiente salto es convertir esta base en un core reusable con contratos y boundaries claros.`

## Microcopy De Honestidad Tecnica

- `Evidencia suficiente`
- `Evidencia parcial`
- `Sin evidencia concluyente`
- `Match heuristico`
- `Dato oficial degradado`
- `Link conservador`
- `No se encontro proveedor defendible`
- `Documento de bajo valor para supplier linking`
- `Resolucion administrativa, no adjudicacion real`

## CTA Sugeridos

- `Abrir tender`
- `Ver evidencia`
- `Revisar documento`
- `Abrir proveedor`
- `Ver pipeline`
- `Ejecutar queue`
- `Recalcular decisiones`
- `Ir a Ops`
- `Volver al inbox`
