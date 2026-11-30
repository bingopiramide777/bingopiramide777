"""Carga variables de entorno desde un archivo .env."""

import os
from pathlib import Path


def cargar_env(ruta: str | None = None) -> None:
    """Carga variables de entorno desde un archivo .env."""
    if ruta is None:
        # Buscar .env en el directorio del proyecto
        ruta = Path(__file__).parent.parent / ".env"
    else:
        ruta = Path(ruta)

    if not ruta.exists():
        return

    with open(ruta, "r", encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            clave, valor = linea.split("=", 1)
            clave = clave.strip()
            valor = valor.strip().strip('"').strip("'")
            if clave and clave not in os.environ:
                os.environ[clave] = valor


# Cargar .env al importar el mÃ³dulo
cargar_env()
