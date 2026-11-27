# Experimento Lean Startup (construir–medir–aprender)

El ensayo completo es el documento *Lean Startup · ReCircula Campus* (enlace en el texto en línea de Moodle). Aquí quedan los artefactos reproducibles.

## Hipótesis de mayor riesgo (H1)

*Cuando el recurso que necesita ya está comprometido, un estudiante entiende sin ayuda que su solicitud
quedó en lista de espera, por qué y qué pasará después, y elige esperar en lugar de comprarlo.*

| Métrica | Umbral (fijado el 27-nov-2026, antes de la prueba) | Regla de decisión |
|---|---|---|
| M1 comprensión: menciona estado, motivo y siguiente paso sin ayuda (T2) | ≥ 2 de 3 cumplen M1 y M2 | Se cumple → perseverar · M1 falla → modificar · M1 ok y M2 falla → descartar y pivotar |
| M2 intención: ante "¿qué harías?", espera o pide otro recurso (no compra) | | |

## Versiones del prototipo

```bash
RECIRCULA_PROTOTIPO=antes python -m app     # versión sin la mejora (nota fija en la espera)
python -m app                               # versión "después": puesto, motivo actual y siguiente paso
```
En Windows: `set RECIRCULA_PROTOTIPO=antes` y luego `python -m app`. Borre `recircula.db` antes de cada participante.

## Evidencias

- `capturas/antes-*.png` y `capturas/despues-*.png`: prueba piloto **simulada** (no son participantes).
- `capturas/comparacion-*.png`: antes/después lado a lado.
- Defecto hallado en el piloto (la lista de espera se atascaba al rechazar o cancelar una pendiente):
  commits `895c4df` (rojo) y `7a1c57c` (verde); salida en `docs/evidencias/tdd/ciclo4-*.txt`.
- Mejora: commit `fd5363a` (`ServicioReCircula.info_espera`, interfaz y prueba antes/después).

Los resultados con participantes reales **no** están aquí: se registran en la planilla del Anexo B del ensayo (guion en el Anexo A).

## Tareas de la prueba con participantes (resumen del guion)

1. **T1 · Carla:** pedir la Casio para dentro de 2 a 3 días (queda pendiente).
2. **Moderador · Ana:** aprobar la solicitud de Diego (la de Carla pasa a espera).
3. **T2 · Carla:** explicar qué pasó, por qué y qué sigue (**M1**); decir qué haría si el examen fuera en 3 días (**M2**).
4. **T3 · Ana:** entregar y registrar la devolución de Diego; explicar qué pasó con la lista de espera.

Umbral: al menos 2 de 3 participantes cumplen M1 y M2.
