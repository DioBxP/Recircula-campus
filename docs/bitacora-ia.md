# Bitácora crítica de uso de IA

Claude apoyó código, pruebas, modelos y borradores. ChatGPT apoyó revisión documental, comprobaciones técnicas y contraste con datos públicos de GitHub. La ejecución de una comprobación por una herramienta no se atribuye a una persona del equipo.

| Área | Propuesta o artefacto | Comprobación y decisión de la revisión |
|---|---|---|
| Backlog | Doce historias y requisitos no funcionales | Se conserva un MVP de diez historias y 23 puntos; no se inventan votos de estimación |
| TDD | Registros rojo, verde y refactor | Se conservan archivos y se distingue su preparación asistida de sesiones humanas |
| Servicio y API | Reglas de préstamo, espera y mantenimiento | Main: 109 pruebas aprobadas; se mantienen casos negativos y concurrencia |
| Interfaz | Estados y mensajes de espera | Se conservan capturas y comparación antes/después; no se infiere comprensión humana |
| Kanban | Fechas, cortes y métricas | Simulación identificada; WIP total incluye revisión; medias recalculadas |
| Modelos | UML, BPMN y C4 | Se relacionan entidades y operaciones con implementación y pruebas |
| Lean Startup | Hipótesis, métricas y guion | H1 se mantiene sin aceptación humana acreditada; no se fabrican tiempos o preferencias |
| DevOps | Contenedor, operación y workflows | HU-13: 116 pruebas y 98 % de cobertura; CI pública de contenedor aprobada |
| Publicación y recuperación | Workflows por etiquetas | Publicaciones 1.1.0 y 1.1.1 y recuperación a 1.1.0 verificadas públicamente |

CI base: https://github.com/DioBxP/Recircula-campus/actions/runs/46175543282.
CI HU-13: https://github.com/DioBxP/Recircula-campus/actions/runs/46175543288.

Riesgos: comprensión superficial del código, pruebas que reproducen la implementación, métricas mal interpretadas, exposición de datos y evidencia de proceso no auténtica. Se mitigan explicando reglas, manteniendo casos negativos y datos ficticios, y separando las comprobaciones ejecutadas de los registros humanos no disponibles.

El cierre posterior acreditó revisión humana de los PR 1 y 2 por DioBxP, CI roja y verde en la rama de prueba, dos publicaciones y recuperación. Las comprobaciones automáticas no se presentan como sesiones de programación en parejas ni como aceptación de usuarios.
