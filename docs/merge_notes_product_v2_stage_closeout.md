# Merge notes: product-v2 stage closeout

## Conclusion de readiness

- `ready_for_internal_demo`

La experiencia principal de `product-v2` ya es suficientemente coherente para demo o piloto interno:

- tender detail entendible
- `Resumen de inteligencia observable` util para orientar rapido
- drill-downs accesibles cuando hace falta profundidad
- lenguaje prudente y coverage-aware
- sin depender de capacidades nuevas para cerrar la etapa

## Casos revisados

- `4032438f-9ba4-4a00-83a8-d727ebe8bcd5`
  - coverage alta
  - el overview ya orienta bien
  - el risk drill-down agrega sobre todo trazabilidad puntual
- `68717acf-f195-4719-b6a3-8cce2d2318ac`
  - coverage parcial
  - el overview ya cubre lo importante
  - el drill-down suma poco mas que reetiquetar evidencia incompleta
- `800e987a-937e-47de-9569-51bda4d47944`
  - pocas señales
  - overview suficiente
  - drill-down con valor marginal
- `0356a1d3-45c9-4e6e-a7d6-6ec757313614`
  - sin cobertura documental
  - overview mas señales compactas absorbidas ya alcanza para orientar
  - drill-down sigue sirviendo como trazabilidad opcional

## Mejoras menores no bloqueantes

- `P1`
  - ajustar copy para distinguir mejor entre `sin comparables` y `problema del sistema` cuando benchmark/import/pricing quedan `insufficient`
  - mejorar el empty state de concentracion cuando no hay universo comparable suficiente
  - reemplazar `org_name` vacio por una etiqueta mas humana y consistente en todas las vistas

- `P2`
  - consolidar warnings duplicados entre overview y drill-downs en algunos casos parciales
  - agregar breadcrumb o retorno mas explicito desde drill-downs al tender detail principal
  - refinar labels de coverage para que `partial` y `insufficient` se lean mas rapido en demo

- `P3`
  - ampliar cobertura comparable historica para benchmark y concentracion
  - mejorar contexto importador observable en mas tenders
  - seguir absorbiendo micro-senales solo si el uso real lo justifica

## Backlog explicitamente fuera de esta etapa

- identidad v3.1
- `graph-v1`
- backfill o apply adicional
- nuevas capacidades grandes
- rediseño visual amplio
- reescritura de arquitectura de producto

## Siguiente paso recomendado

- pasar a mantenimiento menor guiado por uso real: recoger feedback de demo interna y ejecutar solo mejoras chicas priorizadas
