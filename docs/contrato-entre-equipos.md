# Dependencia hipotética con otro equipo · Contrato sencillo

**Dependencia:** el equipo de **EventoVivo** (Proyecto 4) organiza talleres y hackatones que necesitan kits (Arduino, Raspberry Pi) y calculadoras para los participantes. En lugar de comprarlos, EventoVivo **reserva recursos de ReCircula** para la fecha de su sesión.

> Es un ejercicio de coordinación: **no se implementa** la integración ni se crean microservicios. Solo se acuerda el contrato y la forma de entregar en conjunto.

## Contrato (consumidor: EventoVivo · proveedor: ReCircula)

**1. Consultar disponibilidad.** Ya existe en el MVP.

```
GET /api/recursos?categoria=kit&desde=2026-12-03&hasta=2026-12-03
200 → [{ "id": 3, "nombre": "Kit Arduino Uno", "estado": "DISPONIBLE",
         "disponible_en_periodo": true, ... }]
```

**2. Solicitar una reserva para una sesión.** Usa el endpoint existente, con un usuario de EventoVivo registrado como solicitante.

```
POST /api/solicitudes
X-Usuario-Id: <usuario técnico de EventoVivo>
{ "recurso_id": 3, "fecha_inicio": "2026-12-03", "fecha_fin": "2026-12-03" }
201 → { "id": 42, "estado": "PENDIENTE" | "EN_ESPERA", "nota": "..." }
409/400/403 → { "error": "<codigo>", "detalle": "<mensaje>" }
```

**3. Cancelar la reserva** si la sesión se reprograma o reduce su aforo (cambio de requisito de EventoVivo).

```
POST /api/solicitudes/42/cancelar   → libera fechas y promueve la lista de espera
```

**Reglas del acuerdo**
- La reserva **no se confirma automáticamente**: la aprueba el propietario o el coordinador de ReCircula, como cualquier otra.
- Los códigos de error `validacion`, `permiso_denegado`, `no_encontrado`, `conflicto_fechas`, `transicion_invalida` y `recurso_no_prestable` son **estables**. Agregar un campo nuevo a una respuesta no rompe el contrato; quitar o renombrar uno sí, y se avisa con una semana de anticipación.
- Las fechas van en ISO 8601 (`AAAA-MM-DD`) y son inclusivas.

## Cómo se coordinaría una entrega conjunta

1. **Prueba de contrato compartida:** ReCircula agrega una prueba que fija la forma de las respuestas anteriores; EventoVivo la usa como *mock* en sus pruebas.
2. **Tarjeta espejo** en ambos tableros (etiqueta `dependencia-externa`), con un responsable de enlace por equipo.
3. **Sincronización breve semanal** (10 minutos) entre los responsables de enlace, para revisar cambios del contrato y bloqueos.
4. **Demo conjunta:** EventoVivo crea una sesión, consulta los kits disponibles, solicita la reserva y ReCircula la aprueba en vivo.
