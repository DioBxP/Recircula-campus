# Kanban · políticas, WIP y métricas

## Tablero (GitHub Projects)

Columnas (campo **Status** del proyecto):

| Columna | Política de **entrada** | Política de **salida** | Límite WIP |
|---|---|---|---|
| **Backlog** | Historia escrita como *Como… quiero… para…*, con ID | Tiene prioridad (MoSCoW) y criterio de aceptación verificable | — |
| **Por hacer** | El equipo se compromete con ella (fecha de **solicitud**); no tiene dependencias abiertas | Una pareja la toma porque *En desarrollo* tiene espacio | — |
| **En desarrollo** | Hay una pareja asignada (conductor y observador) y una rama creada (fecha de **inicio**) | Las pruebas de los criterios pasan en local y se abrió el PR | **2** |
| **En revisión** | PR abierto y CI en ejecución | Lo aprobó alguien que no programó la tarjeta | **2** (desde el 15-nov) |
| **Pruebas** | PR aprobado | CI en verde y criterio comprobado en la aplicación | **2** |
| **Hecho** | Cumple la definición de terminado (fecha de **fin**) | — | — |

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

Fechas que registra cada tarjeta: **creación** (entra a Backlog), **solicitud** (entra a Por hacer: compromiso del equipo), **inicio** (entra a En desarrollo) y **fin** (entra a Hecho).

| Métrica | Desde | Hasta | Cómo se calcula |
|---|---|---|---|
| **WIP** | — | — | Tarjetas en *En desarrollo* + *Pruebas* (las columnas con límite) cada viernes |
| **Throughput** | — | — | Tarjetas que llegaron a *Hecho* durante la semana |
| **Tiempo de ciclo** | Entra a *En desarrollo* | Entra a *Hecho* | Días calendario; promedio y máximo |
| **Tiempo de entrega (lead time)** | Entra a *Por hacer* (solicitud) | Entra a *Hecho* | Días calendario; promedio |

> Se eligió *Por hacer* como inicio del tiempo de entrega porque es el momento en que el equipo se compromete. El tiempo que pasa en *Backlog* es inventario, no espera del cliente.

### Registro semanal (completar con datos REALES del tablero)

| Semana | WIP promedio | Throughput | Ciclo prom. (días) | Ciclo máx. | Entrega prom. (días) | Bloqueos (días) | Observación / mejora decidida |
|---|---|---|---|---|---|---|---|
| 1–7 nov | | | | | | | |
| 8–14 nov | | | | | | | |
| 15–21 nov | | | | | | | |
| 22–27 nov | | | | | | | |

Ejemplos de mejoras de flujo que se pueden justificar con los datos: bajar el WIP de revisión a 1 si los PR se acumulan; acordar revisar los PR en menos de 24 h; dividir historias con ciclo mayor a 4 días.

### Registro de fechas por tarjeta (simulación identificada)

| Tarjeta | Creación | Por hacer | En desarrollo | En revisión | Pruebas | Hecho | Días bloqueada | Pareja |
|---|---|---|---|---|---|---|---|---|
| HU-01 | 30-oct | 31-oct | 03-nov | 05-nov | 08-nov | 09-nov | 0 | Int. 1 / Int. 2 |
| HU-02 | 30-oct | 31-oct | 04-nov | 07-nov | 11-nov | 12-nov | 1 (05→06-nov) | Int. 2 / Int. 3 |
| HU-03 | 30-oct | 31-oct | 06-nov | 10-nov | 13-nov | 14-nov | 1 (12→13-nov) | Int. 3 / Int. 4 |
| HU-04 | 30-oct | 07-nov | 12-nov | 15-nov | 16-nov | 17-nov | 0 | Int. 4 / Int. 5 |
| HU-05 | 30-oct | 07-nov | 08-nov | 11-nov | 15-nov | 16-nov | 0 | Int. 5 / Int. 1 |
| HU-06 | 30-oct | 14-nov | 16-nov | 18-nov | 19-nov | 20-nov | 1 (17→18-nov) | Int. 1 / Int. 3 |
| HU-07 | 30-oct | 14-nov | 19-nov | 21-nov | 22-nov | 23-nov | 0 | Int. 2 / Int. 4 |
| HU-08 | 30-oct | 20-nov | 24-nov | 26-nov |  |  | 0 | Int. 3 / Int. 5 |
| HU-09 (CR-01) | 17-nov | 17-nov | 18-nov | 19-nov | 20-nov | 20-nov | 0 | Int. 4 / Int. 1 |
| HU-10 | 30-oct | 20-nov | 21-nov | 22-nov | 23-nov | 24-nov | 0 | Int. 5 / Int. 2 |

## Configurar el tablero en GitHub Projects

1. En GitHub: **Projects → New project → Board**. Nómbrelo *ReCircula Campus*.
2. Edite el campo **Status** para que tenga exactamente: Backlog, Por hacer, En desarrollo, En revisión, Pruebas, Hecho.
3. En cada columna, use **⋯ → Set limit** para fijar el límite WIP (2 en *En desarrollo*, *En revisión* y *Pruebas*).
4. Cree las historias como *issues*: `bash scripts/crear_issues_github.sh <usuario>/<repo>` (requiere `gh auth login`).
5. Agregue al proyecto los campos **Fecha inicio** y **Fecha fin** (tipo *Date*) y **Pareja** (texto).
6. En **Workflows** del proyecto, active *Item added → Backlog* y *Pull request merged → Hecho*.
7. Tome una captura del tablero en cada hito (carpeta `docs/capturas/`).

> El informe de la tarea *Tablero Kanban* (Unidad 3) usa este mismo tablero. Sus fechas y métricas son una **simulación identificada** basada en el cronograma; si el equipo registra fechas reales, se reemplazan aquí y en ese informe.
