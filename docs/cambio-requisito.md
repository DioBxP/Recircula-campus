# Cambio de requisito CR-01 · Mantenimiento temporal sin perder solicitudes

**Solicitud (enlace con el cliente, semana 15–21 nov):** *“Necesitamos retirar temporalmente un artículo por mantenimiento (limpieza, cambio de pilas, actualización) sin que se pierdan las solicitudes que ya tiene.”*

## Análisis de impacto

| Elemento | Antes | Después |
|---|---|---|
| Modelo de dominio | `EstadoRecurso` con `DISPONIBLE`, `AVERIADO` y `RETIRADO` | Nuevo estado `EN_MANTENIMIENTO` y campo `motivo_estado` |
| Diagrama de estados del recurso | Sin mantenimiento | Transiciones `DISPONIBLE ⇄ EN_MANTENIMIENTO` y `EN_MANTENIMIENTO → AVERIADO` (modelos §2.2) |
| Reglas | RN-02: averiado no se presta | RN-02 generalizada: **solo `DISPONIBLE`** se aprueba o entrega |
| Solicitudes | — | No se modifican: se conservan pendientes, aprobadas y en espera |
| API | — | `POST /api/recursos/{id}/mantenimiento` y `POST /api/recursos/{id}/reactivar` |
| Interfaz | — | Botones *Poner en mantenimiento* y *Finalizar mantenimiento*, visibles solo para el propietario o un coordinador |
| Backlog | — | Entra HU-09 como *Must* y desplaza a HU-11 (notificaciones) |

## Decisiones

1. **No se cancelan ni se reprograman solicitudes.** Quedan en su estado; solo se bloquea aprobar y entregar mientras dure el mantenimiento. Así se cumple “sin perder solicitudes” sin inventar reglas que el cliente no pidió.
2. Durante el mantenimiento **se aceptan solicitudes nuevas**, con una nota visible que lo advierte.
3. **No se inicia mantenimiento si el recurso está prestado** (`ENTREGADA`): primero se registra la devolución.
4. La tabla de transiciones del recurso (refactorización previa) hizo que el cambio fuera agregar dos filas, sin ramificar el código.

## Evidencias

- Pruebas: `test_servicio_reparacion_mantenimiento.py::test_mantenimiento_conserva_solicitudes_y_bloquea_prestamos`, `::test_no_se_inicia_mantenimiento_con_el_recurso_prestado`, `::test_solo_gestor_pone_en_mantenimiento`, `test_recurso_orden_usuario.py` (transiciones) y la prueba de integración `test_cambio_de_requisito_mantenimiento_por_http`, que comprueba que la lista de solicitudes es **idéntica** antes y después.
- Trazabilidad: fila T6 de `docs/trazabilidad.md`.
- Tablero: tarjeta HU-09 (registrar fechas en `docs/kanban.md`).
