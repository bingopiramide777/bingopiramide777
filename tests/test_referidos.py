"""Pruebas del sistema de referidos: cartas gratis, nunca dinero."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from nucleo.almacen import Almacen
from nucleo.referidos import MAX_POR_DIA, Referidos, max_por_dia
from nucleo.usuarios import ErrorDeUsuario, Usuarios


class ReferidosTest(unittest.TestCase):
    def setUp(self):
        self.almacen = Almacen(":memory:")
        self.usuarios = Usuarios(self.almacen)
        self.ref = Referidos(self.almacen)

    def _par(self):
        self.usuarios.registrar("padrino@x.com", "clave12345", "Padrino")
        codigo = self.ref.codigo_de("padrino@x.com")
        self.usuarios.registrar("ahijado@x.com", "clave12345", "Ahijado",
                                codigo_amigo=codigo)
        return codigo

    def _carta(self, referido="ahijado@x.com", padrino="padrino@x.com",
               partida="p1", carton="c1"):
        return self.almacen.anotar_carton_referido(
            f"cr-{carton}", partida, padrino, referido, carton, 1000.0)

    def test_al_registrarse_se_genera_un_codigo(self):
        self.usuarios.registrar("ana@x.com", "clave12345", "Ana")
        codigo = self.ref.codigo_de("ana@x.com")
        self.assertTrue(codigo)
        self.assertEqual(self.almacen.usuario_por_codigo(codigo)["correo"], "ana@x.com")

    def test_los_codigos_no_se_repiten(self):
        self.usuarios.registrar("pepe@x.com", "clave12345", "Pepe")
        self.usuarios.registrar("pepe2@x.com", "clave12345", "Pepe")
        self.assertNotEqual(self.ref.codigo_de("pepe@x.com"), self.ref.codigo_de("pepe2@x.com"))

    def test_una_cuenta_vieja_recibe_codigo_al_pedirlo(self):
        # Cuentas creadas antes de los referidos no traen código. Al pedirlo se
        # les genera uno, y no cambia si se vuelve a pedir.
        self.almacen.crear_usuario("vieja@x.com", "huella", "Vieja", "jugador", 1.0)
        self.assertEqual(self.ref.codigo_de("vieja@x.com"), "")
        codigo = self.usuarios.asegurar_codigo_amigo("vieja@x.com")
        self.assertTrue(codigo)
        self.assertEqual(self.ref.codigo_de("vieja@x.com"), codigo)
        self.assertEqual(self.usuarios.asegurar_codigo_amigo("vieja@x.com"), codigo)

    def test_la_cuenta_de_admin_tiene_codigo(self):
        self.usuarios.asegurar_admin("jefe@x.com", "ClaveAdmin123")
        codigo = self.usuarios.asegurar_codigo_amigo("jefe@x.com")
        self.assertTrue(codigo)
        self.assertEqual(self.almacen.usuario_por_codigo(codigo)["correo"], "jefe@x.com")

    def test_una_cuenta_que_no_existe_no_da_codigo(self):
        self.assertEqual(self.usuarios.asegurar_codigo_amigo("nadie@x.com"), "")

    def test_un_codigo_que_no_existe_falla(self):
        with self.assertRaises(ErrorDeUsuario):
            self.usuarios.registrar("tarde@x.com", "clave12345", "Tarde",
                                    codigo_amigo="NOEXISTE")

    def test_se_guarda_el_correo_del_padrino_no_el_codigo(self):
        codigo = self._par()
        self.assertEqual(self.ref.padrino_de("ahijado@x.com"), "padrino@x.com")
        self.assertTrue(self.ref.codigo_de("ahijado@x.com"))
        self.assertNotEqual(self.ref.codigo_de("ahijado@x.com"), codigo)

    def test_una_sola_carta_por_invitado(self):
        self._par()
        self.assertTrue(self._carta())
        # Aunque juegue otra partida, el invitado ya gastó su carta.
        self.assertFalse(self._carta(partida="p2", carton="c2"))
        self.assertEqual(self.almacen.total_cartones_referido("padrino@x.com"), 1)
        self.assertTrue(self.ref.ya_gano("ahijado@x.com"))

    def test_el_resumen_cuenta_invitados_y_cartas(self):
        self._par()
        self._carta()
        r = self.ref.resumen("padrino@x.com")
        self.assertEqual(r["invitados"], 1)
        self.assertEqual(r["cartones_gratis"], 1)
        self.assertEqual(r["detalle"][0]["invitado"], "ahijado@x.com")
        self.assertEqual(r["detalle"][0]["partida"], "p1")
        # No hay campos de dinero: el incentivo no toca la billetera.
        self.assertNotIn("total", r)
        self.assertNotIn("pct", r)

    def test_el_tope_diario_frena_al_padrino(self):
        self._par()
        self.assertTrue(self.ref.puede_dar("padrino@x.com", ahora=2000.0))
        for i in range(MAX_POR_DIA):
            self._carta(referido=f"invitado{i}@x.com", carton=f"c{i}")
        self.assertFalse(self.ref.puede_dar("padrino@x.com", ahora=2000.0))
        # Al día siguiente vuelve a poder.
        self.assertTrue(self.ref.puede_dar("padrino@x.com", ahora=2000.0 + 86401))

    def test_el_tope_diario_se_ajusta_por_entorno(self):
        with patch.dict(os.environ, {"BINGO_REFERIDO_MAX_DIA": "2"}):
            self.assertEqual(max_por_dia(), 2)
        with patch.dict(os.environ, {"BINGO_REFERIDO_MAX_DIA": "999"}):
            self.assertEqual(max_por_dia(), MAX_POR_DIA)

    def test_sin_padrino_no_hay_carta_ni_resumen(self):
        self.usuarios.registrar("solo@x.com", "clave12345", "Solo")
        self.assertEqual(self.ref.padrino_de("solo@x.com"), "")
        self.assertFalse(self.ref.ya_gano("solo@x.com"))
        r = self.ref.resumen("solo@x.com")
        self.assertEqual(r["invitados"], 0)
        self.assertEqual(r["cartones_gratis"], 0)


if __name__ == "__main__":
    unittest.main()
