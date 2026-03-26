# Procurement Intelligence UY

Bootstrap inicial de un MVP de procurement intelligence para Uruguay.

## Objetivo del milestone 1

Dejar una base funcional, simple y mantenible para iterar:

- API en FastAPI
- PostgreSQL 16 como fuente principal de verdad
- Neo4j 5 como proyeccion
- MinIO como almacenamiento S3-compatible
- Alembic para migraciones
- pytest para pruebas basicas
- Docker Compose para entorno local

## Estructura

```text
apps/
  api/
  worker/
  web/
libs/
  contracts/
  db/
  utils/
infra/
  docker/
scripts/
```

## Requisitos

- Docker Desktop
- Python 3.12+

## Variables de entorno

1. Copiar `.env.example` a `.env`
2. Ajustar valores si hace falta

En PowerShell:

```powershell
Copy-Item .env.example .env
```

## Levantar el stack completo

```powershell
docker compose up --build
```

Servicios principales:

- API: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`
- PostgreSQL: `localhost:5432`
- Neo4j Browser: `http://localhost:7474`
- MinIO Console: `http://localhost:9001`

## Health checks

- `GET /api/v1/health`
- `GET /api/v1/health/db`
- `GET /api/v1/health/neo4j`

Ejemplos:

```powershell
Invoke-RestMethod http://localhost:8000/api/v1/health
Invoke-RestMethod http://localhost:8000/api/v1/health/db
Invoke-RestMethod http://localhost:8000/api/v1/health/neo4j
```

## Migraciones

Con Docker:

```powershell
docker compose run --rm api alembic upgrade head
```

Local con virtualenv:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -e .
alembic upgrade head
```

## Tests

Local:

```powershell
pytest
```

Con Docker:

```powershell
docker compose run --rm api pytest
```

## Worker

El worker de este milestone es deliberadamente simple: inicia dependencias compartidas, valida conectividad base y queda listo para absorber tareas asincronas futuras sin introducir complejidad prematura.

En Docker Compose local, el worker espera a que PostgreSQL y Neo4j esten `healthy` antes de arrancar. PostgreSQL sigue siendo la fuente principal de verdad y Neo4j se trata como una proyeccion; por eso el bootstrap del worker hace un retry corto de conectividad a Neo4j para absorber la ventana de arranque del contenedor sin agregar orquestacion extra.

## Web

`apps/web` queda como placeholder minimo para el siguiente milestone.
