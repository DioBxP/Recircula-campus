# Guion de la demo grabada (5–7 minutos)

**Preparación:** borrar `recircula.db` y ejecutar `python -m app` para empezar con los datos de demostración. Abrir http://127.0.0.1:8000 y la pestaña de Actions del repositorio.

| Tiempo | Qué se muestra | Qué se dice |
|---|---|---|
| 0:00–0:40 | Portada del repositorio y el tablero Kanban | Problema, usuarios y por qué combinamos Kanban (flujo y WIP) con XP (calidad técnica) |
| 0:40–2:10 | **Competencia por un recurso.** En *Estás usando la app como*, elegir *Ana Torres*. En *Inicio* aparece lo que le toca; ir a *Solicitudes*: dos pendientes de la Casio fx-991 se cruzan y la tarjeta lo advierte. Aprobar la de Diego: la de Elena pasa sola a **En lista de espera**, con su puesto y el motivo. Cambiar a *Carla*, ir al *Catálogo* y pedir la Casio en fechas ya reservadas: el diálogo avisa que quedará en espera | RN-01: nunca hay dos préstamos confirmados con fechas superpuestas; también está probado con dos aprobaciones simultáneas |
| 2:10–3:20 | **Entrega y devolución.** Como Ana, *Marcar como entregado* la solicitud de Diego y luego *Registrar devolución*. La barra de progreso avanza y el aviso indica qué solicitudes de la lista de espera volvieron a **Pendiente** | RN-03: la devolución libera fechas; la lista avanza en orden de llegada, pero **nadie queda aprobado automáticamente** |
| 3:20–4:40 | **Reparación.** Como Carla, solicitar el *Mouse inalámbrico* y luego *Reportar avería* (se describe la falla en un diálogo). Como Ana, intentar aprobar esa solicitud: aparece un mensaje de error claro. Como *Coordinación*, en *Reparaciones*: *Iniciar reparación* y luego *Marcar como reparada*; abrir el historial. El mouse vuelve a estar disponible | RN-02: un recurso averiado no se presta; los estados de la orden quedan trazados |
| 4:40–5:30 | **Cambio de requisito CR-01.** Como Ana, en el *Catálogo*, *Poner en mantenimiento* la Casio (con motivo): las solicitudes siguen ahí. *Finalizar mantenimiento* y aprobar | Cómo el cambio impactó modelo, código y pruebas sin perder solicitudes |
| 5:30–6:20 | **Panel** y luego **GitHub Actions**: ejecución en verde, cobertura y commits rojo/verde/refactor | Métricas de circulación (datos sintéticos) y evidencia de TDD y CI |
| 6:20–7:00 | Cierre | Métricas de flujo, una mejora de proceso que hicimos y aprendizajes |
