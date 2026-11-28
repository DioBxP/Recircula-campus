# Práctica DevOps · integración continua, despliegue y recuperación

Historia: **HU-13** · Criterios **CA-13.1 a CA-13.5** (`docs/backlog.md`) · Traza **T9** (`docs/trazabilidad.md`).

## 1. Arquitectura mínima del despliegue

No se contrató ningún servicio de nube. Se usa **GitHub Container Registry (GHCR)**, que es gratuito, como destino del despliegue. Cualquier persona puede ejecutar la misma imagen en su equipo con Docker, como **entorno local reproducible**.

```mermaid
flowchart LR
    dev["Equipo<br/>rama feature/fix"] -->|push / pull request| gh["GitHub<br/>repositorio"]
    gh --> ci["Workflow CI<br/>ruff · pytest · cobertura<br/>imagen + verificación"]
    gh -->|etiqueta vX.Y.Z| cd["Workflow Despliegue"]
    sec[("GitHub Secrets<br/>RECIRCULA_TOKEN_OPERACION")] -.-> ci
    sec -.-> cd
    cd -->|"push :X.Y.Z, :sha-xxxxxxx"| ghcr[("GHCR<br/>ghcr.io/jesuslpe/recircula-campus")]
    cd -->|"verificación OK → :estable"| ghcr
    rec["Workflow Recuperar<br/>(manual)"] -->|":estable → versión anterior"| ghcr
    ghcr -->|docker run / compose| local["Equipo del docente o del equipo<br/>Contenedor: FastAPI + SQLite en volumen /datos"]
```

| Pieza | Detalle |
|---|---|
| Imagen | `Dockerfile` basado en `python:3.12-slim`, con usuario sin privilegios, volumen `/datos` para SQLite y `HEALTHCHECK` sobre `/api/salud` |
| Etiquetas | `X.Y.Z` (versión SemVer), `sha-xxxxxxx` (commit) y `estable` (la última versión verificada) |
| Configuración | Variables de entorno `PORT`, `HOST`, `RECIRCULA_DB`, `RECIRCULA_TOKEN_OPERACION`. La versión y el commit se fijan al construir la imagen |
| Registros | Una línea por petición en la salida estándar (`docker logs`): `GET /api/operacion 200 0.5ms usuario=-` |

## 2. Etapas del pipeline

**CI** (`.github/workflows/ci.yml`) se ejecuta en cada push a cualquier rama y en cada pull request a `main`:

| Etapa | Qué comprueba |
|---|---|
| Instalar dependencias | Que `requirements-dev.txt` se instala limpio en Python 3.11 y 3.12 (matriz) |
| Análisis estático (ruff) | Estilo, imports, errores probables (`E, F, W, I, B, UP`) |
| Pruebas unitarias | Reglas de negocio RN-01 a RN-04 y CR-01 en el dominio, sin BD ni HTTP |
| Pruebas de integración | Flujo principal por HTTP, errores y permisos (400/403/404/409), accesibilidad, operación (HU-13) |
| Cobertura ≥ 85 % | Que las pruebas ejercitan el código de `app/` (líneas y ramas). Publica `coverage.xml` |
| Prueba de humo | Que `python -m app` arranca y responde |
| Construir imagen | Que el `Dockerfile` produce una imagen con la versión y el commit |
| Verificar el producto | Que el contenedor queda *healthy* y `scripts/verificar_despliegue.py` pasa el recorrido principal, los 3 casos de error y la operación con secreto |
| Registros | Que se muestran los registros del contenedor y que el token **no** aparece en ellos |

**Despliegue** (`despliegue.yml`) se ejecuta al crear una etiqueta `vX.Y.Z`. Primero comprueba que la etiqueta coincide con `__version__`. Luego construye y publica la imagen, ejecuta **la imagen ya publicada**, la verifica y, solo si todo pasa, la promueve a `estable`.

**Recuperar versión estable** (`recuperacion.yml`) se ejecuta a mano. Verifica una versión anterior ya publicada y vuelve a apuntar `estable` a ella.

## 3. Ejecutar la versión desplegada (entorno local reproducible)

```bash
docker run --rm -p 8000:8000 ghcr.io/jesuslpe/recircula-campus:estable
# o una versión concreta
docker run --rm -p 8000:8000 ghcr.io/jesuslpe/recircula-campus:1.1.0
```

Con persistencia y secreto: copie `.env.example` como `.env`, complete el token y ejecute `docker compose up`. El archivo `.env` está en `.gitignore`. Sin Docker: `pip install -r requirements.txt && python -m app` (ver README).

Para verificar cualquier despliegue: `python scripts/verificar_despliegue.py http://127.0.0.1:8000`. Si exporta `RECIRCULA_TOKEN_OPERACION`, también se comprueba `/api/operacion`.

## 4. Secretos

- `RECIRCULA_TOKEN_OPERACION` se guarda en **Settings → Secrets and variables → Actions** del repositorio. Los workflows lo leen como `${{ secrets.RECIRCULA_TOKEN_OPERACION }}` y lo registran con `::add-mask::`, así GitHub lo reemplaza por `***` en cualquier log. Si el secreto no existe (por ejemplo, en un fork), cada ejecución genera uno aleatorio y temporal.
- La imagen **no** contiene el token: se pasa al ejecutar (`-e` o `.env`).
- La aplicación compara el token con `hmac.compare_digest` y nunca lo escribe en respuestas ni registros. Lo comprueban `test_operacion.py` (CA-13.3) y un paso del CI que busca el valor en `docker logs`.
- Para publicar en GHCR se usa el `GITHUB_TOKEN` automático de cada ejecución. No hay claves personales en el repositorio.

## 5. Versión desplegada, registros y recuperación

- **Qué versión corre:** `GET /api/salud` devuelve, por ejemplo, `{"version": "1.1.0", "commit": "a1b2c3d", ...}`. En la imagen, la etiqueta OCI `org.opencontainers.image.version` dice lo mismo.
- **Registros:** `docker logs <contenedor>` muestra el arranque (versión, commit, si el token está configurado, *sin* su valor) y una línea por petición. `GET /api/operacion` (con token) resume las peticiones, los errores 5xx, el tiempo activo y los conteos de la base.
- **Volver a una versión estable:**
  1. En **Actions → Recuperar versión estable → Run workflow**, escribir la versión anterior (p. ej. `1.1.0`). El workflow la verifica y mueve `estable`.
  2. Quien ejecuta el contenedor: `docker compose pull && docker compose up -d` (o `docker run ...:estable`).
  3. En el código: `git revert <commit>` en una rama `fix/...`, abrir PR, revisión y nueva versión de parche.

## 6. Evidencias

Las ejecuciones (fallida, corregida, despliegue y recuperación) están enlazadas en `docs/devops/evidencias.md`.
