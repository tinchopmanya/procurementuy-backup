# Web UI

`apps/web` contiene la capa minima de presentacion del flujo actual.

En este milestone no hay build step ni framework adicional: la UI es estatica, se sirve desde la API en `/app/` y consume los endpoints ya existentes del backend.

Pantallas incluidas:

- inbox de oportunidades
- detalle de tender
- alerts
- tasks

Objetivo del slice:

- volver operable el backend actual sin agregar auth compleja ni complejidad prematura
- priorizar lectura operativa, velocidad y trazabilidad sobre estetica
- mantener compatibilidad con PostgreSQL como source of truth
