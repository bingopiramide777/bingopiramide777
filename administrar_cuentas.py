"""Desbloquea la cuenta de administracion y agrega otra cuenta como admin.

Trabaja sobre la MISMA base de datos que el servidor:
  - En produccion (Render) usa DATABASE_URL si existe; si no, el fichero SQLite
    que indique BINGO_DB (por defecto bingo777.db).
  - En local, el fichero bingo777.db del directorio actual.

Uso:
    python administrar_cuentas.py

Contrasenas (opcional):
    CLAVE_ADMIN         -> la misma para las dos cuentas
    CLAVE_BINGOPIRAMIDE -> solo para bingopiramide777@gmail.com
    CLAVE_ELIECER       -> solo para eliecerdepablos@gmail.com
Si no se indica ninguna, se genera una clave segura por cuenta y se muestra
una sola vez por pantalla: guardala.
"""

from __future__ import annotations

import os
import secrets

from nucleo.almacen_pg import abrir_almacen
from nucleo.usuarios import Usuarios

ADMIN_PRINCIPAL = "bingopiramide777@gmail.com"
ADMIN_NUEVA = "eliecerdepablos@gmail.com"
CLAVE_FIJA_PRINCIPAL = "Melecio1945lucila1935."
CLAVE_FIJA_NUEVA = "Eliecer777."


def _clave(nombre_env: str, por_defecto: str) -> tuple[str, bool]:
    """Devuelve (clave, generada). Aprovecha CLAVE_ADMIN como respaldo."""
    valor = os.environ.get(nombre_env) or por_defecto
    if valor:
        return valor, False
    return secrets.token_urlsafe(12), True


def _asegurar_admin(usuarios: Usuarios, correo: str, clave: str) -> bool:
    """Deja la cuenta como admin activa y verificada, con clave nueva.

    Si no existe la crea; si existe la promueve a admin, la reactiva, la marca
    verificada y le pone la clave nueva (cerrando sus sesiones abiertas).
    Devuelve True si la cuenta no existia y hubo que crearla.
    """
    almacen = usuarios.almacen
    u = usuarios.usuario(correo)
    creada = u is None
    if creada:
        usuarios.asegurar_admin(correo, clave)
    else:
        if u.rol != "admin":
            almacen.cambiar_rol(correo, "admin")
        usuarios.cambiar_clave(correo, clave)
    usuarios.activar(correo, True)
    usuarios.marcar_verificado(correo)
    usuarios.asegurar_codigo_amigo(correo)
    usuarios.asegurar_codigo_invitacion(correo)
    return creada


def main() -> None:
    almacen = abrir_almacen()
    usuarios = Usuarios(almacen)

    clave_principal, gen1 = _clave("CLAVE_BINGOPIRAMIDE", os.environ.get("CLAVE_ADMIN", "") or CLAVE_FIJA_PRINCIPAL)
    clave_nueva, gen2 = _clave("CLAVE_ELIECER", os.environ.get("CLAVE_ADMIN", "") or CLAVE_FIJA_NUEVA)

    print(f"Base de datos: {almacen.ruta}")

    creada1 = _asegurar_admin(usuarios, ADMIN_PRINCIPAL, clave_principal)
    print(f"  {ADMIN_PRINCIPAL}: {'cuenta creada' if creada1 else 'cuenta desbloqueada'} como admin")

    creada2 = _asegurar_admin(usuarios, ADMIN_NUEVA, clave_nueva)
    print(f"  {ADMIN_NUEVA}: {'cuenta creada' if creada2 else 'cuenta actualizada'} como admin")

    print("\n  ACCESO AL PANEL (/admin)")
    print(f"  Correo: {ADMIN_PRINCIPAL}")
    print(f"  Clave:  {clave_principal}" + ("   (generada, guardala)" if gen1 else ""))
    print()
    print(f"  Correo: {ADMIN_NUEVA}")
    print(f"  Clave:  {clave_nueva}" + ("   (generada, guardala)" if gen2 else ""))
    print()


if __name__ == "__main__":
    main()
