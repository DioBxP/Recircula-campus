"""Arranque: `python -m app` (usa SQLite en ./recircula.db con datos sintéticos).

Variables de entorno (ninguna es obligatoria):
  RECIRCULA_DB              ruta de la base SQLite (por defecto ./recircula.db)
  HOST, PORT                interfaz y puerto (por defecto 127.0.0.1:8000)
  RECIRCULA_PROTOTIPO       "antes" muestra la versión previa del experimento Lean Startup
  RECIRCULA_TOKEN_OPERACION secreto que habilita /api/operacion (nunca se escribe en el log)
  RECIRCULA_VERSION, RECIRCULA_COMMIT  versión y commit desplegados (los fija la imagen)
"""
import logging
import os

import uvicorn

from app.api import create_app


def main() -> None:
    ruta_db = os.environ.get("RECIRCULA_DB", "recircula.db")
    puerto = int(os.environ.get("PORT", "8000"))
    # Experimento Lean Startup: RECIRCULA_PROTOTIPO=antes muestra la versión sin la mejora
    prototipo = os.environ.get("RECIRCULA_PROTOTIPO", "despues").strip().lower()
    token = os.environ.get("RECIRCULA_TOKEN_OPERACION") or None
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s %(message)s")
    app = create_app(ruta_db, sembrar=True, mejora_espera=(prototipo != "antes"),
                     token_operacion=token, version=os.environ.get("RECIRCULA_VERSION"),
                     commit=os.environ.get("RECIRCULA_COMMIT"))
    logging.getLogger("recircula").info(
        "ReCircula Campus %s (commit %s) en http://%s:%s · base: %s · prototipo: %s · "
        "token de operación: %s", app.version, app.state.commit,
        os.environ.get("HOST", "127.0.0.1"), puerto, ruta_db,
        "antes" if prototipo == "antes" else "despues",
        "configurado" if token else "no configurado")
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=puerto,
                access_log=False)  # el registro de acceso propio ya cubre cada petición


if __name__ == "__main__":
    main()
