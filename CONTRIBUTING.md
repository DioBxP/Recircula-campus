# Cómo trabajamos en este repositorio

## Estrategia de ramas (GitHub Flow con versiones etiquetadas)

| Rama | Para qué | Quién integra |
|---|---|---|
| `main` | Siempre estable: todo lo que está aquí pasó el CI y una revisión. Cada versión publicada es una etiqueta `vX.Y.Z` sobre `main`. | Solo por *pull request* |
| `feature/HU-xx-descripcion` | Una historia del backlog (p. ej. `feature/HU-13-contenedor-y-despliegue`) | Quien la desarrolla abre el PR |
| `fix/descripcion` | Corrección de un defecto o de una regla de negocio | Ídem |
| `docs/descripcion` | Solo documentación | Ídem |

Reglas:

1. Nadie hace push directo a `main`. Se configura en **Settings → Branches → Branch protection rules** para `main`, con dos condiciones: *Require a pull request before merging* con **1 aprobación**, y *Require status checks to pass* con los checks **calidad-y-pruebas** e **imagen-y-verificacion**.
2. Cada PR enlaza **una historia, un criterio de aceptación y la prueba** que lo verifica (plantilla en `.github/pull_request_template.md`).
3. Lo revisa **otra persona del equipo**, distinta de la pareja que lo programó. Si pide cambios, se corrigen en la misma rama.
4. Se integra con *Squash and merge* o *Merge commit*. La rama se borra después.
5. Para publicar una versión: actualizar `__version__` en `app/__init__.py`, integrar y crear la etiqueta (`git tag v1.2.0 && git push origin v1.2.0`). El workflow **Despliegue** hace el resto.

Las contribuciones anteriores a la práctica DevOps (incrementos 1 y 2) se integraron directamente en `main`. Desde la versión 1.1.0 se usa este flujo.

## Mensajes de commit

`tipo(alcance): resumen en presente`. Los tipos son `feat`, `fix`, `test`, `refactor`, `docs` y `ci`. En TDD: `test(...)` para el rojo, `feat`/`fix(...)` para el verde y `refactor(...)` para la mejora.

## Antes de abrir un PR

```bash
ruff check .
pytest
python -m app            # y en otra terminal:
python scripts/verificar_despliegue.py http://127.0.0.1:8000
```
