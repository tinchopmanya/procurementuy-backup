# CLAUDE.md

## 1. PROPOSITO DEL REPO

ProcurementUY / PliegoClaro Licitaciones tiene dos carriles distintos:

- nucleo reusable congelado
- vertical licitaciones como producto visible

Regla: no mezclar decisiones de core con polish de producto, shell comercial o UX visible salvo que el milestone lo pida de forma explicita.

## 2. RUTA CANONICA Y DISCIPLINA OPERATIVA

Ruta canonica de trabajo:

- `C:\dev\procurementuy`

Reglas duras:

- no crear worktrees nuevos salvo autorizacion explicita
- no trabajar en `detached HEAD`
- no usar otra ruta fisica del repo
- no mezclar lectura en una carpeta y edicion en otra

Chequeo obligatorio al inicio:

1. `git rev-parse --show-toplevel`
2. `git branch --show-current`
3. `git worktree list`

Si la ruta activa no es `C:\dev\procurementuy`, parar y corregir antes de tocar nada.

## 3. FRONTERA CORE VS VERTICAL

### Core reusable

- `observable intelligence core` esta congelado
- no tocar salvo bug real o milestone explicito de core
- no mover cosas al core por intuicion

### Vertical licitaciones

- shell comercial
- `product-v2`
- `supplier-v2`
- labs y drill-downs
- packaging comercial y navegacion visible

Regla: si el cambio es visible para usuario, casi siempre pertenece a la vertical, no al core.

## 4. REGLAS DE TRABAJO

- cambios pequenos y bien integrados
- primero auditar, despues tocar
- no abrir features nuevas por inercia
- no romper compatibilidad visible si no hace falta
- no vender humo sobre auth externa o billing si no existen
- preferir pruebas reales
- cuando haya duda entre diseno y backend, separar claramente el milestone

## 5. DECISIONES DE PRODUCTO ACTUALES

- licitaciones esta en modo `piloto guiado serio`
- auth externa real sigue pendiente
- billing real sigue pendiente
- el core esta `frozen`
- nuevas verticales no se abren todavia como producto visible sin boundary claro
- `graph-v1` e identidad v3.1 no se reabren salvo bug real o consistencia visible minima

## 6. COMO USAR CLAUDE EN ESTE REPO

- para diseno o UI fuerte: permitido
- para tocar core: solo si el milestone lo pide explicitamente
- para producto visible: mantener foco en shell, navegacion, supplier/profile y `product-v2`

Siempre explicitar si el cambio pertenece a:

- `core`
- `adapter`
- `vertical`
- `shell comercial`

## 7. CHECKLIST DE INICIO DE SESION

- verificar ruta
- verificar branch
- verificar worktrees
- leer `README.md` y roadmap si el cambio es grande
- auditar antes de tocar
- definir si el cambio es core o vertical

## 8. CHECKLIST DE CIERRE

- que cambio
- que no cambio
- tests corridos
- si hubo cambios visibles
- si hubo cambios de rutas
- si se toco shell, producto, supplier o core
- pendientes honestos

## 9. FLUJO DE MERGES

- no mergear directo a `main` si el trabajo viene de rama temporal o de integracion
- primero validar runtime y tests
- resolver conflictos fuera de `main`
- no usar `ours` o `theirs` a ciegas
- si hay dos lineas utiles, buscar superset funcional

Antes de cerrar un merge revisar:

1. `git status`
2. `git branch --show-current`
3. `git diff --name-only --diff-filter=U`

Si hay conflictos pendientes o dudas de runtime, no mergear.

## 10. VALIDACION DE RUNTIME

Para cambios visibles, no cerrar solo con tests.

Verificar segun corresponda:

- `/`
- `/access`
- `/account`
- `/pricing`
- `/help`
- `/product-v2/`
- `/supplier-v2/`
- `/graph-v1/`

Si se usa `uvicorn` local fuera de Docker:

- setear `DATABASE_URL` a localhost
- no mezclar API Docker y `uvicorn` local sobre el mismo puerto

Regla: tests verdes no reemplazan verificacion de runtime en superficies visibles.

## 11. REGLA DE ORO

En este repo, primero mantener disciplina operativa y separacion de carriles; despues optimizar.
