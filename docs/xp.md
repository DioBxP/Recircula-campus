# Prácticas XP · evidencias

## 1. TDD: ciclos rojo → verde → refactorización

Cada ciclo quedó en commits separados. En `docs/evidencias/tdd/` se guardó la salida real de pytest de cada paso. Para verlo en el historial: `git log --oneline --reverse`.

| Ciclo | Regla | 🔴 Rojo (prueba primero) | 🟢 Verde (mínimo código) | 🔵 Refactorización (pruebas en verde) |
|---|---|---|---|---|
| 1 | RN-01 Fechas superpuestas no se confirman | `52f5213` · `ciclo1-rojo.txt`: `ModuleNotFoundError` | `97c9650` · `ciclo1-verde.txt`: 7 passed | `02487a6` · jerarquía `ErrorDominio` con códigos estables |
| 2 | RN-02 Recurso averiado no se presta | `81c30c0` · `ciclo2-rojo.txt`: `ImportError EstadoRecurso` | `11cd47b` · 12 passed | `589851d` · mensajes de motivo por estado, imports ordenados |
| 3 | RN-03 La devolución libera disponibilidad | `003e4a5` · `ciclo3-rojo.txt`: `ImportError Solicitud` | `6c168e5` · 17 passed (condicionales `if`) | `fba4e1c` · **tabla de transiciones** que reemplaza los `if` repetidos; `ESTADOS_QUE_OCUPAN` |

> ⚠️ **Transparencia:** estos tres ciclos los generó un asistente de IA (ver `docs/bitacora-ia.md`). El equipo debe **reproducir al menos un ciclo en pareja**, por ejemplo con HU-12 o una regla nueva, y registrarlo en la tabla siguiente con sus propios commits.

| Ciclo del equipo | Regla | Pareja (conductor / observador) | Commit rojo | Commit verde | Commit refactor |
|---|---|---|---|---|---|
| 4 | | | | | |

## 2. Programación en parejas y rotación (completar con datos REALES)

Se trabaja en parejas en las historias críticas: HU-02, HU-03, HU-04, HU-05, HU-06 y CR-01. Se alterna conductor y observador cada 25 minutos y se rotan las parejas cada semana. En los commits hechos en pareja se agrega la línea `Co-authored-by:` con la segunda persona, así GitHub muestra a ambas.

| Fecha | Historia / tarea | Conductor | Observador | Duración | Cambios de rol | Commit(s) |
|---|---|---|---|---|---|---|
| | | | | | | |

**Rotación de responsabilidades del ejercicio:**

| Semana | Facilitación del flujo | Enlace usuario/cliente | Desarrollo en pareja | Calidad/integración |
|---|---|---|---|---|
| 1–7 nov | | | | |
| 8–14 nov | | | | |
| 15–21 nov | | | | |
| 22–27 nov | | | | |

## 3. Refactorizaciones respaldadas por pruebas

| Refactorización | Motivo | Respaldo |
|---|---|---|
| Errores de dominio con `codigo` estable (`02487a6`) | Traducir a HTTP sin `if` por tipo de error | 7 pruebas de RN-01 en verde |
| Tabla `TRANSICIONES` en `Solicitud` (`fba4e1c`) | Eliminar cuatro bloques `if` duplicados; agregar una transición pasa a ser una línea | 17 pruebas de estados en verde |
| Tabla `TRANSICIONES_RECURSO` (`aca6967`) | CR-01 agregó dos estados; la tabla evitó ramificar `Recurso` | Pruebas de recurso y RN-02 en verde |
| `exigir_transicion` separado de `_transicionar` (`98ca121`) | El servicio necesitaba validar el estado **antes** de chequear conflictos, para dar el error correcto | La prueba `test_al_aprobar_una_las_pendientes_que_chocan_pasan_a_espera` falló, lo que llevó al cambio |
| Panel con funciones auxiliares `solicitudes()` y `ordenes()` | Eliminar SQL repetido | `test_panel_cuenta_...` en verde |

## 4. Diseño simple y propiedad colectiva

- Sin ORM, sin framework de interfaz, sin microservicios. Solo existe lo que piden las historias.
- El dominio no depende de la base de datos ni de HTTP.
- Cualquier integrante puede modificar cualquier archivo. Las pruebas y la CI protegen los cambios, y no hay “dueños” de módulos.
- El estilo es uniforme gracias a `ruff`, que corre en la CI.

## 5. Integración continua

`.github/workflows/ci.yml` corre en **cada push y cada pull request**, con Python 3.11 y 3.12:

1. `ruff check .` (análisis estático)
2. `pytest tests/unit` (reglas de negocio)
3. `pytest tests/integracion` (flujo principal por HTTP, errores, permisos y accesibilidad)
4. Cobertura con umbral mínimo de 85 %; el reporte `coverage.xml` se publica como artefacto
5. Prueba de humo: la aplicación arranca y `/api/salud` responde

**Protección de `main`** (Settings → Branches → Add rule): exigir PR, exigir que el check **CI** pase y exigir una aprobación. Así ningún cambio se integra sin pasar la CI.

## 6. Cobertura: qué se mide y qué no

- Se mide la **cobertura de líneas y ramas** del paquete `app/` (`pytest --cov`), que hoy es aproximadamente 98 %.
- Indica qué código se ejecutó durante las pruebas, **no** si las pruebas comprueban lo correcto. Por eso la calidad se apoya en las pruebas de reglas críticas con casos negativos, la prueba de concurrencia y la prueba de integración del flujo principal.
- **No cubre:** el JavaScript de la interfaz, que se verifica manualmente y con las comprobaciones estáticas de accesibilidad, ni el arranque con `uvicorn`, que lo verifica la prueba de humo.

## 7. Revisión manual de accesibilidad (complementa RNF-01)

- [ ] Recorrer toda la página solo con el teclado (Tab, Shift+Tab, Enter); el foco siempre es visible.
- [ ] El enlace “Saltar al contenido” aparece con el primer Tab.
- [ ] Un lector de pantalla (NVDA u Orca) anuncia los mensajes de éxito y error.
- [ ] Con zoom al 200 % no se pierde contenido.
- [ ] Revisar el contraste con la extensión WAVE o con Lighthouse → Accesibilidad (anotar el puntaje).
