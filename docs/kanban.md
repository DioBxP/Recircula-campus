# Tablero Kanban de ReCircula Campus

El tablero reconstruye un escenario académico con **fechas y métricas simuladas**. Los responsables corresponden al reparto consignado por el equipo; las pruebas enlazadas son evidencia técnica. Las tres vistas completas están incluidas en los PDF de Kanban e integradora. No se identifica esta documentación como un proyecto de GitHub Projects.

## Políticas y definición de terminado

Columnas: Backlog, Por hacer, En desarrollo, En revisión, Pruebas y Hecho. Entra a Por hacer una historia priorizada y sin dependencias abiertas; solo se toma desde desarrollo cuando hay capacidad. Se solicita revisión después de superar pruebas locales, y se comprueban los criterios antes de Hecho. WIP máximo 2 en desarrollo y 2 en pruebas; revisión tiene límite 2 desde el 15 de noviembre en la simulación. No se inicia trabajo adicional si la etapa está al límite.

Hecho requiere criterios comprobados, pruebas aprobadas, revisión y documentación actualizada. El estado simulado no acredita retrospectivamente aprobaciones humanas de PR.

## Tarjetas del escenario

| ID | Historia | Responsable | Criterio | Evidencia | Compromiso | Inicio | Revisión | Pruebas | Fin |
|---|---|---|---|---|---|---|---|---|---|
| HU-01 | Publicar recurso | Jesús Palma | Propietario publica; solicitante recibe 403. | https://github.com/DioBxP/Recircula-campus/blob/main/tests/unit/test_servicio_prestamos.py | 2026-10-31 | 2026-11-03 | 2026-11-05 | 2026-11-08 | 2026-11-09 |
| HU-02 | Solicitar por fechas | Adonis Mero | Rechaza fechas inválidas y más de 30 días. | https://github.com/DioBxP/Recircula-campus/blob/main/tests/unit/test_reglas_dominio.py | 2026-10-31 | 2026-11-04 | 2026-11-07 | 2026-11-11 | 2026-11-12 |
| HU-03 | Aprobar sin conflicto | Jesús Palma | Dos aprobaciones concurrentes confirman solo una. | https://github.com/DioBxP/Recircula-campus/blob/main/tests/unit/test_servicio_prestamos.py | 2026-10-31 | 2026-11-06 | 2026-11-10 | 2026-11-13 | 2026-11-14 |
| HU-04 | Lista de espera | Eddy Vera | Respeta llegada y no aprueba automáticamente. | https://github.com/DioBxP/Recircula-campus/blob/main/tests/unit/test_servicio_prestamos.py | 2026-11-07 | 2026-11-12 | 2026-11-15 | 2026-11-16 | 2026-11-17 |
| HU-05 | Entregar y devolver | Diocles Bacusoy | La devolución libera fechas. | https://github.com/DioBxP/Recircula-campus/blob/main/tests/unit/test_estados_solicitud.py | 2026-11-07 | 2026-11-08 | 2026-11-11 | 2026-11-15 | 2026-11-16 |
| HU-06 | Avería y reparación | Adonis Mero | Bloquea préstamo y conserva historial. | https://github.com/DioBxP/Recircula-campus/blob/main/tests/unit/test_servicio_reparacion_mantenimiento.py | 2026-11-14 | 2026-11-16 | 2026-11-18 | 2026-11-19 | 2026-11-20 |
| HU-07 | Panel | Eddy Vera | Cuenta préstamos y reparaciones. | https://github.com/DioBxP/Recircula-campus/blob/main/tests/unit/test_servicio_reparacion_mantenimiento.py | 2026-11-14 | 2026-11-19 | 2026-11-21 | 2026-11-22 | 2026-11-23 |
| HU-08 | Filtrar catálogo | Diocles Bacusoy | Indica disponibilidad por período. | https://github.com/DioBxP/Recircula-campus/blob/main/tests/integracion/test_flujo_principal.py | 2026-11-20 | 2026-11-24 | 2026-11-26 | Sin transición al corte | Sin transición al corte |
| HU-09 | Mantenimiento | Jesús Palma | Conserva solicitudes y bloquea entrega. | https://github.com/DioBxP/Recircula-campus/blob/main/tests/unit/test_servicio_reparacion_mantenimiento.py | 2026-11-17 | 2026-11-18 | 2026-11-19 | 2026-11-20 | 2026-11-20 |
| HU-10 | Cancelar solicitud | Eddy Vera | Solo quien solicita cancela su solicitud. | https://github.com/DioBxP/Recircula-campus/blob/main/tests/unit/test_servicio_prestamos.py | 2026-11-20 | 2026-11-21 | 2026-11-22 | 2026-11-23 | 2026-11-24 |
| HU-11 | Avisos por correo | Sin asignar fuera del MVP | Fuera del MVP. | Fuera del MVP | Sin transición al corte | Sin transición al corte | Sin transición al corte | Sin transición al corte | Sin transición al corte |
| HU-12 | Calificación al devolver | Sin asignar fuera del MVP | Fuera del MVP. | Fuera del MVP | Sin transición al corte | Sin transición al corte | Sin transición al corte | Sin transición al corte | Sin transición al corte |

## Métricas de la simulación

Todos los intervalos son días calendario. Entrega = fin − compromiso; ciclo = fin − inicio. WIP total = desarrollo + revisión + pruebas. Se toma el corte del viernes al cierre de cada período; no se etiqueta ese valor como promedio semanal.

| Período | WIP al corte | Terminadas | Ciclo medio | Entrega media | Días de bloqueo del escenario |
|---|---|---|---|---|---|
| 1–7 noviembre | 3 (6 nov) | 0 | Sin terminadas | Sin terminadas | 1 |
| 8–14 noviembre | 3 (13 nov) | 3 | 7,33 | 11,67 | 1 |
| 15–21 noviembre | 1 (20 nov) | 4 | 4,75 | 7,00 | 1 |
| 22–27 noviembre | 1 (27 nov) | 2 | 3,50 | 6,50 | 0 |

Nueve tarjetas terminadas: entrega media 76/9 = 8,44 días y ciclo medio 48/9 = 5,33 días. La primera semana también contiene el bloqueo simulado de HU-02 del 5 al 6 de noviembre; los días de bloqueo se distribuyen por la fecha en que ocurren, por lo que esa semana suma 1 y la semana 8–14 suma 1. El total es 3.

## Cuello de botella y mejora

Las primeras cuatro tarjetas acumulan 3,5 días medios en revisión. Tras limitar revisión, atenderla al inicio de cada sesión y terminar antes de iniciar otro frente, las cinco siguientes acumulan 1 día. En el escenario, el ciclo baja de 7,5 a 3,6 días y la entrega de 11 a 6,4 días. Es una comparación simulada; no se atribuye causalidad a la productividad real del equipo.

## Acceso al tablero

Las capturas completas permiten revisar el tablero sin una herramienta externa. El paquete de entrega incluye `Tablero_Kanban_ReCircula.html`, `tarjetas_kanban.csv` y `tarjetas_kanban.json` para consulta y edición local. El HTML contiene los cortes 10, 18 y 27 de noviembre y sus seis columnas.
