"""Comprueba que los textos de referidos estén en todos los idiomas."""

from __future__ import annotations

import os
import re
import unittest

RUTA = os.path.join(os.path.dirname(__file__), "..", "web", "static", "i18n.js")
IDIOMAS = ("es", "en", "zh", "pt", "fr", "de", "it", "ru", "ar", "hi",
           "ja", "ko", "id", "tr")
CLAVES = (
    "nav.referidos", "mesa.cartas_gratis", "referidos.titulo",
    "referidos.entrada", "referidos.tu_codigo", "referidos.copiar",
    "referidos.tu_enlace", "referidos.copiar_enlace",
    "referidos.enlace_copiado", "referidos.copiar_enlace_manual",
    "referidos.pie", "referidos.entra", "referidos.sin_cartas",
    "referidos.tabla_amigo", "referidos.tabla_partida",
    "referidos.tabla_cuando", "referidos.codigo_copiado",
    "referidos.copiar_manual", "referidos.reglas",
    "referidos.regla_padrino", "referidos.pastilla",
)

CLAVES_LOBBY = (
    "nav.salas", "lobby.titulo", "lobby.entrada", "lobby.en_vivo",
    "lobby.juego", "lobby.entrar", "lobby.jugadores_titulo",
    "lobby.jugadores_entrada", "lobby.crear",
)


class I18nTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(RUTA, encoding="utf-8") as f:
            texto = f.read()
        cls.bloques = {}
        for code in IDIOMAS:
            inicio = texto.index(f"\n  {code}: {{")
            siguiente = re.search(r"\n  [a-z]{2}: \{", texto[inicio + 1:])
            fin = inicio + 1 + siguiente.start() if siguiente else texto.index("\n};", inicio)
            cls.bloques[code] = texto[inicio:fin]

    def _valor(self, code: str, clave: str) -> str:
        m = re.search(rf'"{re.escape(clave)}": "(.*)",', self.bloques[code])
        self.assertIsNotNone(m, f"{code} no tiene {clave}")
        return m.group(1)

    def test_todos_los_idiomas_tienen_las_claves_de_referidos(self):
        for code in IDIOMAS:
            for clave in CLAVES:
                self.assertIn(f'"{clave}"', self.bloques[code],
                              f"{code} no tiene {clave}")

    def test_todos_los_idiomas_tienen_las_claves_del_lobby(self):
        for code in IDIOMAS:
            for clave in CLAVES_LOBBY:
                self.assertIn(f'"{clave}"', self.bloques[code],
                              f"{code} no tiene {clave}")

    def test_los_marcadores_coinciden_con_el_espanol(self):
        def marcadores(texto: str) -> list[str]:
            return sorted(re.findall(r"\{([a-z]+)\}", texto))

        for clave in ("mesa.cartas_gratis", "referidos.pie", "referidos.pastilla",
                      "lobby.en_vivo", "lobby.entrar"):
            base = marcadores(self._valor("es", clave))
            for code in IDIOMAS:
                self.assertEqual(marcadores(self._valor(code, clave)), base,
                                 f"{code} cambió los marcadores de {clave}")


if __name__ == "__main__":
    unittest.main()
