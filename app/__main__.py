"""Arranque local: `python -m app` (usa SQLite en ./recircula.db con datos sintéticos)."""
import os

import uvicorn

from app.api import create_app


def main() -> None:
    ruta_db = os.environ.get("RECIRCULA_DB", "recircula.db")
    puerto = int(os.environ.get("PORT", "8000"))
    # Experimento Lean Startup: RECIRCULA_PROTOTIPO=antes muestra la versión sin la mejora
    version = os.environ.get("RECIRCULA_PROTOTIPO", "despues").strip().lower()
    app = create_app(ruta_db, sembrar=True, mejora_espera=(version != "antes"))
    print(f"ReCircula Campus en http://127.0.0.1:{puerto}  (base de datos: {ruta_db}, "
          f"prototipo: {'antes' if version == 'antes' else 'despues'})")
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=puerto)


if __name__ == "__main__":
    main()
