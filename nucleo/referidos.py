"""Sistema de referidos: invita y gana cartas de entrada gratis.

El incentivo NO es dinero: la billetera (saldo y billetera cripto) no se toca.
Cuando un invitado hace su primera entrada pagada en una partida, el padrino
recibe una carta gratis en esa misma partida, para jugar junto a su invitado.

Frenos anti-abuso (cuentas falsas):

- Solo dispara una entrada PAGADA del invitado. Como no hay transferencias ni
  bonos de bienvenida, tener saldo exige un depósito real aprobado.
- El invitado debe estar verificado (correo confirmado cuando hay correo).
- Una sola carta gratis por cuenta invitada en toda su vida (índice único).
- Tope de cartas gratis por padrino cada 24 h (``BINGO_REFERIDO_MAX_DIA``).
- No valen autoreferidos ni referidos cruzados (A invita a B y B a A).
- No se regala carta en una sala creada por el propio padrino.
- El padrino debe ser una cuenta activa de jugador, no la administración.
- Con ``BINGO_REFERIDO_EXIGE_PADRINO_ACTIVO=1``, el padrino debe haber jugado
  al menos una partida pagada: así no se pueden criar cuentas solo a cobrar.
"""

from __future__ import annotations

import os
import time

from .almacen import Almacen

# Cuántas cartas gratis puede recibir un padrino en 24 horas.
MAX_POR_DIA = 5


def max_por_dia() -> int:
    """El tope diario de cartas gratis por padrino, leído del entorno."""
    try:
        valor = int(os.environ.get("BINGO_REFERIDO_MAX_DIA", "") or MAX_POR_DIA)
    except ValueError:
        return MAX_POR_DIA
    return valor if 0 <= valor <= 100 else MAX_POR_DIA


def exige_padrino_activo() -> bool:
    """¿Hay que haber jugado una partida pagada para cobrar la carta gratis?

    Apagado por defecto; en producción se enciende con
    ``BINGO_REFERIDO_EXIGE_PADRINO_ACTIVO=1``.
    """
    valor = (os.environ.get("BINGO_REFERIDO_EXIGE_PADRINO_ACTIVO", "") or "").strip().lower()
    return valor in ("1", "true", "si", "sí", "yes", "on")


class Referidos:
    def __init__(self, almacen: Almacen) -> None:
        self.almacen = almacen

    # -- consultas --

    def padrino_de(self, correo: str) -> str:
        fila = self.almacen.usuario((correo or "").strip().lower())
        if fila is None:
            return ""
        claves = fila.keys()
        return (fila["referido_por"] if "referido_por" in claves else "") or ""

    def codigo_de(self, correo: str) -> str:
        fila = self.almacen.usuario((correo or "").strip().lower())
        if fila is None:
            return ""
        claves = fila.keys()
        return (fila["codigo_amigo"] if "codigo_amigo" in claves else "") or ""

    def ya_gano(self, referido: str) -> bool:
        """¿Ese invitado ya generó su carta gratis? Solo se puede una vez."""
        return self.almacen.carton_referido_de((referido or "").strip().lower()) is not None

    def puede_dar(self, padrino: str, ahora: float | None = None) -> bool:
        """¿Le quedan cartas gratis hoy a ese padrino?"""
        desde = (ahora or time.time()) - 86400
        return self.almacen.cartones_referido_hoy(padrino, desde) < max_por_dia()

    def resumen(self, correo: str) -> dict:
        """Lo que ve un jugador en su pantalla de referidos."""
        correo = (correo or "").strip().lower()
        invitados = self.almacen.invitados_de(correo)
        cartones = self.almacen.cartones_referido_de(correo)
        return {
            "codigo": self.codigo_de(correo),
            "invitados": len(invitados),
            "cartones_gratis": len(cartones),
            "max_por_dia": max_por_dia(),
            "detalle": [
                {"invitado": c["referido"], "partida": c["partida"],
                 "cuando": c["cuando"]}
                for c in cartones
            ],
        }
