# Guion de la demo DevOps (3–5 minutos)

| Tiempo | Qué se muestra | Qué se dice |
|---|---|---|
| 0:00–0:30 | README del repositorio y `CONTRIBUTING.md` | Mismo proyecto Kanban–XP. Estrategia de ramas: `main` solo por PR con CI verde y la revisión de un compañero |
| 0:30–1:20 | `.github/workflows/ci.yml` y una ejecución verde en **Actions** | Las etapas: ruff, pruebas unitarias e integración, cobertura ≥ 85 %, humo, imagen Docker y verificación del producto. Abrir el resumen con «TODO OK» |
| 1:20–2:30 | **PR #2**: la ejecución roja, el log con «7 failed» y luego la verde | El fallo controlado en RN-01 (fin exclusivo). Qué pruebas lo atraparon y por qué; la imagen nunca se construyó. La corrección y el comentario de análisis. La aprobación del compañero |
| 2:30–3:30 | Terminal: `docker run -p 8000:8000 ghcr.io/jesuslpe/recircula-campus:estable`, navegador en `/api/salud` y la app; `python scripts/verificar_despliegue.py http://127.0.0.1:8000` | Versión desplegada, recorrido principal y caso de error (fechas invertidas → mensaje claro). `docker logs` muestra una línea por petición y el token no aparece |
| 3:30–4:30 | **Actions → Despliegue** (v1.1.1) y **Recuperar versión estable** con 1.1.0 | Solo lo verificado llega a `estable`. Cómo se vuelve a la versión anterior con un clic, verificándola antes |
| 4:30–5:00 | Settings → Secrets (solo el **nombre** del secreto, nunca el valor) | Cómo se trata el secreto. Cierre: qué aprendimos |

No mostrar en pantalla el valor del secreto, el archivo `.env` ni datos personales.
