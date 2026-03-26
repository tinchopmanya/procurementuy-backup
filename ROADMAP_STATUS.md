# ROADMAP STATUS

Fecha de actualizacion: 2026-03-26

## Estado general

Milestone 1: completado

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
- No hay ingestion real de fuentes de compras publicas todavia.
- MinIO se inicializa como infraestructura disponible, pero aun no existe flujo de carga de documentos.

## Siguiente foco recomendado

Milestone 2: ingestion inicial de oportunidades y documentos desde una primera fuente uruguaya, con persistencia en PostgreSQL y metadatos listos para futuras proyecciones.

