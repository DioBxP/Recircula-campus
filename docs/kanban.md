# Kanban · políticas, WIP y métricas

## Tablero (GitHub Projects)

Columnas (campo **Status** del proyecto):

| Columna | Política de **entrada** | Política de **salida** | Límite WIP |
|---|---|---|---|
| **Backlog** | Historia escrita con el formato *Como… quiero… para…* | Tiene prioridad (MoSCoW) y se estimó valor/esfuerzo | — |
| **Listo** | Tiene criterios de aceptación verificables y no tiene dependencias abiertas | Una pareja la toma | — |
| **En desarrollo** | Hay una pareja asignada (conductor y observador) y una rama creada | Existen pruebas de los criterios, el código pasa en local y se abrió el PR | **2** |
| **En revisión/pruebas** | Hay un PR abierto y la CI está corriendo | CI en verde **y** la aprobó otra persona que no programó la tarjeta | **2** |
| **Hecho** | Cumple la definición de terminado | — | — |

**Regla de flujo:** si una columna está en su límite, nadie empieza trabajo nuevo. Primero se ayuda a terminar lo que está en curso: se revisa un PR o se desbloquea una tarjeta.

## Definición de terminado (DoD)

1. Se cumplen los criterios de aceptación de la historia.
2. Las pruebas automatizadas pasan en la CI; las reglas nuevas tienen casos positivos y negativos.
3. El código fue revisado por otra persona (aprobación del PR).
4. La documentación está actualizada: README, modelos o trazabilidad, si cambian.
5. La tarjeta tiene registradas sus fechas de entrada y salida de cada columna.

## Bloqueos

- Una tarjeta bloqueada lleva la etiqueta `bloqueada` y un comentario con **qué la bloquea, desde cuándo y quién la destraba**.
- Los bloqueos se revisan primero en cada sesión de trabajo. En las métricas se cuenta cuántos días estuvo bloqueada cada tarjeta.

## Métricas (se miden cada semana)

Fechas que registra cada tarjeta: **creación** (entra a Backlog), **compromiso** (entra a Listo), **inicio** (entra a En desarrollo) y **fin** (entra a Hecho).

| Métrica | Desde | Hasta | Cómo se calcula |
|---|---|---|---|
| **WIP** | — | — | Tarjetas en *En desarrollo* + *En revisión/pruebas* en el momento de la revisión (máx. 4) |
| **Throughput** | — | — | Tarjetas que llegaron a *Hecho* durante la semana |
| **Tiempo de ciclo** | Entra a *En desarrollo* | Entra a *Hecho* | Días hábiles; se reporta el promedio y el máximo de la semana |
| **Tiempo de entrega (lead time)** | Entra a *Listo* (compromiso) | Entra a *Hecho* | Días hábiles; promedio de la semana |

> Se eligió *Listo* como inicio del tiempo de entrega porque es el momento en que el equipo se compromete. El tiempo que pasa en *Backlog* es inventario, no espera del cliente.

### Registro semanal (completar con datos REALES del tablero)

| Semana | WIP promedio | Throughput | Ciclo prom. (días) | Ciclo máx. | Entrega prom. (días) | Bloqueos (días) | Observación / mejora decidida |
|---|---|---|---|---|---|---|---|
| 1–7 nov | | | | | | | |
| 8–14 nov | | | | | | | |
| 15–21 nov | | | | | | | |
| 22–27 nov | | | | | | | |

Ejemplos de mejoras de flujo que se pueden justificar con los datos: bajar el WIP de revisión a 1 si los PR se acumulan; acordar revisar los PR en menos de 24 h; dividir historias con ciclo mayor a 4 días.

### Registro de fechas por tarjeta

| Tarjeta | Creación | Listo | En desarrollo | En revisión | Hecho | Días bloqueada | Pareja |
|---|---|---|---|---|---|---|---|
| HU-01 | | | | | | | |
| HU-02 | | | | | | | |
| HU-03 | | | | | | | |
| HU-04 | | | | | | | |
| HU-05 | | | | | | | |
| HU-06 | | | | | | | |
| HU-07 | | | | | | | |
| HU-08 | | | | | | | |
| HU-09 (CR-01) | | | | | | | |
| HU-10 | | | | | | | |

## Configurar el tablero en GitHub Projects

1. En GitHub: **Projects → New project → Board**. Nómbrelo *ReCircula Campus*.
2. Edite el campo **Status** para que tenga exactamente: Backlog, Listo, En desarrollo, En revisión/pruebas, Hecho.
3. En cada columna, use **⋯ → Set limit** para fijar el límite WIP (2 en *En desarrollo* y en *En revisión/pruebas*).
4. Cree las historias como *issues*: `bash scripts/crear_issues_github.sh <usuario>/<repo>` (requiere `gh auth login`).
5. Agregue al proyecto los campos **Fecha inicio** y **Fecha fin** (tipo *Date*) y **Pareja** (texto).
6. En **Workflows** del proyecto, active *Item added → Backlog* y *Pull request merged → Hecho*.
7. Tome una captura del tablero en cada hito (carpeta `docs/capturas/`).
