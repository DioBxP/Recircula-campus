# Prácticas XP y evidencia técnica

## TDD conservado

| Ciclo | Regla | Rojo | Verde | Refactorización |
|---|---|---|---|---|
| 1 | RN-01 Fechas superpuestas | ModuleNotFoundError en el registro inicial | 7 aprobadas | Jerarquía ErrorDominio y códigos estables; 7 aprobadas |
| 2 | RN-02 Recurso averiado | Falta EstadoRecurso | 12 aprobadas | Mensajes por estado e imports; 12 aprobadas |
| 3 | RN-03 Devolución | Falta Solicitud | 17 aprobadas en el archivo de estados | Tabla de transiciones; 29 aprobadas en toda la suite unitaria de ese momento |
| 4 | Regresión de lista de espera | 2 fallidas y 1 aprobada | 100 aprobadas en ese momento | Reconsideración de promoción después de rechazo o cancelación |

Evidencia: `docs/evidencias/tdd/`. Los conteos corresponden a momentos y alcances distintos; la suite base actual tiene 109 pruebas. Los registros iniciales fueron preparados con asistencia de IA y no se atribuyen a sesiones humanas del equipo.

## Parejas y propiedad colectiva

La política contempla conductor y observador, alternancia cada 25 minutos y cambio de compañero entre sesiones. No se aportó un registro con fechas, duración y cambios de rol que acredite su aplicación. La coautoría de commits y la contribución por módulo no prueban por sí solas una sesión de parejas.

Los integrantes pueden revisar cualquier módulo. La separación de dominio, servicio, persistencia y API favorece explicación compartida; ruff y las pruebas sostienen el estilo y las regresiones.

## Refactorización y diseño simple

- ErrorDominio: traduce errores del dominio a respuestas HTTP con códigos estables.
- TRANSICIONES y TRANSICIONES_RECURSO: centralizan estados y evitan condicionales duplicados.
- exigir_transicion: valida el estado antes del conflicto para responder con el error correcto.
- Consultas auxiliares: reducen SQL repetido en el panel.

El MVP usa FastAPI, SQLite y una interfaz sin framework adicional. Las reglas críticas tienen casos positivos, negativos y de concurrencia.

## Integración continua comprobada

Main: https://github.com/DioBxP/Recircula-campus/actions/runs/46175543282.

HU-13: https://github.com/DioBxP/Recircula-campus/actions/runs/46175543288. La matriz Python 3.11/3.12 y el job de construir y verificar contenedor concluyeron correctamente. La reproducción local de HU-13 obtuvo 116 pruebas aprobadas, 98 % de cobertura y ruff sin errores.

La cobertura combina líneas y ramas de Python; no incluye el JavaScript ni demuestra aceptación humana o certificación completa de accesibilidad. La protección de ramas y la revisión por PR son políticas que deben acreditarse con su configuración y registros reales.

## Cierre público posterior

Los PR 1 y 2 fueron propuestos por JesusLPE, aprobados por DioBxP e integrados en main. El commit 288006e de la rama prueba/ci-fallo-controlado produjo una CI fallida en unitarias de Python 3.12; f21c33a restauró la comparación inclusiva y su CI aprobó matriz y contenedor.

Fallo: https://github.com/DioBxP/Recircula-campus/actions/runs/46209014559

Corrección: https://github.com/DioBxP/Recircula-campus/actions/runs/46210105554

Despliegues: https://github.com/DioBxP/Recircula-campus/actions/runs/46204758950 y https://github.com/DioBxP/Recircula-campus/actions/runs/46207448317. Recuperación: https://github.com/DioBxP/Recircula-campus/actions/runs/46208208910.
