# Bitácora de uso de IA

**Herramienta:** Claude (Anthropic), asistente conversacional con ejecución de código en un entorno aislado.
**Política del equipo:** toda sugerencia de la IA se contrasta con los criterios de aceptación y la revisa al menos una persona del equipo antes de darla por buena.

> Las columnas **Comprobación del equipo** y **Decisión final** debe completarlas el equipo **después de revisar** cada punto. No se dan por válidas hasta entonces.

| # | Fecha | Objetivo | Fragmento relevante generado | Comprobación realizada por la IA | Errores detectados | Comprobación del equipo | Decisión final |
|---|---|---|---|---|---|---|---|
| 1 | 25/11/2026 | Proponer backlog, criterios y RNF | `docs/backlog.md` (12 historias, RNF-01..05) | Se contrastó con las reglas del enunciado del Proyecto 2 | — | | |
| 2 | 25/11/2026 | Implementar RN-01..03 con TDD | `app/dominio.py`; commits `9fc3792`…`a988e5b` | Rojo y verde ejecutados y guardados en `docs/evidencias/tdd/` | — | | |
| 3 | 25/11/2026 | Servicio, persistencia y API | `app/servicios.py`, `app/repositorio.py`, `app/api.py` | 98 pruebas, cobertura ≈ 98 %, ruff | La prueba `test_al_aprobar_una_las_pendientes_que_chocan_pasan_a_espera` **falló**: aprobar una solicitud en espera devolvía “conflicto de fechas” en lugar de “transición inválida”. Se corrigió el orden de validación (`exigir_transicion`) | | |
| 4 | 25/11/2026 | Interfaz web accesible | `app/static/*` | Captura con navegador automatizado; pruebas de accesibilidad estáticas | Faltaba un favicon (error 404 en la consola); se corrigió | | |
| 5 | 25/11/2026 | Pipeline de CI | `.github/workflows/ci.yml` | Se ejecutaron localmente los mismos pasos | No se pudo correr en GitHub desde el entorno de la IA: **verificar la primera ejecución real en Actions** | | |
| 10 | 27/11/2026 | Portafolio U4 (modelado y validación) | BPMN 2.0 editable, C4 en 4 niveles, ADR-0001, matriz de trazabilidad, estados del prototipo, prueba de contraste | BPMN abierto con bpmn-js sin advertencias; 21 pruebas de la matriz pasan; contraste mínimo 6,44:1; capturas reales de estados y recorrido con teclado | C4 nativo de Mermaid encimaba etiquetas → se rehízo con diagramas de flujo; etiquetas BPMN cruzadas → reubicadas; el campo de fecha de Chrome muestra un foco sin contorno (pendiente) | | |
| 11 | 27/11/2026 | Interfaz más clara (pedido del equipo: «muy simple y ambigua») | `app/static/` v2: pestañas, Inicio con pendientes por rol y guía de 4 pasos, estados en lenguaje común con leyenda, tarjetas con barra de progreso y «Qué sigue», aviso de solicitudes que se cruzan, diálogos con etiqueta en lugar de `prompt()`, fechas dd/mm/aaaa | 109 pruebas en verde (3 nuevas de accesibilidad y contraste de 6 pares más); recorrido automatizado por rol sin errores de consola; capturas en `docs/prototipo/capturas/` revisadas a ojo, también a 390 px de ancho | El filtro de solicitudes conservaba la opción del usuario anterior; el paso actual se leía como ya cumplido («Aprobada») → ahora dice «Por aprobar»; el diálogo mostraba el error dos veces → se valida una sola vez | | |
| 9 | 27/11/2026 | Ensayo Lean Startup (documento) | Redacción de introducción, marco conceptual, diseño del experimento, guion y planillas; unificación con la H1 de la lista de espera | Fuentes abiertas antes de citarlas; flujo del guion verificado por API con la versión "antes" | Se corrigió la edición de Sommerville (9.ª en español, no 10.ª). Resultados, discusión y conclusión quedan para los datos reales de los participantes | | |
| 8 | 27/11/2026 | Ensayo Lean Startup y experimento | Hipótesis H1, métricas y regla de decisión; prueba piloto **simulada** con navegador automatizado; corrección del defecto de la lista de espera (TDD) y mejora `info_espera` | Pruebas rojo/verde, 104 pruebas en verde, capturas antes/después revisadas visualmente | El piloto halló una nota desactualizada y la lista atascada; el texto de la mejora se dirigía mal a la propietaria y se corrigió. Los resultados con participantes **no** los generó la IA | | |
| 7 | 27/11/2026 | Informe de la tarea *Tablero Kanban* | Políticas de 6 columnas, simulación identificada de fechas y métricas, análisis del cuello de botella | Se verificaron por script los límites WIP y se recalcularon las métricas | Se corrigió la columna de WIP semanal (se había tomado mal el día de corte) | | |
| 6 | 25/11/2026 | Modelos, trazabilidad e informe | `docs/modelos.md`, `docs/trazabilidad.md` | Los nombres de clases y pruebas se comprobaron contra el código | — | | |

## Riesgos identificados al usar IA y cómo se mitigan

| Riesgo | Mitigación |
|---|---|
| **Comprensión superficial:** el equipo entrega código que no sabe explicar en la exposición | Cada integrante explica en voz alta una regla (RN-01..03) y su prueba antes de la exposición; rotar quién presenta cada parte |
| **Pruebas que confirman el código en vez de los criterios** | Las pruebas se escribieron desde los criterios del enunciado y la revisión humana las compara con `docs/backlog.md` |
| **Evidencias de proceso fabricadas** (parejas, métricas, retrospectiva) | La IA **no** las generó: se dejaron plantillas vacías para llenar con datos reales |
| **Errores sutiles en concurrencia y fechas** | Prueba específica con dos hilos simultáneos y casos límite de fechas inclusivas |
| **Dependencia de un servicio externo o pago** | La aplicación no usa IA ni servicios pagos en tiempo de ejecución |
