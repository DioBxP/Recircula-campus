# ♻ ReCircula Campus

**Préstamo y reparación de tecnología estudiantil.** Es un MVP para reducir compras innecesarias y residuos mediante el préstamo de calculadoras, periféricos y kits entre la comunidad universitaria.

Actividad integradora *Kanban + Extreme Programming* · Modelado Ágil de Software IS-505 · 2026-2 · Proyecto 2.

[![CI](https://github.com/DioBxP/Recircula-campus/actions/workflows/ci.yml/badge.svg)](https://github.com/DioBxP/Recircula-campus/actions/workflows/ci.yml)

| | |
|---|---|
| **Equipo** | Bacusoy Piguave Diocles Miguel · Mero Barcia Adonis Joeth · Palma Pérez Jesús Leonel · Vera Bailón Eddy Alexander |
| **Tablero Kanban** | https://github.com/DioBxP/Recircula-campus/blob/main/docs/kanban.md |
| **Docente** | Ing. Israel Julio Gómez, Mg. |

## Actividades del curso

Todas las actividades del Proyecto 2 están en este repositorio. Cada documento entregado está en `entregas/`, y su evidencia de trabajo, en `docs/` o en el código.

| # | Actividad | Documento entregado | Evidencia en el repositorio |
|---|---|---|---|
| 1 | Planificación ágil (Unidad 2) | [`entregas/1-planificacion-agil-U2/`](entregas/1-planificacion-agil-U2/) | [`docs/backlog.md`](docs/backlog.md): historias, criterios de aceptación, RNF y prioridad |
| 2 | Tablero Kanban (Unidad 3) | [`entregas/2-tablero-kanban-U3/`](entregas/2-tablero-kanban-U3/) | [`docs/kanban.md`](docs/kanban.md) y [`docs/kanban/`](docs/kanban/): columnas, WIP, métricas |
| 3 | Portafolio de modelado y validación (Unidad 4) | [`entregas/3-portafolio-U4/`](entregas/3-portafolio-U4/) | [`docs/modelos.md`](docs/modelos.md), [`docs/modelos/`](docs/modelos/) (BPMN), [`docs/adr/`](docs/adr/), [`docs/prototipo/`](docs/prototipo/), [`docs/trazabilidad.md`](docs/trazabilidad.md) |
| 4 | Lean Startup | [`entregas/4-lean-startup/`](entregas/4-lean-startup/) | [`docs/lean-startup/`](docs/lean-startup/): hipótesis, piloto, capturas antes/después |
| 5 | Práctica DevOps (GitHub Actions, pruebas y despliegue) | [`entregas/5-devops/`](entregas/5-devops/) | [`docs/devops/`](docs/devops/), [`.github/workflows/`](.github/workflows/), [`Dockerfile`](Dockerfile), [`CONTRIBUTING.md`](CONTRIBUTING.md) (estrategia de ramas) |
| 6 | Práctica integradora Kanban + XP | [`entregas/6-integradora-kanban-xp/`](entregas/6-integradora-kanban-xp/) (PDF único con anexos A–D) | código en [`app/`](app/), pruebas en [`tests/`](tests/), [CI](.github/workflows/ci.yml), [`docs/xp.md`](docs/xp.md), [`docs/evidencias/tdd/`](docs/evidencias/tdd/), [`docs/cambio-requisito.md`](docs/cambio-requisito.md), [`docs/retrospectiva.md`](docs/retrospectiva.md), [`docs/bitacora-ia.md`](docs/bitacora-ia.md), [`docs/guion-demo.md`](docs/guion-demo.md) |

## Qué hace

- **Catálogo** de recursos con estado (disponible, averiado, en mantenimiento, retirado), categoría y disponibilidad por fechas.
- **Préstamos:** solicitar → aprobar/rechazar → entregar → devolver. Nunca hay dos préstamos confirmados con fechas superpuestas, ni siquiera con aprobaciones simultáneas.
- **Lista de espera** en orden de llegada: cuando se liberan fechas, la siguiente solicitud vuelve a pendiente, **sin aprobarse sola**.
- **Averías y reparaciones:** un recurso averiado no se presta, y la orden de reparación guarda el historial de cada cambio de estado.
- **Mantenimiento temporal (cambio de requisito CR-01):** se retira un recurso sin perder sus solicitudes.
- **Panel** de préstamos completados, reparaciones y recursos reutilizados.
- **Sin pagos reales.** Usa solo datos sintéticos y no necesita servicios externos ni claves.

## Ejecutar localmente

Requisitos: Python 3.11 o superior.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m app                      # http://127.0.0.1:8000
```

La primera ejecución crea `recircula.db` con datos de demostración. Para reiniciar la demo, borre ese archivo. Variables opcionales: `RECIRCULA_DB` (ruta de la base), `PORT` (puerto) y `RECIRCULA_TOKEN_OPERACION` (secreto que habilita `/api/operacion`; vea `.env.example`).

### Con Docker (la versión desplegada)

```bash
docker run --rm -p 8000:8000 ghcr.io/diobxp/recircula-campus:estable
```

O, con datos persistentes y el secreto en `.env`: `docker compose up`. Detalles del pipeline, los secretos y la recuperación en [`docs/devops/`](docs/devops/README.md).

Para el experimento Lean Startup, `RECIRCULA_PROTOTIPO=antes python -m app` muestra la versión previa a la mejora de la lista de espera (ver `docs/lean-startup/`).

En la interfaz, use el selector **“Estás usando la app como”** (arriba a la derecha) para cambiar entre identidades ficticias: estudiante, propietaria o coordinación. La app se organiza en pestañas: **Inicio** (lo que requiere tu atención y cómo funciona un préstamo), **Catálogo**, **Solicitudes** (cada tarjeta muestra el paso actual y qué sigue), **Reparaciones** y **Panel**. Capturas en `docs/prototipo/capturas/interfaz-*.png`. La documentación interactiva de la API está en http://127.0.0.1:8000/docs.

## Pruebas y calidad

```bash
ruff check .                                   # análisis estático
pytest                                         # 116 pruebas
pytest tests/unit                              # reglas de negocio (rápidas, sin BD ni HTTP)
pytest tests/integracion                       # flujo principal por HTTP, errores, permisos, accesibilidad
pytest --cov --cov-report=term-missing         # cobertura de líneas y ramas de app/
```

La integración continua (`.github/workflows/ci.yml`) ejecuta todo lo anterior en cada push y pull request, con Python 3.11 y 3.12, un umbral de cobertura de 85 % y una prueba de humo del arranque. Qué mide y qué no mide la cobertura: `docs/xp.md` §6.

## Estructura

```
app/
  dominio.py       entidades, estados y reglas puras (RN-01..03, CR-01)
  servicios.py     casos de uso, permisos, lista de espera, transacciones
  repositorio.py   persistencia SQLite
  api.py           API REST (FastAPI) y traducción de errores
  semilla.py       datos sintéticos de demostración
  static/          interfaz web accesible (HTML + JS + CSS sin dependencias)
tests/
  unit/            TDD de reglas de negocio y servicios (incluye concurrencia)
  integracion/     flujo principal por HTTP, errores/permisos, accesibilidad
docs/              backlog, modelos, trazabilidad, Kanban, XP, cambio, contrato, IA, demo
scripts/           crear issues del backlog en GitHub
```

## Documentación

| Documento | Contenido |
|---|---|
| [docs/backlog.md](docs/backlog.md) | Problema, 12 historias priorizadas, criterios de aceptación, RNF |
| [docs/modelos.md](docs/modelos.md) | Modelo de dominio, diagramas de estados y de secuencia, contexto y arquitectura |
| [docs/trazabilidad.md](docs/trazabilidad.md) | 8 trazas historia → modelo → código → prueba |
| [docs/kanban.md](docs/kanban.md) | Tablero, políticas, WIP, DoD, métricas y configuración de GitHub Projects |
| [docs/xp.md](docs/xp.md) | Ciclos TDD, parejas, refactorización, CI, cobertura |
| [docs/adr/0001-concurrencia-sqlite.md](docs/adr/0001-concurrencia-sqlite.md) | Decisión de arquitectura: concurrencia con SQLite |
| [docs/modelos/proceso-prestamo.bpmn](docs/modelos/proceso-prestamo.bpmn) | Proceso BPMN 2.0 editable (bpmn.io / Camunda Modeler) |
| [docs/cambio-requisito.md](docs/cambio-requisito.md) | CR-01: análisis de impacto y evidencias |
| [docs/contrato-entre-equipos.md](docs/contrato-entre-equipos.md) | Dependencia con EventoVivo y contrato |
| [docs/bitacora-ia.md](docs/bitacora-ia.md) | Uso de IA, verificación y riesgos |
| [docs/retrospectiva.md](docs/retrospectiva.md) | Revisiones y retrospectivas semanales |
| [docs/guion-demo.md](docs/guion-demo.md) | Guion de la demo de 5–7 minutos |
| [docs/lean-startup/](docs/lean-startup/README.md) | Experimento construir–medir–aprender: hipótesis, versiones antes/después y capturas |

## Subir a GitHub

```bash
git remote add origin https://github.com/<usuario>/recircula-campus.git
git push -u origin main
bash scripts/crear_issues_github.sh <usuario>/recircula-campus   # opcional, requiere gh
```

Después: proteja `main` según [`CONTRIBUTING.md`](CONTRIBUTING.md) (PR con una aprobación y checks del CI) y configure el tablero según `docs/kanban.md`.

## Limitaciones conocidas

- La identificación es simulada (cabecera `X-Usuario-Id`); en producción se usaría el inicio de sesión institucional.
- El panel cuenta eventos del prototipo y **no** mide ahorro económico ni residuos reales.
- No hay notificaciones (HU-11) ni calificación al devolver (HU-12): quedaron fuera del MVP.

## Evidencias públicas de cierre

Main conserva la versión 1.1.1. La etiqueta de imagen `estable` se restauró a 1.1.0 después de publicar ambas versiones. La recuperación no revierte los commits de main. El paquete admite descarga pública.

| Evidencia | Enlace |
|---|---|
| PR 1 aprobado e integrado | https://github.com/DioBxP/Recircula-campus/pull/1 |
| PR 2 aprobado e integrado | https://github.com/DioBxP/Recircula-campus/pull/2 |
| CI fallida RN-01 | https://github.com/DioBxP/Recircula-campus/actions/runs/46209014559 |
| CI corregida | https://github.com/DioBxP/Recircula-campus/actions/runs/46210105554 |
| Despliegue 1.1.0 | https://github.com/DioBxP/Recircula-campus/actions/runs/46204758950 |
| Despliegue 1.1.1 | https://github.com/DioBxP/Recircula-campus/actions/runs/46207448317 |
| Recuperación a 1.1.0 | https://github.com/DioBxP/Recircula-campus/actions/runs/46208208910 |
| Demo integradora de seis minutos | https://github.com/DioBxP/Recircula-campus/releases/download/v1.1.0/Demo_ReCircula_Campus_6_minutos.mp4 |
| Demo DevOps de cuatro minutos | https://github.com/DioBxP/Recircula-campus/releases/download/v1.1.0/Demo_DevOps_ReCircula_4_minutos.mp4 |

Los videos documentan el prototipo con capturas y texto. Los resultados de publicación y recuperación posteriores se acreditan con las ejecuciones enlazadas. La validación con personas y la rotación de parejas requieren registros propios. Las fechas del tablero y sus métricas son una simulación identificada.
