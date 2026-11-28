# Backlog priorizado · ReCircula Campus

**Problema.** En el campus se compran calculadoras, periféricos y kits que se usan unas pocas semanas por semestre y luego quedan guardados o se desechan al primer desperfecto. No existe un mecanismo confiable para prestarlos entre estudiantes ni para canalizar su reparación.

**Interesados.** Solicitante (estudiante que necesita un recurso), propietario (estudiante, docente o laboratorio que presta un recurso), coordinador (responsable del programa de préstamo y del taller de reparación) y, de forma indirecta, la unidad de gestión ambiental del campus.

**Priorización.** MoSCoW combinado con valor/esfuerzo (1–5). Se seleccionaron para el MVP las historias que completan el flujo principal *publicar → solicitar → aprobar → entregar → devolver*, más las reglas críticas de competencia y avería.

| ID | Historia | Rol | MoSCoW | Valor | Esfuerzo | MVP |
|---|---|---|---|---|---|---|
| HU-01 | Publicar un recurso con categoría y estado | Propietario | Must | 5 | 2 | ✅ |
| HU-02 | Solicitar un préstamo indicando fechas | Solicitante | Must | 5 | 3 | ✅ |
| HU-03 | Aprobar o rechazar solicitudes sin dobles reservas | Propietario / Coordinador | Must | 5 | 3 | ✅ |
| HU-04 | Entrar en lista de espera si el recurso está ocupado | Solicitante | Must | 4 | 3 | ✅ |
| HU-05 | Registrar entrega y devolución, liberando disponibilidad | Propietario | Must | 5 | 2 | ✅ |
| HU-06 | Reportar una avería y seguir su orden de reparación | Solicitante / Coordinador | Must | 4 | 3 | ✅ |
| HU-07 | Ver panel de préstamos, reparaciones y reutilización | Coordinador | Should | 3 | 2 | ✅ |
| HU-08 | Filtrar el catálogo por categoría y disponibilidad en fechas | Solicitante | Should | 3 | 2 | ✅ |
| HU-09 | Retirar temporalmente un recurso por mantenimiento sin perder solicitudes (**CR-01**) | Propietario / Coordinador | Must (cambio) | 4 | 2 | ✅ (incremento 2) |
| HU-10 | Cancelar una solicitud propia | Solicitante | Should | 3 | 1 | ✅ |
| HU-11 | Recibir notificaciones por correo de cambios de estado | Solicitante | Could | 2 | 3 | ❌ |
| HU-12 | Calificar el estado del recurso al devolverlo | Propietario | Could | 2 | 2 | ❌ |
| HU-13 | Desplegar una versión verificada y poder volver a la anterior (práctica DevOps) | Coordinador | Should | 4 | 3 | ✅ (incremento 3) |

## Criterios de aceptación (verificables)

Cada criterio indica la prueba automatizada que lo verifica (ver `docs/trazabilidad.md`).

**HU-01 Publicar recurso**
- Dado un propietario o coordinador, cuando publica nombre y categoría, entonces el recurso queda `DISPONIBLE` en el catálogo.
- Dado un solicitante, cuando intenta publicar, entonces recibe *permiso denegado* (403).
- El nombre es obligatorio y tiene como máximo 80 caracteres.

**HU-02 Solicitar préstamo**
- Dado un recurso libre en esas fechas, la solicitud queda `PENDIENTE`.
- No se aceptan fechas de inicio en el pasado, fechas invertidas ni préstamos de más de 30 días.
- Nadie puede solicitar un recurso propio. Un recurso `RETIRADO` no admite solicitudes.

**HU-03 Aprobar / rechazar** (regla crítica RN-01)
- Dos solicitudes **no pueden confirmar** el mismo recurso en fechas superpuestas (fechas inclusivas), ni siquiera si se aprueban al mismo tiempo.
- Al aprobar una solicitud, las demás `PENDIENTE` que se cruzan pasan a `EN_ESPERA` (no se pierden).
- Solo el propietario del recurso o un coordinador aprueban o rechazan. El rechazo guarda el motivo.
- Un recurso averiado, en mantenimiento o retirado **no se aprueba ni se entrega** (RN-02).

**HU-04 Lista de espera**
- Si las fechas pedidas chocan con un préstamo confirmado, la solicitud queda `EN_ESPERA`.
- Cuando se liberan fechas (devolución o cancelación), la lista avanza **en orden de llegada** y la solicitud promovida vuelve a `PENDIENTE`: **nunca se aprueba sola**.

**HU-05 Entrega y devolución** (RN-03)
- Solo se entrega lo `APROBADA`; solo se devuelve lo `ENTREGADA`.
- La devolución registra la fecha, marca *con retraso* si supera la fecha de fin y **libera la disponibilidad**.

**HU-06 Avería y reparación**
- Reportar una avería pone el recurso en `AVERIADO` y abre una orden `ABIERTA`.
- La orden avanza `ABIERTA → EN_REPARACION → REPARADA` o `→ DESCARTADA`; cada paso queda en un historial con usuario, nota y fecha.
- `REPARADA` devuelve el recurso a `DISPONIBLE`; `DESCARTADA` lo retira. Solo un coordinador gestiona órdenes. No hay dos averías abiertas para el mismo recurso.

**HU-07 Panel**
- Muestra préstamos completados, en curso, pendientes, en espera, devoluciones con retraso, reparaciones completadas, órdenes abiertas y recursos reutilizados, aclarando que son datos sintéticos.

**HU-13 Versión verificada y recuperable (DevOps)**
- CA-13.1 `/api/salud` informa la versión y el commit desplegados.
- CA-13.2 `/api/operacion` exige un token que llega por variable de entorno o secreto del pipeline: sin token configurado responde 503; sin cabecera o con un valor incorrecto, 401.
- CA-13.3 Ni las respuestas ni los registros muestran el valor del token.
- CA-13.4 Cada petición deja una línea de registro con método, ruta, estado y duración.
- CA-13.5 Una versión solo se promueve a `estable` si su imagen pasa la verificación del recorrido principal y de los casos de error; `estable` puede volver a una versión anterior.

**HU-09 Mantenimiento temporal (CR-01)**
- Un recurso `DISPONIBLE` puede pasar a `EN_MANTENIMIENTO` indicando motivo; mientras tanto no se aprueba ni se entrega.
- **Ninguna solicitud se pierde ni cambia de estado**; se aceptan solicitudes nuevas con una advertencia.
- No se inicia mantenimiento si el recurso está prestado. Al finalizar, las solicitudes conservadas pueden aprobarse.

## Requisitos no funcionales verificables

| ID | Requisito | Cómo se verifica |
|---|---|---|
| RNF-01 Accesibilidad básica | Idioma declarado, todos los controles con etiqueta, ids únicos, mensajes anunciados con `aria-live`, enlace para saltar al contenido, foco visible, un solo `h1`, contraste ≥ 4.5:1 en texto | `tests/integracion/test_accesibilidad_ui.py` + revisión manual con teclado (lista en `docs/xp.md`) |
| RNF-02 Control de acceso | Toda operación de escritura exige un usuario identificado; aprobar/entregar/devolver solo propietario o coordinador; órdenes solo coordinador; cancelar solo quien solicitó | `test_api_errores_y_permisos.py`, `test_servicio_prestamos.py` |
| RNF-03 Manejo de errores | Toda respuesta de error es JSON `{error, detalle}` con código HTTP coherente (400/403/404/409); un error inesperado devuelve 500 **sin** detalles internos | `test_api_errores_y_permisos.py` |
| RNF-04 Integridad ante concurrencia | Dos aprobaciones simultáneas superpuestas confirman exactamente una | `test_aprobaciones_concurrentes_solo_confirman_una` |
| RNF-05 Privacidad y secretos | Solo datos sintéticos; sin claves ni servicios pagos; `.env` excluido del repositorio | Revisión de `.gitignore` y `app/semilla.py` |
