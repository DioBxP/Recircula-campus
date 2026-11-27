# ADR-0001 · Evitar dobles reservas con transacciones serializadas en SQLite

- **Estado:** aceptada
- **Fecha:** 25-nov-2026
- **Historias relacionadas:** HU-03 (RN-01), HU-04
- **Prueba que la respalda:** `tests/unit/test_servicio_prestamos.py::test_aprobaciones_concurrentes_solo_confirman_una`

## Problema

Para aprobar una solicitud, el servicio primero consulta si hay préstamos confirmados que se superpongan y después guarda la aprobación. Si dos gestores (la propietaria y el coordinador) aprueban al mismo tiempo dos solicitudes que se cruzan, ambas consultas pueden ver el calendario libre antes de que la otra guarde. Resultado: dos préstamos confirmados para las mismas fechas, que es exactamente lo que RN-01 prohíbe.

## Alternativas consideradas

| Alternativa | Ventajas | Desventajas |
|---|---|---|
| A. Consultar y guardar sin transacción | Lo más simple | No evita la carrera; RN-01 puede fallar en producción |
| **B. SQLite con `BEGIN IMMEDIATE` + candado de proceso** | Sin servicios externos; serializa las escrituras; fácil de probar con dos hilos | Todas las escrituras pasan por una sola cola; solo sirve con una instancia del servidor |
| C. PostgreSQL con restricción de exclusión sobre rangos de fechas | La base de datos garantiza RN-01 aunque haya varias instancias | Requiere un servidor de base de datos; más instalación para el equipo y para la CI |
| D. Bloqueo optimista (número de versión por recurso) | No bloquea lecturas; escala mejor | Más código y reintentos; el error de concurrencia llega al usuario |

## Decisión

Se elige **B**. El MVP corre como una sola instancia, con pocos usuarios y datos ficticios, y la guía exige que la funcionalidad principal no dependa de servicios externos. `Repositorio.transaccion()` abre `BEGIN IMMEDIATE` dentro de un candado de proceso, y `ServicioReCircula.aprobar` hace la consulta de conflictos y la escritura dentro de esa misma transacción.

## Consecuencias

- **Positivas:** RN-01 se cumple incluso con aprobaciones simultáneas, y la prueba de dos hilos lo demuestra. No se agregan dependencias, y la CI sigue siendo simple.
- **Negativas:** el rendimiento de escritura queda limitado a una cola. Si el sistema necesitara varias instancias del servidor, esta decisión debe revisarse a favor de C.
- **Seguimiento:** si se despliega con más de una instancia, abrir ADR-0002 para migrar a PostgreSQL con restricción de exclusión.
