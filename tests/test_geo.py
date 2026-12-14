"""Pruebas de la geolocalización por IP y del idioma por país."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from nucleo import geo, idiomas


class GeoTests(unittest.TestCase):
    def setUp(self):
        geo._cache.clear()

    def test_reconoce_ip_publica(self):
        self.assertTrue(geo.es_ip_publica("8.8.8.8"))
        self.assertTrue(geo.es_ip_publica("2001:4860:4860::8888"))
        for ip in ("127.0.0.1", "10.0.0.1", "192.168.1.5", "172.16.0.1",
                   "::1", "", "no-es-ip"):
            self.assertFalse(geo.es_ip_publica(ip), ip)

    def test_saca_la_ip_de_las_cabeceras(self):
        self.assertEqual(
            geo.ip_de({"X-Forwarded-For": "8.8.8.8, 10.0.0.1"}), "8.8.8.8")
        self.assertEqual(
            geo.ip_de({"CF-Connecting-IP": "1.1.1.1",
                       "X-Forwarded-For": "8.8.8.8"}), "1.1.1.1")
        self.assertIsNone(geo.ip_de({"X-Forwarded-For": "10.0.0.1"}))

    def test_no_consulta_ip_privada(self):
        with patch("nucleo.geo._consultar") as consultar:
            self.assertIsNone(geo.geolocalizar("127.0.0.1"))
            consultar.assert_not_called()

    def test_cachea_la_consulta(self):
        datos = {"pais": "BR", "region": "São Paulo",
                 "ciudad": "São Paulo", "zona": "America/Sao_Paulo"}
        with patch("nucleo.geo._consultar", return_value=datos) as consultar:
            self.assertEqual(geo.geolocalizar("8.8.8.8"), datos)
            self.assertEqual(geo.geolocalizar("8.8.8.8"), datos)
            self.assertEqual(consultar.call_count, 1)

    def test_pais_de_ip_valido(self):
        with patch("nucleo.geo._consultar", return_value={
                "pais": "BR", "region": "", "ciudad": "", "zona": ""}):
            self.assertEqual(geo.pais_de_ip("8.8.8.8"), "BR")
        geo._cache.clear()
        with patch("nucleo.geo._consultar", return_value={
                "pais": "XX", "region": "", "ciudad": "", "zona": ""}):
            self.assertIsNone(geo.pais_de_ip("8.8.4.4"))

    def test_servicio_caido_no_revienta(self):
        with patch("nucleo.geo._consultar", return_value=None):
            self.assertIsNone(geo.geolocalizar("8.8.8.8"))

    def test_se_puede_apagar(self):
        with patch.dict(os.environ, {"BINGO_GEO_IP": "0"}):
            self.assertFalse(geo.activo())
            with patch("nucleo.geo._consultar") as consultar:
                self.assertIsNone(geo.geolocalizar("8.8.8.8"))
                consultar.assert_not_called()

    def test_idioma_por_pais(self):
        self.assertEqual(idiomas.idioma_para_pais("BR"), "pt")
        self.assertEqual(idiomas.idioma_para_pais("jp"), "ja")
        self.assertEqual(idiomas.idioma_para_pais("IN"), "hi")
        self.assertIsNone(idiomas.idioma_para_pais("XX"))

    def test_detectar_respeta_navegador_y_cae_al_pais(self):
        self.assertEqual(idiomas.detectar("es-MX,es", "BR"), "es")
        self.assertEqual(idiomas.detectar("th-TH", "BR"), "pt")
        self.assertEqual(idiomas.detectar("", "JP"), "ja")
        self.assertEqual(idiomas.detectar("", "XX"), "en")
        self.assertEqual(idiomas.detectar("", None), "es")


if __name__ == "__main__":
    unittest.main()
