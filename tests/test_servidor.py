"""Pruebas del servidor: se arranca de verdad y se juega por HTTP.

Nada de simulacros: cada prueba levanta su propio servidor con su base de datos.
Si esto pasa, la web funciona.
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

from nucleo import Almacen
from web.servidor import Juego, crear_servidor

ADMIN = "bingopiramide777@gmail.com"
CLAVE_ADMIN = "ClaveAdmin777"


class ServidorTest(unittest.TestCase):
    def setUp(self):
        self.ruta = os.path.join(tempfile.mkdtemp(), "prueba.db")
        self.almacen = Almacen(self.ruta)
        self.juego = Juego(almacen=self.almacen, correo_admin=ADMIN, clave_admin=CLAVE_ADMIN)
        self.servidor = crear_servidor(host="127.0.0.1", puerto=0, juego=self.juego)
        self.puerto = self.servidor.server_address[1]
        self.hilo = threading.Thread(target=self.servidor.serve_forever, daemon=True)
        self.hilo.start()

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()
        self.hilo.join(timeout=5)
        self.almacen.cerrar()

    # -- ayuda --

    def pedir(self, ruta, datos=None, token=None, cabeceras_extra=None,
              devolver_cabeceras=False):
        cabeceras = {"Content-Type": "application/json"}
        if token:
            cabeceras["Authorization"] = "Bearer " + token
        if cabeceras_extra:
            cabeceras.update(cabeceras_extra)
        cuerpo = json.dumps(datos).encode() if datos is not None else None
        peticion = urllib.request.Request(
            f"http://127.0.0.1:{self.puerto}{ruta}", data=cuerpo, headers=cabeceras,
            method="POST" if cuerpo else "GET")
        try:
            with urllib.request.urlopen(peticion, timeout=10) as r:
                cuerpo_r = json.loads(r.read().decode())
                return (r.status, cuerpo_r, r.headers) if devolver_cabeceras else (r.status, cuerpo_r)
        except urllib.error.HTTPError as e:
            cuerpo_r = json.loads(e.read().decode())
            return (e.code, cuerpo_r, e.headers) if devolver_cabeceras else (e.code, cuerpo_r)

    def usuario(self, correo, clave="miClaveSegura1", recarga=None):
        self.pedir("/api/registro", {"correo": correo, "clave": clave})
        _, d = self.pedir("/api/entrar", {"correo": correo, "clave": clave})
        token = d["token"]
        if recarga:
            # El saldo se ingresa como lo hace la administración: el jugador ya no
            # puede recargarse solo (eso era un agujero de dinero gratis).
            self.pedir("/api/recargar", {"correo": correo, "importe": recarga}, self.admin())
        return token

    def admin(self):
        _, d = self.pedir("/api/entrar", {"correo": ADMIN, "clave": CLAVE_ADMIN})
        return d["token"]

    # -- pruebas básicas --

    def test_salud(self):
        estado, datos = self.pedir("/api/salud")
        self.assertEqual(estado, 200)
        self.assertEqual(datos["estado"], "bien")

    def test_la_portada_se_sirve(self):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.puerto}/", timeout=10) as r:
            html = r.read().decode()
        self.assertEqual(r.status, 200)
        self.assertIn("BINGO", html)
        self.assertIn("Somos la pepa del queso", html)
        self.assertIn("billetera-cartas-gratis", html)

    def test_el_panel_de_admin_se_sirve(self):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.puerto}/admin", timeout=10) as r:
            html = r.read().decode()
        self.assertEqual(r.status, 200)
        self.assertIn("administración", html.lower())

    def test_la_pagina_del_oraculo_se_sirve(self):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.puerto}/reclamar-oraculo.html", timeout=10) as r:
            html = r.read().decode()
        self.assertEqual(r.status, 200)
        self.assertIn("MiningClaim", html)
        self.assertIn("0xb8AE095350e8B141204b4bD61894be08EFed54fc", html)
        self.assertIn("claimMiningReward", html)
        self.assertIn("Abrir en MetaMask", html)

    def test_la_pagina_de_validacion_institucional_se_sirve(self):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.puerto}/validacion-institucional.html", timeout=10) as r:
            html = r.read().decode()
        self.assertEqual(r.status, 200)
        self.assertIn("InstitutionalAttestation", html)
        self.assertIn("0xb8AE095350e8B141204b4bD61894be08EFed54fc", html)
        self.assertIn("0xf95BC83D3892D39B85E1b347638F46b9eBff2910", html)

    def test_el_panel_tiene_boton_para_volver_al_juego(self):
        # El panel es otra página: en el móvil, sin este botón la única salida
        # era la flecha del navegador (y a veces cierra la app).
        with urllib.request.urlopen(f"http://127.0.0.1:{self.puerto}/admin", timeout=10) as r:
            html = r.read().decode()
        self.assertIn("volver-juego", html)
        self.assertIn("Volver al juego", html)

    def test_la_portada_tiene_el_escaparate_de_ganadores(self):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.puerto}/", timeout=10) as r:
            html = r.read().decode()
        self.assertIn("portada-ganadores", html)

    def test_el_escaparate_de_ganadores_es_publico(self):
        # Sin sesión: se ven los últimos que cantaron bingo, con el nombre corto.
        self.almacen.crear_usuario("ana@correo.com", "x", "Ana Pérez", "jugador", time.time())
        self.almacen.guardar_sala({"id": "sala-roma", "nombre": "Sala Roma", "modo": "normal",
                                   "precio_carton": 100, "creada": time.time()})
        self.almacen.guardar_partida({
            "id": "p1", "sala": "sala-roma", "patron": "linea_h1", "precio_carton": 100,
            "estado": "terminada", "ganador": "ana@correo.com", "premio": 150_000,
            "terminada": time.time(), "ganadores": "[]", "plazas": 1})
        estado, datos = self.pedir("/api/ganadores")
        self.assertEqual(estado, 200)
        self.assertEqual(len(datos["ganadores"]), 1)
        g = datos["ganadores"][0]
        self.assertEqual(g["nombre"], "Ana P.")
        self.assertEqual(g["sala"], "Sala Roma")
        self.assertEqual(g["premio_texto"], "USDT 1.500,00")
        self.assertNotIn("@", g["nombre"])

    def test_sin_ganadores_la_lista_viene_vacia(self):
        estado, datos = self.pedir("/api/ganadores")
        self.assertEqual(estado, 200)
        self.assertEqual(datos["ganadores"], [])

    def test_no_se_puede_salir_de_la_carpeta_web(self):
        estado, _ = self.pedir("/../servidor.py")
        self.assertIn(estado, (400, 404))

    def test_head_responde_sin_cuerpo(self):
        # Los monitores de disponibilidad y las vistas previas de enlaces usan
        # HEAD: debe responder como GET pero sin cuerpo.
        for ruta in ("/", "/estilos.css", "/app.js", "/api/salud"):
            peticion = urllib.request.Request(
                f"http://127.0.0.1:{self.puerto}{ruta}", method="HEAD")
            with urllib.request.urlopen(peticion, timeout=10) as r:
                self.assertEqual(r.status, 200)
                self.assertEqual(r.read(), b"")

    def test_los_videos_se_sirven_por_trozos(self):
        # El vídeo de la billetera se pide por trozos (Range) para poder
        # reproducir y adelantar sin bajar el archivo entero.
        from web.servidor import RAIZ_WEB
        nombre = "prueba-rango.mp4"
        camino = os.path.join(RAIZ_WEB, nombre)
        datos = bytes(range(256)) * 8  # 2048 bytes
        with open(camino, "wb") as f:
            f.write(datos)
        try:
            # Sin Range: se sirve completo y con el tipo de vídeo correcto.
            with urllib.request.urlopen(
                    f"http://127.0.0.1:{self.puerto}/{nombre}", timeout=10) as r:
                self.assertEqual(r.status, 200)
                self.assertEqual(r.headers["Content-Type"], "video/mp4")
                self.assertEqual(r.headers["Accept-Ranges"], "bytes")
                self.assertEqual(r.read(), datos)

            # Con Range: solo el trozo pedido, en 206.
            peticion = urllib.request.Request(
                f"http://127.0.0.1:{self.puerto}/{nombre}",
                headers={"Range": "bytes=10-19"})
            with urllib.request.urlopen(peticion, timeout=10) as r:
                self.assertEqual(r.status, 206)
                self.assertEqual(r.headers["Content-Range"], f"bytes 10-19/{len(datos)}")
                self.assertEqual(r.read(), datos[10:20])
        finally:
            os.remove(camino)

    def test_sin_token_no_hay_saldo(self):
        estado, datos = self.pedir("/api/saldo")
        self.assertEqual(estado, 401)

    # -- juego --

    def test_flujo_completo_de_juego(self):
        token = self.usuario("ana@correo.com", recarga="5000,00")
        # Se juega en la sala Lara ($ 5 el cartón).
        _, c = self.pedir("/api/carton", {"sala": "sala-lara"}, token)
        self.assertEqual(c["precio"], 500)
        self.assertEqual(c["saldo"], 499_500)
        estado, b = self.pedir("/api/bola", {}, token)
        self.assertEqual(estado, 200)
        self.assertTrue(1 <= b["bola"] <= 75)
        estado, _ = self.pedir("/api/bingo", {"carton": c["carton"]}, token)
        self.assertEqual(estado, 400)  # sin línea completa, se rechaza

    def test_sin_saldo_no_se_compra_carton(self):
        token = self.usuario("ana@correo.com")
        estado, datos = self.pedir("/api/carton", {}, token)
        self.assertEqual(estado, 400)

    def test_comprar_varios_cartones_de_una_vez(self):
        token = self.usuario("ana@correo.com", recarga="5000,00")
        estado, r = self.pedir("/api/carton", {"sala": "sala-lara", "cantidad": 3}, token)
        self.assertEqual(estado, 200)
        self.assertEqual(r["cantidad"], 3)
        self.assertEqual(len(r["cartones"]), 3)
        # Tres cartones de $ 5: cobra $ 15 y el saldo baja en consecuencia.
        self.assertEqual(r["saldo"], 498_500)
        ids = {c["carton"] for c in r["cartones"]}
        self.assertEqual(len(ids), 3)  # cada uno con su id

    def test_la_cantidad_se_limita_a_diez(self):
        token = self.usuario("ana@correo.com", recarga="99999,00")
        _, r = self.pedir("/api/carton", {"sala": "sala-lara", "cantidad": 999}, token)
        self.assertEqual(r["cantidad"], 10)

    def test_cantidad_invalida_compra_uno(self):
        token = self.usuario("ana@correo.com", recarga="5000,00")
        _, r = self.pedir("/api/carton", {"sala": "sala-lara", "cantidad": "muchos"}, token)
        self.assertEqual(r["cantidad"], 1)

    def test_la_partida_es_publica(self):
        estado, datos = self.pedir("/api/partida")
        self.assertEqual(estado, 200)
        self.assertIn("bolas_sacadas", datos)

    def test_recarga_invalida(self):
        token = self.usuario("ana@correo.com")
        for malo in ("", "abc", "-5"):
            estado, _ = self.pedir("/api/recargar", {"correo": "ana@correo.com", "importe": malo},
                                   self.admin())
            self.assertEqual(estado, 400, f"'{malo}' debería rechazarse")

    def test_un_jugador_no_puede_ingresarse_saldo(self):
        """El agujero del dinero gratis: un jugador no puede recargarse solo."""
        token = self.usuario("ana@correo.com")
        estado, datos = self.pedir("/api/recargar", {"importe": "50000,00"}, token)
        self.assertEqual(estado, 403)
        _, s = self.pedir("/api/saldo", token=token)
        self.assertEqual(s["saldo"], 0, "el saldo no puede haber cambiado")

    # -- persistencia --

    def test_el_saldo_sobrevive_al_reinicio(self):
        token = self.usuario("ana@correo.com", recarga="250,00")
        # Cerramos el servidor y levantamos otro sobre la misma base de datos.
        self.servidor.shutdown(); self.servidor.server_close(); self.hilo.join(timeout=5)
        self.almacen.cerrar()

        self.almacen = Almacen(self.ruta)
        self.juego = Juego(almacen=self.almacen, correo_admin=ADMIN, clave_admin=CLAVE_ADMIN)
        self.servidor = crear_servidor(host="127.0.0.1", puerto=0, juego=self.juego)
        self.puerto = self.servidor.server_address[1]
        self.hilo = threading.Thread(target=self.servidor.serve_forever, daemon=True)
        self.hilo.start()

        _, d = self.pedir("/api/entrar", {"correo": "ana@correo.com", "clave": "miClaveSegura1"})
        _, s = self.pedir("/api/saldo", token=d["token"])
        self.assertEqual(s["saldo"], 25_000)

    # -- retiros --

    def test_flujo_de_retiro_completo(self):
        token = self.usuario("ana@correo.com", recarga="1000,00")
        _, r = self.pedir("/api/retiro",
                          {"importe": "500,00", "metodo": "paypal",
                           "detalles": "ana@correo.com"}, token)
        self.assertEqual(r["retiro"]["estado"], "pendiente")
        _, s = self.pedir("/api/saldo", token=token)
        self.assertEqual(s["saldo"], 50_000)   # se descontó al pedir

        # El administrador lo ve y lo paga.
        at = self.admin()
        _, pend = self.pedir("/api/admin/retiros?estado=pendiente", token=at)
        self.assertEqual(len(pend["retiros"]), 1)
        rid = pend["retiros"][0]["id"]
        estado, res = self.pedir("/api/admin/retiro", {"id": rid, "accion": "pagar"}, at)
        self.assertEqual(estado, 200)
        self.assertEqual(res["retiro"]["estado"], "pagado")

        # Pagar no devuelve el saldo.
        _, s = self.pedir("/api/saldo", token=token)
        self.assertEqual(s["saldo"], 50_000)

    def test_rechazar_retiro_devuelve_el_saldo(self):
        token = self.usuario("ana@correo.com", recarga="1000,00")
        _, r = self.pedir("/api/retiro", {"importe": "500,00", "metodo": "paypal",
                                          "detalles": "ana@correo.com"}, token)
        at = self.admin()
        self.pedir("/api/admin/retiro", {"id": r["retiro"]["id"], "accion": "rechazar", "nota": "mal"}, at)
        _, s = self.pedir("/api/saldo", token=token)
        self.assertEqual(s["saldo"], 100_000)

    def test_retiro_sin_saldo(self):
        token = self.usuario("ana@correo.com")
        estado, _ = self.pedir("/api/retiro", {"importe": "500,00", "metodo": "paypal",
                                               "detalles": "ana@correo.com"}, token)
        self.assertEqual(estado, 400)

    # -- recuperación de cuenta --

    def test_recuperacion_con_pregunta_secreta(self):
        from nucleo.usuarios import PREGUNTAS
        self.pedir("/api/registro", {"correo": "ana@correo.com", "clave": "miClaveSegura1",
                                     "pregunta": PREGUNTAS[0], "respuesta": "Firulais"})
        _, p = self.pedir("/api/recuperar/pregunta", {"correo": "ana@correo.com"})
        self.assertEqual(p["pregunta"], PREGUNTAS[0])
        estado, _ = self.pedir("/api/recuperar/pregunta/cambiar",
                               {"correo": "ana@correo.com", "respuesta": "firulais",
                                "clave": "ClaveNueva123"})
        self.assertEqual(estado, 200)
        estado, _ = self.pedir("/api/entrar", {"correo": "ana@correo.com", "clave": "ClaveNueva123"})
        self.assertEqual(estado, 200)

    def test_recuperacion_con_codigo(self):
        self.usuario("ana@correo.com")
        estado, res = self.pedir("/api/recuperar/codigo", {"correo": "ana@correo.com"})
        self.assertEqual(estado, 200)
        # Sin correo configurado, no se envía, pero tampoco se miente.
        self.assertFalse(res["enviado"])
        self.assertIn("Si ese correo", res["mensaje"])
        # El código sí se ha generado en la base: se puede usar.
        codigo = self.juego.almacen.codigo_pendiente("ana@correo.com")
        self.assertIsNotNone(codigo)

    def test_pedir_codigo_de_correo_inexistente_responde_igual(self):
        _, a = self.pedir("/api/recuperar/codigo", {"correo": "nadie@correo.com"})
        _, b = self.pedir("/api/recuperar/codigo", {"correo": "ana@correo.com"})
        self.assertEqual(a["mensaje"], b["mensaje"])
        self.assertEqual(a["enviado"], b["enviado"])

    def test_cambiar_la_clave_cierra_las_sesiones(self):
        token = self.usuario("ana@correo.com")
        self.pedir("/api/registro", {"correo": "ana@correo.com", "clave": "x"})  # ya existe
        # La sesión abierta funciona.
        self.assertEqual(self.pedir("/api/saldo", token=token)[0], 200)
        with self.juego.candado:
            self.juego.usuarios.restablecer_por_admin("ana@correo.com", "ClaveNueva123")
        # Y ahora queda cerrada.
        self.assertEqual(self.pedir("/api/saldo", token=token)[0], 401)

    def test_el_admin_restablece_la_clave_de_un_jugador(self):
        self.usuario("ana@correo.com")
        at = self.admin()
        estado, res = self.pedir("/api/admin/restablecer", {"correo": "ana@correo.com"}, at)
        self.assertEqual(estado, 200)
        self.assertTrue(res["clave"])
        # La clave temporal funciona.
        estado, _ = self.pedir("/api/entrar", {"correo": "ana@correo.com", "clave": res["clave"]})
        self.assertEqual(estado, 200)

    def test_solo_el_admin_restablece_claves(self):
        token = self.usuario("ana@correo.com")
        estado, _ = self.pedir("/api/admin/restablecer", {"correo": "ana@correo.com"}, token)
        self.assertEqual(estado, 403)

    # -- salas --

    def test_vienen_las_salas_de_la_casa(self):
        estado, r = self.pedir("/api/salas")
        self.assertEqual(estado, 200)
        self.assertEqual([s["nombre"] for s in r["salas"]],
                         ["Amazonas", "Mérida", "Apure", "Aragua", "Barinas",
                          "Táchira", "Bolívar", "Cojedes", "Falcón", "Guárico",
                          "Nueva Esparta", "Monagas", "Carabobo", "Esequibo", "Zulia",
                          "Ganar Dinero Desde Casa con BingoPiramide777",
                          "Sala de Eventos Lago de Maracaibo"])

    def test_la_sala_de_jugar_desde_casa_viene_configurada(self):
        _, r = self.pedir("/api/salas")
        sala = next(s for s in r["salas"] if s["id"] == "sala-ganar-desde-casa")
        self.assertEqual(sala["modo"], "carton_lleno")
        self.assertEqual(sala["max_cartones"], 6)
        self.assertEqual(sala["precio_texto"], "USDT 2,00")

    def test_no_se_pueden_comprar_mas_de_seis_cartones_en_la_sala_de_casa(self):
        """El tope por jugador es lo que impide acaparar el bote."""
        token = self.usuario("ana@correo.com", recarga="5000,00")
        # Seis cartones: entran.
        estado, r = self.pedir("/api/carton",
                               {"sala": "sala-ganar-desde-casa", "cantidad": 6}, token)
        self.assertEqual(estado, 200)
        self.assertEqual(r["cantidad"], 6)
        # El séptimo se rechaza y no cobra nada.
        estado, err = self.pedir("/api/carton", {"sala": "sala-ganar-desde-casa"}, token)
        self.assertEqual(estado, 400)
        self.assertIn("6 cartones", err["error"])
        # Se cobraron los seis cartones, ni uno más.
        _, saldo = self.pedir("/api/saldo", token=token)
        self.assertEqual(saldo["saldo"], 500_000 - 6 * 200)

    def test_pasarse_del_tope_no_deja_media_compra_hecha(self):
        """Si pide 5 y solo le caben 2, no se le cobra nada."""
        token = self.usuario("ana@correo.com", recarga="5000,00")
        self.pedir("/api/carton", {"sala": "sala-ganar-desde-casa", "cantidad": 4}, token)
        estado, err = self.pedir("/api/carton",
                                 {"sala": "sala-ganar-desde-casa", "cantidad": 4}, token)
        self.assertEqual(estado, 400)
        _, saldo = self.pedir("/api/saldo", token=token)
        self.assertEqual(saldo["saldo"], 500_000 - 4 * 200)

    def test_un_jugador_crea_su_sala(self):
        token = self.usuario("ana@correo.com")
        estado, r = self.pedir("/api/sala/crear", {
            "nombre": "La de Ana", "modo": "normal", "precio": "25,00", "publica": True}, token)
        self.assertEqual(estado, 200)
        self.assertEqual(r["sala"]["precio_texto"], "USDT 25,00")
        self.assertEqual(r["sala"]["dueno"], "ana@correo.com")
        self.assertIn("10%", r["mensaje"])

    def test_crear_sala_necesita_entrar(self):
        estado, _ = self.pedir("/api/sala/crear",
                               {"nombre": "X", "modo": "normal", "precio": "10,00"})
        self.assertEqual(estado, 401)

    def test_un_jugador_crea_una_sala_de_tres_puestos(self):
        token = self.usuario("ana@correo.com")
        estado, r = self.pedir("/api/sala/crear", {
            "nombre": "Tres premios", "modo": "normal", "precio": "10,00",
            "publica": True, "puestos": 3, "premios_pct": "50,15,5"}, token)
        self.assertEqual(estado, 200)
        self.assertEqual(r["sala"]["plazas"], 3)
        self.assertTrue(r["sala"]["reparte_varios_puestos"])
        self.assertEqual(r["sala"]["premios_pct"], [50, 15, 5])
        self.assertIn("1º, 2º y 3º", r["mensaje"])

    def test_una_sala_de_un_puesto_sigue_igual(self):
        token = self.usuario("ana@correo.com")
        estado, r = self.pedir("/api/sala/crear", {
            "nombre": "De siempre", "modo": "normal", "precio": "10,00", "puestos": 1}, token)
        self.assertEqual(estado, 200)
        self.assertEqual(r["sala"]["plazas"], 1)
        self.assertFalse(r["sala"]["reparte_varios_puestos"])

    def test_la_sala_aparece_en_la_lista_publica(self):
        token = self.usuario("ana@correo.com")
        self.pedir("/api/sala/crear",
                   {"nombre": "La de Ana", "modo": "normal", "precio": "10,00"}, token)
        _, r = self.pedir("/api/salas")
        self.assertIn("La de Ana", [s["nombre"] for s in r["salas"]])

    def test_la_sala_privada_no_sale_en_la_lista_pero_si_por_su_enlace(self):
        """El enlace de una sala privada es exclusivo: no se lista, pero entra."""
        token = self.usuario("ana@correo.com")
        _, r = self.pedir("/api/sala/crear",
                          {"nombre": "La de Ana", "modo": "normal",
                           "precio": "10,00", "publica": False}, token)
        sala_id = r["sala"]["id"]
        self.assertFalse(r["sala"]["publica"])
        # No aparece en el listado público...
        _, listado = self.pedir("/api/salas")
        self.assertNotIn(sala_id, [s["id"] for s in listado["salas"]])
        # ...pero quien tiene el enlace (el id) entra sin problema.
        estado, entra = self.pedir("/api/sala/entrar", {"sala": sala_id}, token)
        self.assertEqual(estado, 200)
        self.assertEqual(entra["partida"]["sala_nombre"], "La de Ana")

    def test_entrar_a_una_sala_incluye_el_tope_de_cartones(self):
        token = self.usuario("ana@correo.com")
        _, r = self.pedir("/api/sala/entrar", {"sala": "sala-ganar-desde-casa"}, token)
        self.assertEqual(r["partida"]["max_cartones"], 6)
        _, r2 = self.pedir("/api/sala/entrar", {"sala": "sala-zulia"}, token)
        self.assertEqual(r2["partida"]["max_cartones"], 0)

    def test_mis_salas_trae_las_ganancias(self):
        token = self.usuario("ana@correo.com")
        self.pedir("/api/sala/crear",
                   {"nombre": "La de Ana", "modo": "normal", "precio": "10,00"}, token)
        estado, r = self.pedir("/api/mis-salas", token=token)
        self.assertEqual(estado, 200)
        self.assertEqual(len(r["salas"]), 1)
        self.assertEqual(r["ganancias"]["anfitrion"], 0)
        self.assertEqual(r["ganancias"]["anfitrion_texto"], "USDT 0,00")

    def test_el_jugador_juega_en_la_sala_que_elige(self):
        token = self.usuario("ana@correo.com", recarga="5000,00")
        _, r = self.pedir("/api/carton", {"sala": "sala-zulia"}, token)
        self.assertEqual(r["precio"], 1_000)   # Zulia: $ 10

    def test_entrar_a_una_sala_da_su_modo_y_reparto(self):
        token = self.usuario("ana@correo.com")
        estado, r = self.pedir("/api/sala/entrar", {"sala": "sala-carabobo"}, token)
        self.assertEqual(estado, 200)
        self.assertEqual(r["partida"]["modo"], "carton_lleno")
        self.assertEqual(r["partida"]["sala_nombre"], "Carabobo")

    def test_solo_el_admin_ve_las_salas_del_panel(self):
        token = self.usuario("ana@correo.com")
        self.assertEqual(self.pedir("/api/admin/salas", token=token)[0], 403)
        at = self.admin()
        estado, r = self.pedir("/api/admin/salas", token=at)
        self.assertEqual(estado, 200)
        self.assertIn("economia", r)

    # -- sala de eventos --

    def test_la_sala_de_eventos_se_ve_sin_entrar(self):
        estado, r = self.pedir("/api/evento")
        self.assertEqual(estado, 200)
        self.assertEqual(r["nombre"], "Sala de Eventos Lago de Maracaibo")
        self.assertEqual(r["aforo"], 50)
        self.assertEqual([p["pct"] for p in r["premios"]], [60, 15, 5])

    def test_solo_el_admin_configura_el_evento(self):
        token = self.usuario("ana@correo.com")
        estado, _ = self.pedir("/api/admin/evento", {"precio": "100,00"}, token)
        self.assertEqual(estado, 403)

    def test_el_admin_configura_precio_aforo_y_premios(self):
        at = self.admin()
        estado, r = self.pedir("/api/admin/evento",
                               {"precio": "100,00", "aforo": 2, "premios_pct": "70,20,10"}, at)
        self.assertEqual(estado, 200)
        self.assertEqual(r["evento"]["precio_texto"], "USDT 100,00")
        self.assertEqual(r["evento"]["aforo"], 2)
        self.assertEqual([p["pct"] for p in r["evento"]["premios"]], [70, 20, 10])

    def test_el_admin_elige_un_solo_ganador_en_el_evento(self):
        at = self.admin()
        estado, r = self.pedir("/api/admin/evento", {"ganadores": 1}, at)
        self.assertEqual(estado, 200)
        self.assertEqual(r["evento"]["plazas"], 1)
        self.assertEqual([p["pct"] for p in r["evento"]["premios"]], [80])

    def test_el_admin_elige_dos_ganadores_en_el_evento(self):
        at = self.admin()
        estado, r = self.pedir("/api/admin/evento", {"ganadores": 2}, at)
        self.assertEqual(estado, 200)
        self.assertEqual(r["evento"]["plazas"], 2)
        self.assertEqual([p["pct"] for p in r["evento"]["premios"]], [60, 20])

    def test_el_admin_elige_tres_ganadores_en_el_evento(self):
        at = self.admin()
        self.pedir("/api/admin/evento", {"ganadores": 1}, at)
        estado, r = self.pedir("/api/admin/evento", {"ganadores": 3}, at)
        self.assertEqual(estado, 200)
        self.assertEqual(r["evento"]["plazas"], 3)
        self.assertEqual([p["pct"] for p in r["evento"]["premios"]], [60, 15, 5])

    def test_el_evento_admite_entre_uno_y_tres_ganadores(self):
        at = self.admin()
        estado, r = self.pedir("/api/admin/evento", {"ganadores": 4}, at)
        self.assertEqual(estado, 400)
        self.assertIn("1 y 3", r["error"])

    def test_los_premios_del_evento_se_reparten_por_porcentaje(self):
        at = self.admin()
        self.pedir("/api/admin/evento",
                   {"precio": "100,00", "aforo": 50, "premios_pct": "60,15,5"}, at)
        tokens = [self.usuario(f"j{i}@correo.com", recarga="1000,00") for i in range(3)]
        for t in tokens:
            self.pedir("/api/carton", {"sala": "sala-evento-lago"}, t)
        estado, r = self.pedir("/api/evento")
        # 3 cartones x Bs 100 = Bs 300 de bote.
        self.assertEqual(r["bote"], 30_000)
        self.assertEqual([p["premio"] for p in r["premios"]], [18_000, 4_500, 1_500])

    def test_el_aforo_del_evento_limita_los_jugadores(self):
        at = self.admin()
        self.pedir("/api/admin/evento", {"aforo": 2}, at)
        t1 = self.usuario("j1@correo.com", recarga="1000,00")
        t2 = self.usuario("j2@correo.com", recarga="1000,00")
        t3 = self.usuario("j3@correo.com", recarga="1000,00")
        self.assertEqual(self.pedir("/api/carton", {"sala": "sala-evento-lago"}, t1)[0], 200)
        self.assertEqual(self.pedir("/api/carton", {"sala": "sala-evento-lago"}, t2)[0], 200)
        # El tercero no cabe: el aforo es de 2 jugadores.
        estado, datos = self.pedir("/api/carton", {"sala": "sala-evento-lago"}, t3)
        self.assertEqual(estado, 400)
        self.assertIn("llena", datos["error"].lower())

    def test_quien_ya_esta_dentro_puede_comprar_mas_cartones(self):
        at = self.admin()
        self.pedir("/api/admin/evento", {"aforo": 1}, at)
        t1 = self.usuario("j1@correo.com", recarga="1000,00")
        self.assertEqual(self.pedir("/api/carton", {"sala": "sala-evento-lago"}, t1)[0], 200)
        self.assertEqual(self.pedir("/api/carton", {"sala": "sala-evento-lago"}, t1)[0], 200)

    # -- la administración coloca jugadores y cartas en el evento --

    def test_el_admin_coloca_un_jugador_con_cartas_en_el_evento(self):
        at = self.admin()
        estado, r = self.pedir("/api/admin/sala/jugador",
                               {"sala": "sala-evento-lago", "correo": "nuevo@correo.com",
                                "nombre": "Nuevo", "cartones": 2}, at)
        self.assertEqual(estado, 200)
        self.assertTrue(r["creado"])
        self.assertEqual(r["cantidad"], 2)
        self.assertTrue(r["clave_temporal"])
        # Se ve en la sala, como cualquier jugador.
        _, v = self.pedir("/api/admin/sala?sala=sala-evento-lago", token=at)
        self.assertEqual([j["correo"] for j in v["jugadores"]], ["nuevo@correo.com"])
        self.assertEqual(v["jugadores"][0]["cartones"], 2)

    def test_colocar_jugador_a_mano_sin_cobrar_no_toca_el_saldo(self):
        at = self.admin()
        _, r = self.pedir("/api/admin/sala/jugador",
                          {"sala": "sala-evento-lago", "correo": "regalo@correo.com",
                           "cartones": 3, "cobrar": False}, at)
        self.assertEqual(r["cobrado"], 0)
        self.assertEqual(r["saldo"], 0)

    def test_colocar_jugador_cobrando_descuenta_del_saldo(self):
        at = self.admin()
        self.usuario("paga@correo.com")
        self.pedir("/api/admin/ajuste",
                   {"correo": "paga@correo.com", "importe": "50,00", "signo": "sumar"}, at)
        estado, r = self.pedir("/api/admin/sala/jugador",
                               {"sala": "sala-evento-lago", "correo": "paga@correo.com",
                                "cartones": 2, "cobrar": True}, at)
        self.assertEqual(estado, 200)
        # 2 cartones a Bs 2,00 (precio por defecto del evento) = Bs 4,00.
        self.assertEqual(r["cobrado"], 400)
        self.assertEqual(r["saldo"], 5000 - 400)

    def test_solo_el_admin_coloca_jugadores(self):
        token = self.usuario("ana@correo.com")
        estado, _ = self.pedir("/api/admin/sala/jugador",
                               {"sala": "sala-evento-lago", "correo": "x@correo.com"}, token)
        self.assertEqual(estado, 403)

    def test_el_admin_quita_un_jugador_y_le_devuelve_el_dinero(self):
        at = self.admin()
        self.usuario("fuera@correo.com")
        self.pedir("/api/admin/ajuste",
                   {"correo": "fuera@correo.com", "importe": "20,00", "signo": "sumar"}, at)
        self.pedir("/api/admin/sala/jugador",
                   {"sala": "sala-evento-lago", "correo": "fuera@correo.com",
                    "cartones": 2, "cobrar": True}, at)
        estado, r = self.pedir("/api/admin/sala/quitar-jugador",
                               {"sala": "sala-evento-lago", "correo": "fuera@correo.com"}, at)
        self.assertEqual(estado, 200)
        self.assertEqual(r["quitados"], 2)
        self.assertEqual(r["devuelto"], 400)
        _, v = self.pedir("/api/admin/sala?sala=sala-evento-lago", token=at)
        self.assertEqual(v["jugadores"], [])

    def test_el_admin_quita_una_sola_carta(self):
        at = self.admin()
        _, r = self.pedir("/api/admin/sala/jugador",
                          {"sala": "sala-evento-lago", "correo": "parcial@correo.com",
                           "cartones": 3}, at)
        carton = r["cartones"][0]
        estado, q = self.pedir("/api/admin/sala/quitar-carton",
                               {"sala": "sala-evento-lago", "correo": "parcial@correo.com",
                                "carton": carton}, at)
        self.assertEqual(estado, 200)
        _, v = self.pedir("/api/admin/sala?sala=sala-evento-lago", token=at)
        self.assertEqual(v["jugadores"][0]["cartones"], 2)

    def test_colocar_jugador_respeta_el_aforo(self):
        at = self.admin()
        self.pedir("/api/admin/evento", {"aforo": 1}, at)
        self.pedir("/api/admin/sala/jugador",
                   {"sala": "sala-evento-lago", "correo": "uno@correo.com"}, at)
        estado, r = self.pedir("/api/admin/sala/jugador",
                               {"sala": "sala-evento-lago", "correo": "dos@correo.com"}, at)
        self.assertEqual(estado, 400)
        self.assertIn("llena", r["error"].lower())

    def test_el_admin_fija_fecha_y_hora_del_evento(self):
        at = self.admin()
        estado, r = self.pedir("/api/admin/evento",
                               {"fecha_partida": "2026-12-31", "hora_partida": "20:00"}, at)
        self.assertEqual(estado, 200)
        self.assertEqual(r["evento"]["fecha_partida"], "2026-12-31")
        self.assertEqual(r["evento"]["hora_partida"], "20:00")

    def test_la_partida_muestra_fecha_y_hora_de_la_sala(self):
        at = self.admin()
        self.pedir("/api/admin/evento",
                   {"fecha_partida": "2026-12-31", "hora_partida": "20:00"}, at)
        token = self.usuario("ana@correo.com", recarga="1000,00")
        self.pedir("/api/carton", {"sala": "sala-evento-lago"}, token)
        _, p = self.pedir("/api/partida")
        self.assertEqual(p["fecha_partida"], "2026-12-31")
        self.assertEqual(p["hora_partida"], "20:00")

    def test_cambiar_los_ganadores_con_cartones_vendidos_actualiza_la_partida(self):
        """El torneo debe repartir entre los ganadores que diga el panel ahora.

        Si ya hay cartones vendidos no se puede tirar la partida (el precio y el
        patrón no cambian), pero los puestos premiados sí se sincronizan.
        """
        at = self.admin()
        self.pedir("/api/admin/sala/jugador",
                   {"sala": "sala-evento-lago", "correo": "juan@correo.com", "cartones": 1}, at)
        estado, r = self.pedir("/api/admin/evento", {"ganadores": 1}, at)
        self.assertEqual(estado, 200)
        self.assertEqual(r["evento"]["plazas"], 1)
        self.assertEqual([p["pct"] for p in r["evento"]["premios"]], [80])
        # Y la partida que ven los jugadores reparte un solo puesto.
        _, p = self.pedir("/api/partida")
        self.assertEqual(p["plazas"], 1)

    # -- ver una sala por dentro (solo admin) --

    def test_solo_el_admin_ve_el_interior_de_una_sala(self):
        token = self.usuario("ana@correo.com")
        estado, _ = self.pedir("/api/admin/sala?sala=sala-zulia", token=token)
        self.assertEqual(estado, 403)

    def test_el_admin_ve_los_jugadores_de_una_sala(self):
        token = self.usuario("ana@correo.com", recarga="5000,00")
        self.pedir("/api/carton", {"sala": "sala-zulia"}, token)
        at = self.admin()
        estado, r = self.pedir("/api/admin/sala?sala=sala-zulia", token=at)
        self.assertEqual(estado, 200)
        self.assertEqual(r["sala"]["nombre"], "Zulia")
        self.assertEqual([j["correo"] for j in r["jugadores"]], ["ana@correo.com"])
        self.assertEqual(r["jugadores"][0]["cartones"], 1)

    def test_la_vista_de_sala_trae_los_cartones_con_sus_marcas(self):
        token = self.usuario("ana@correo.com", recarga="5000,00")
        self.pedir("/api/carton", {"sala": "sala-zulia"}, token)
        at = self.admin()
        _, r = self.pedir("/api/admin/sala?sala=sala-zulia", token=at)
        carton = r["jugadores"][0]["detalle"][0]
        self.assertEqual(len(carton["numeros"]), 5)
        # El centro (2-2) siempre va marcado: es el comodín del cartón.
        self.assertIn("2-2", carton["marcados"])

    def test_la_vista_de_sala_sin_partida_no_revienta(self):
        at = self.admin()
        estado, r = self.pedir("/api/admin/sala?sala=sala-miranda", token=at)
        self.assertEqual(estado, 200)
        self.assertEqual(r["jugadores"], [])

    def test_la_vista_de_sala_pide_el_nombre_de_la_sala(self):
        at = self.admin()
        estado, _ = self.pedir("/api/admin/sala", token=at)
        self.assertEqual(estado, 400)

    def test_la_vista_de_una_sala_inexistente_da_error(self):
        at = self.admin()
        estado, _ = self.pedir("/api/admin/sala?sala=sala-fantasma", token=at)
        self.assertEqual(estado, 400)

    def test_ir_y_volver_entre_salas_no_rompe_la_partida(self):
        """Cambiar de sala y volver no debe intentar reabrir una partida viva.

        Rehidratarla desde la base cuando el objeto sigue en memoria lanzaba
        "La partida X ya existe" y dejaba la mesa sin cargar.
        """
        token = self.usuario("ana@correo.com", recarga="5000,00")
        self.pedir("/api/carton", {"sala": "sala-zulia"}, token)
        self.pedir("/api/carton", {"sala": "sala-lara"}, token)
        self.pedir("/api/carton", {"sala": "sala-zulia"}, token)
        estado, r = self.pedir("/api/partida")
        self.assertEqual(estado, 200)
        self.assertEqual(r["sala"], "sala-zulia")
        self.assertEqual(r["jugadores"], 1)

    def test_el_admin_cierra_una_sala_de_jugador(self):
        token = self.usuario("ana@correo.com")
        _, s = self.pedir("/api/sala/crear",
                          {"nombre": "La de Ana", "modo": "normal", "precio": "10,00"}, token)
        at = self.admin()
        self.assertEqual(self.pedir("/api/sala/cerrar", {"sala": s["sala"]["id"]}, at)[0], 200)
        _, r = self.pedir("/api/admin/salas", token=at)
        cerrada = [x for x in r["salas"] if x["id"] == s["sala"]["id"]][0]
        self.assertFalse(cerrada["activa"])

    # -- depósitos y Glenis --

    def test_el_jugador_declara_un_deposito(self):
        token = self.usuario("ana@correo.com")
        estado, r = self.pedir("/api/deposito", {
            "importe": "150,00", "referencia": "123456789", "banco": "",
            "dia": time.strftime("%Y-%m-%d"), "metodo": "paypal"}, token)
        self.assertEqual(estado, 200)
        self.assertEqual(r["deposito"]["estado"], "pendiente")
        # Y todavía no hay dinero.
        self.assertEqual(self.pedir("/api/saldo", token=token)[1]["saldo"], 0)

    def test_declarar_deposito_necesita_entrar(self):
        estado, _ = self.pedir("/api/deposito", {"importe": "100,00", "referencia": "123456",
                                                 "banco": "",
                                                 "dia": time.strftime("%Y-%m-%d")})
        self.assertEqual(estado, 401)

    def test_la_misma_referencia_se_rechaza(self):
        token = self.usuario("ana@correo.com")
        hoy = time.strftime("%Y-%m-%d")
        base = {"importe": "100,00", "referencia": "555555", "banco": "", "dia": hoy}
        self.assertEqual(self.pedir("/api/deposito", base, token)[0], 200)
        self.assertEqual(self.pedir("/api/deposito", base, token)[0], 400)

    def test_el_admin_acredita_el_deposito(self):
        token = self.usuario("ana@correo.com")
        _, r = self.pedir("/api/deposito", {"importe": "150,00", "referencia": "999888",
                                            "banco": "",
                                            "dia": time.strftime("%Y-%m-%d")}, token)
        at = self.admin()
        estado, res = self.pedir("/api/admin/deposito",
                                 {"id": r["deposito"]["id"], "accion": "acreditar"}, at)
        self.assertEqual(estado, 200)
        self.assertEqual(res["deposito"]["estado"], "acreditado")
        # De $ 150 la administración retiene su 20 %: entran $ 120 al saldo.
        self.assertEqual(res["deposito"]["comision"], 3_000)
        self.assertEqual(self.pedir("/api/saldo", token=token)[1]["saldo"], 12_000)

    def test_solo_el_admin_acredita(self):
        token = self.usuario("ana@correo.com")
        _, r = self.pedir("/api/deposito", {"importe": "100,00", "referencia": "777777",
                                            "banco": "",
                                            "dia": time.strftime("%Y-%m-%d")}, token)
        estado, _ = self.pedir("/api/admin/deposito",
                               {"id": r["deposito"]["id"], "accion": "acreditar"}, token)
        self.assertEqual(estado, 403)
        self.assertEqual(self.pedir("/api/saldo", token=token)[1]["saldo"], 0)

    def test_el_jugador_ve_sus_depositos(self):
        token = self.usuario("ana@correo.com")
        self.pedir("/api/deposito", {"importe": "100,00", "referencia": "444444",
                                     "banco": "", "dia": time.strftime("%Y-%m-%d")}, token)
        estado, r = self.pedir("/api/depositos", token=token)
        self.assertEqual(estado, 200)
        self.assertEqual(len(r["depositos"]), 1)

    def test_glenis_solo_para_admin(self):
        token = self.usuario("ana@correo.com")
        self.assertEqual(self.pedir("/api/admin/glenis", token=token)[0], 403)
        self.assertEqual(self.pedir("/api/admin/glenis",
                                    {"mensaje": "hola"}, token)[0], 403)

    def test_glenis_avisa_si_no_tiene_clave(self):
        """Sin clave configurada, el panel lo dice en vez de aparentar que funciona."""
        at = self.admin()
        estado, r = self.pedir("/api/admin/glenis", token=at)   # GET
        self.assertEqual(estado, 200)
        self.assertFalse(r["configurada"])

    def test_glenis_no_inventa_si_no_hay_clave(self):
        at = self.admin()
        estado, r = self.pedir("/api/admin/glenis", {"mensaje": "¿cuántos jugadores?"}, at)
        self.assertEqual(estado, 400)
        self.assertIn("clave", r["error"].lower())

    def test_el_resumen_cuenta_los_depositos(self):
        token = self.usuario("ana@correo.com")
        self.pedir("/api/deposito", {"importe": "100,00", "referencia": "333333",
                                     "banco": "", "dia": time.strftime("%Y-%m-%d")}, token)
        at = self.admin()
        _, r = self.pedir("/api/admin/resumen", token=at)
        self.assertEqual(r["depositos_pendientes"], 1)
        self.assertEqual(r["depositos_pendiente_centimos"], 10_000)

    # -- administración --

    def test_solo_el_admin_entra_al_panel(self):
        token = self.usuario("ana@correo.com")
        for ruta in ("/api/admin/resumen", "/api/admin/jugadores", "/api/admin/retiros",
                     "/api/admin/movimientos", "/api/admin/partidas"):
            estado, _ = self.pedir(ruta, token=token)
            self.assertEqual(estado, 403, f"{ruta} debería estar prohibida")

    def test_sin_token_no_entra_al_panel(self):
        estado, _ = self.pedir("/api/admin/resumen")
        self.assertEqual(estado, 403)

    def test_el_admin_ve_el_resumen(self):
        self.usuario("ana@correo.com", recarga="100,00")
        _, r = self.pedir("/api/admin/resumen", token=self.admin())
        self.assertGreaterEqual(r["jugadores"], 1)
        self.assertGreaterEqual(r["total_en_cuentas"], 10_000)

    def test_el_admin_ajusta_saldo(self):
        self.usuario("ana@correo.com")
        at = self.admin()
        self.pedir("/api/admin/ajuste", {"correo": "ana@correo.com", "importe": "50,00", "signo": "sumar"}, at)
        _, j = self.pedir("/api/admin/jugadores", token=at)
        ana = [x for x in j["jugadores"] if x["correo"] == "ana@correo.com"][0]
        self.assertEqual(ana["saldo"], 5_000)

    def test_el_admin_desactiva_a_un_jugador(self):
        self.usuario("ana@correo.com")
        at = self.admin()
        self.pedir("/api/admin/usuario", {"correo": "ana@correo.com", "activo": False}, at)
        estado, _ = self.pedir("/api/entrar", {"correo": "ana@correo.com", "clave": "miClaveSegura1"})
        self.assertEqual(estado, 401)

    def test_el_admin_no_se_desactiva_a_si_mismo(self):
        at = self.admin()
        estado, _ = self.pedir("/api/admin/usuario", {"correo": ADMIN, "activo": False}, at)
        self.assertEqual(estado, 400)

    # -- a dónde manda el jugador el dinero --

    def test_config_trae_los_metodos_para_pagar(self):
        estado, r = self.pedir("/api/config")
        self.assertEqual(estado, 200)
        # Solo PayPal y USDT, y con la cuenta de la casa a la vista.
        self.assertEqual([m["id"] for m in r["metodos_pago"]], ["paypal", "cripto"])
        paypal = next(m for m in r["metodos_pago"] if m["id"] == "paypal")
        self.assertTrue(paypal["platformAccount"])
        valores = {d["value"] for d in paypal["platformAccount"]}
        self.assertIn("taktak.messenger@gmail.com", valores)

    def test_el_jugador_tambien_ve_los_metodos(self):
        token = self.usuario("ana@correo.com")
        estado, r = self.pedir("/api/config", token=token)
        self.assertEqual(estado, 200)
        self.assertEqual([m["id"] for m in r["metodos_pago"]], ["paypal", "cripto"])

    # -- multi-país --

    def test_el_catalogo_de_paises_se_ve_sin_entrar(self):
        estado, r = self.pedir("/api/paises")
        self.assertEqual(estado, 200)
        codigos = [p["code"] for p in r["paises"]]
        self.assertGreaterEqual(len(codigos), 200)
        for esperado in ("VE", "CO", "CL", "US", "JP"):
            self.assertIn(esperado, codigos)
        # Dos métodos, iguales para todos: PayPal y cripto (USDT).
        self.assertEqual(len(r["metodos_pago"]), 2)

    def test_config_trae_los_metodos_del_pais_y_las_cuentas_admin(self):
        estado, r = self.pedir("/api/config")
        self.assertEqual(estado, 200)
        # Los métodos son los mismos en todos los países.
        self.assertEqual([m["id"] for m in r["metodos_pago"]], ["paypal", "cripto"])
        # La cuenta de administración es una sola para todo el mundo.
        self.assertEqual(len(r["cuentas_admin"]), 1)

    def test_config_trae_el_pais_y_la_moneda(self):
        estado, r = self.pedir("/api/config")
        self.assertEqual(estado, 200)
        self.assertEqual(r["pais"], "VE")
        self.assertEqual(r["moneda"], "USD")
        self.assertEqual(r["simbolo"], "USDT")
        self.assertEqual(r["metodo_pago"]["id"], "paypal")

    def test_la_cabecera_de_pais_cambia_la_moneda(self):
        estado, r = self.pedir("/api/config", cabeceras_extra={"X-Pais": "CO"})
        self.assertEqual(estado, 200)
        self.assertEqual(r["pais"], "CO")
        # El país cambia el idioma, pero el dinero es siempre el dólar.
        self.assertEqual(r["moneda"], "USD")
        self.assertEqual(r["simbolo"], "USDT")
        self.assertEqual(r["metodo_pago"]["id"], "paypal")

    def test_el_idioma_detecta_el_pais(self):
        estado, r = self.pedir("/api/config", cabeceras_extra={"Accept-Language": "es-CO,es"})
        self.assertEqual(estado, 200)
        self.assertEqual(r["pais"], "CO")

    def test_la_ip_detecta_el_pais(self):
        from unittest.mock import patch

        with patch("nucleo.geo.geolocalizar", return_value={
                "pais": "BR", "region": "São Paulo", "ciudad": "São Paulo",
                "zona": "America/Sao_Paulo"}):
            estado, r = self.pedir("/api/config",
                                   cabeceras_extra={"X-Forwarded-For": "8.8.8.8"})
        self.assertEqual(estado, 200)
        self.assertEqual(r["pais"], "BR")

    def test_la_ip_detecta_el_idioma_si_el_navegador_no_ayuda(self):
        from unittest.mock import patch

        with patch("nucleo.geo.geolocalizar", return_value={
                "pais": "BR", "region": "São Paulo", "ciudad": "São Paulo",
                "zona": "America/Sao_Paulo"}):
            estado, r = self.pedir("/api/idiomas", cabeceras_extra={
                "X-Forwarded-For": "8.8.8.8", "Accept-Language": "th-TH"})
        self.assertEqual(estado, 200)
        self.assertEqual(r["idioma_actual"], "pt")

    def test_api_geo_devuelve_region_e_idioma(self):
        from unittest.mock import patch

        with patch("nucleo.geo.geolocalizar", return_value={
                "pais": "JP", "region": "Tokyo", "ciudad": "Tokyo",
                "zona": "Asia/Tokyo"}):
            estado, r = self.pedir("/api/geo",
                                   cabeceras_extra={"X-Forwarded-For": "8.8.8.8"})
        self.assertEqual(estado, 200)
        self.assertEqual(r["pais"], "JP")
        self.assertEqual(r["region"], "Tokyo")
        self.assertEqual(r["idioma"], "ja")

    def test_un_pais_desconocido_cae_en_venezuela(self):
        estado, r = self.pedir("/api/config", cabeceras_extra={"X-Pais": "ZZ"})
        self.assertEqual(estado, 200)
        self.assertEqual(r["pais"], "VE")

    def test_los_importes_se_muestran_en_la_moneda_del_pais(self):
        estado, r = self.pedir("/api/config", cabeceras_extra={"X-Pais": "US"})
        self.assertEqual(estado, 200)
        self.assertTrue(r["deposito_minimo_texto"].startswith("USDT"))

    def test_el_deposito_guarda_el_pais(self):
        token = self.usuario("ana@correo.com")
        estado, r = self.pedir("/api/deposito", {
            "importe": "100,00", "referencia": "123456", "banco": "",
            "dia": time.strftime("%Y-%m-%d"), "metodo": "cripto", "pais": "US"}, token)
        self.assertEqual(estado, 200, r)
        self.assertEqual(r["deposito"]["pais"], "US")

    # -- la administración cambia los precios de las salas --

    def test_el_admin_cambia_el_precio_de_una_sala(self):
        at = self.admin()
        estado, r = self.pedir("/api/admin/sala/editar",
                               {"sala": "sala-zulia", "precio": "3000,00"}, at)
        self.assertEqual(estado, 200)
        self.assertEqual(r["sala"]["precio_texto"], "USDT 3.000,00")
        _, salas = self.pedir("/api/salas")
        zulia = [s for s in salas["salas"] if s["id"] == "sala-zulia"][0]
        self.assertEqual(zulia["precio_texto"], "USDT 3.000,00")

    def test_el_precio_nuevo_lo_paga_el_jugador(self):
        at = self.admin()
        self.pedir("/api/admin/sala/editar", {"sala": "sala-tachira", "precio": "250,00"}, at)
        token = self.usuario("ana@correo.com", recarga="1000,00")
        _, r = self.pedir("/api/carton", {"sala": "sala-tachira"}, token)
        self.assertEqual(r["precio"], 25_000)
        self.assertEqual(r["saldo"], 75_000)

    def test_el_admin_renombra_una_sala(self):
        at = self.admin()
        estado, r = self.pedir("/api/admin/sala/editar",
                               {"sala": "sala-miranda", "nombre": "Mérida"}, at)
        self.assertEqual(estado, 200)
        self.assertEqual(r["sala"]["nombre"], "Mérida")

    def test_solo_el_admin_cambia_los_precios(self):
        token = self.usuario("ana@correo.com")
        estado, _ = self.pedir("/api/admin/sala/editar",
                               {"sala": "sala-zulia", "precio": "1,00"}, token)
        self.assertEqual(estado, 403)
        _, salas = self.pedir("/api/salas")
        zulia = [s for s in salas["salas"] if s["id"] == "sala-zulia"][0]
        self.assertEqual(zulia["precio_texto"], "USDT 10,00", "el precio no debió cambiar")

    def test_un_precio_desmedido_se_rechaza(self):
        at = self.admin()
        estado, r = self.pedir("/api/admin/sala/editar",
                               {"sala": "sala-zulia", "precio": "999999,00"}, at)
        self.assertEqual(estado, 400)
        self.assertIn("costar", r["error"])

    def test_no_se_cambia_una_sala_de_jugador_desde_el_panel(self):
        token = self.usuario("ana@correo.com")
        _, s = self.pedir("/api/sala/crear",
                          {"nombre": "La de Ana", "modo": "normal", "precio": "10,00"}, token)
        at = self.admin()
        estado, r = self.pedir("/api/admin/sala/editar",
                               {"sala": s["sala"]["id"], "precio": "20,00"}, at)
        self.assertEqual(estado, 400)
        self.assertIn("jugador", r["error"])

    # -- sala de trabajo (la de la casa con anfitrión) --

    def test_la_sala_de_trabajo_es_la_de_ganar_desde_casa(self):
        jugador = self.usuario("ana@correo.com")
        _, r = self.pedir("/api/salas", token=jugador)
        sala = next(s for s in r["salas"] if s["id"] == "sala-ganar-desde-casa")
        self.assertTrue(sala["es_trabajo"])
        self.assertEqual(sala["comision_anfitrion"], 15)
        self.assertEqual(sala["premio_pct"], 80)

    def test_una_sala_de_jugador_reparte_70_10_20(self):
        token = self.usuario("ana@correo.com")
        _, r = self.pedir("/api/sala/crear",
                          {"nombre": "Normal", "modo": "normal", "precio": "10,00"}, token)
        self.assertFalse(r["sala"]["es_trabajo"])
        self.assertEqual(r["sala"]["comision_anfitrion"], 10)
        self.assertEqual(r["sala"]["premio_pct"], 70)

    def test_el_anfitrion_de_la_casa_pone_el_juego_y_el_precio(self):
        at = self.admin()
        estado, r = self.pedir("/api/sala/trabajo",
                               {"sala": "sala-ganar-desde-casa", "precio": "25,00",
                                "tipo_juego": "diagonal"}, at)
        self.assertEqual(estado, 200)
        self.assertEqual(r["sala"]["precio_texto"], "USDT 25,00")
        self.assertEqual(r["sala"]["tipo_juego"], "diagonal")

    def test_el_precio_nuevo_de_trabajo_lo_paga_el_jugador(self):
        at = self.admin()
        self.pedir("/api/sala/trabajo",
                   {"sala": "sala-ganar-desde-casa", "precio": "25,00"}, at)
        jugador = self.usuario("luis@correo.com", recarga="100,00")
        _, c = self.pedir("/api/carton", {"sala": "sala-ganar-desde-casa"}, jugador)
        self.assertEqual(c["precio"], 2_500)
        self.assertEqual(c["saldo"], 7_500)

    def test_solo_el_anfitrion_toca_la_sala_de_trabajo(self):
        otro = self.usuario("luis@correo.com")
        estado, _ = self.pedir("/api/sala/trabajo",
                               {"sala": "sala-ganar-desde-casa", "precio": "25,00"}, otro)
        self.assertEqual(estado, 400)

    def test_al_entrar_a_la_sala_de_trabajo_el_anfitrion_se_reconoce(self):
        at = self.admin()
        _, r = self.pedir("/api/sala/entrar", {"sala": "sala-ganar-desde-casa"}, at)
        self.assertTrue(r["partida"]["es_trabajo"])
        self.assertTrue(r["partida"]["soy_dueno"])
        self.assertEqual(r["partida"]["reparto"]["comision_pct"], 15)

    def test_la_sala_de_trabajo_reparte_80_15_5(self):
        at = self.admin()
        jugador = self.usuario("luis@correo.com", recarga="100,00")
        self.pedir("/api/carton", {"sala": "sala-ganar-desde-casa"}, jugador)
        _, r = self.pedir("/api/sala/entrar", {"sala": "sala-ganar-desde-casa"}, at)
        reparto = r["partida"]["reparto"]
        self.assertEqual(reparto["bote"], 2_00)
        self.assertEqual(reparto["premio"], 1_60)
        self.assertEqual(reparto["anfitrion"], 30)
        self.assertEqual(reparto["app"], 10)

    # -- referidos: cartas gratis, sin dinero --

    def _nuevo(self, correo, recarga=None, codigo_amigo=""):
        datos = {"correo": correo, "clave": "miClaveSegura1"}
        if codigo_amigo:
            datos["codigo_amigo"] = codigo_amigo
        self.pedir("/api/registro", datos)
        _, d = self.pedir("/api/entrar", {"correo": correo, "clave": "miClaveSegura1"})
        token = d["token"]
        if recarga:
            self.pedir("/api/recargar", {"correo": correo, "importe": recarga}, self.admin())
        return token

    def _pareja(self, padrino="padrino@correo.com", ahijado="ahijado@correo.com"):
        token_padrino = self._nuevo(padrino)
        _, r = self.pedir("/api/referidos", token=token_padrino)
        token_ahijado = self._nuevo(ahijado, recarga="5000,00", codigo_amigo=r["codigo"])
        return token_padrino, token_ahijado

    def test_el_invitado_que_juega_pagando_regala_una_carta_al_padrino(self):
        padrino, ahijado = self._pareja()
        _, c = self.pedir("/api/carton", {"sala": "sala-nueva-esparta"}, ahijado)

        partida = self.juego._partida_de_sala("sala-nueva-esparta")
        self.assertIn("padrino@correo.com", partida.jugadores())
        cartones = partida.cartones_de("padrino@correo.com")
        self.assertEqual(len(cartones), 1, "el padrino no recibió su carta gratis")
        self.assertIn(cartones[0], partida.gratis)
        self.assertIn(c["carton"], partida.cartones, "no es la misma partida del invitado")

        # El incentivo no es dinero: nadie cobró ni tocó la billetera cripto.
        self.assertEqual(self.juego.monedero.saldo("padrino@correo.com"), 0)
        self.assertIsNone(self.juego.billeteras.de("padrino@correo.com"))
        # Y la carta gratis no infla el bote: solo cuenta el cartón pagado.
        self.assertEqual(self.juego.mesa.sala.bote(partida.id), partida.precio_carton)

        _, rr = self.pedir("/api/referidos", token=padrino)
        self.assertEqual(rr["cartones_gratis"], 1)
        self.assertEqual(rr["detalle"][0]["invitado"], "ahijado@correo.com")

    def test_una_sola_carta_gratis_por_invitado(self):
        _, ahijado = self._pareja()
        self.pedir("/api/carton", {"sala": "sala-nueva-esparta"}, ahijado)
        self.pedir("/api/carton", {"sala": "sala-nueva-esparta"}, ahijado)
        self.assertEqual(self.almacen.total_cartones_referido("padrino@correo.com"), 1)

    def test_el_invitado_que_no_juega_no_regala_carta(self):
        padrino, _ = self._pareja()
        _, rr = self.pedir("/api/referidos", token=padrino)
        self.assertEqual(rr["invitados"], 1)
        self.assertEqual(rr["cartones_gratis"], 0)

    def test_el_invitado_sin_verificar_no_regala_carta(self):
        _, ahijado = self._pareja()
        self.almacen.marcar_verificado("ahijado@correo.com", False)
        self.pedir("/api/carton", {"sala": "sala-nueva-esparta"}, ahijado)
        self.assertEqual(self.almacen.total_cartones_referido("padrino@correo.com"), 0)

    def test_el_tope_diario_de_cartas_gratis(self):
        from unittest.mock import patch
        with patch.dict(os.environ, {"BINGO_REFERIDO_MAX_DIA": "1"}):
            padrino, ahijado1 = self._pareja("tope@correo.com", "tope1@correo.com")
            _, r = self.pedir("/api/referidos", token=padrino)
            ahijado2 = self._nuevo("tope2@correo.com", recarga="5000,00",
                                   codigo_amigo=r["codigo"])
            self.pedir("/api/carton", {"sala": "sala-nueva-esparta"}, ahijado1)
            self.pedir("/api/carton", {"sala": "sala-nueva-esparta"}, ahijado2)
            self.assertEqual(self.almacen.total_cartones_referido("tope@correo.com"), 1)

    def test_el_padrino_sin_jugar_no_cobra_hasta_jugar(self):
        from unittest.mock import patch
        with patch.dict(os.environ, {"BINGO_REFERIDO_EXIGE_PADRINO_ACTIVO": "1"}):
            padrino, ahijado = self._pareja("nuevo@correo.com", "hijo@correo.com")
            self.pedir("/api/carton", {"sala": "sala-nueva-esparta"}, ahijado)
            self.assertEqual(self.almacen.total_cartones_referido("nuevo@correo.com"), 0)
            # El padrino juega una vez; a partir de ahí sí cobra la carta.
            self.pedir("/api/recargar", {"correo": "nuevo@correo.com",
                                         "importe": "5000,00"}, self.admin())
            self.pedir("/api/carton", {"sala": "sala-amazonas"}, padrino)
            self.pedir("/api/carton", {"sala": "sala-nueva-esparta"}, ahijado)
            self.assertEqual(self.almacen.total_cartones_referido("nuevo@correo.com"), 1)

    def test_el_padrino_no_cobra_en_su_propia_sala(self):
        padrino, ahijado = self._pareja("dueno@correo.com", "hijo@correo.com")
        _, s = self.pedir("/api/sala/crear", {
            "nombre": "La del padrino", "modo": "normal",
            "precio": "10,00", "publica": True}, padrino)
        sala_id = s["sala"]["id"]
        self.pedir("/api/carton", {"sala": sala_id}, ahijado)
        self.assertEqual(self.almacen.total_cartones_referido("dueno@correo.com"), 0,
                         "el padrino no debe autoregalarse en su propia sala")
        # La carta sigue disponible para una sala de la casa.
        self.pedir("/api/carton", {"sala": "sala-nueva-esparta"}, ahijado)
        self.assertEqual(self.almacen.total_cartones_referido("dueno@correo.com"), 1)

    def test_el_enlace_de_invitacion_tambien_regala_carta(self):
        token = self.usuario("jefa@correo.com")
        _, inv = self.pedir("/api/invitacion", token=token)
        self.pedir("/api/registro", {"correo": "nueva@correo.com",
                                     "clave": "miClaveSegura1",
                                     "codigo_invitacion": inv["codigo"]})
        _, d = self.pedir("/api/entrar", {"correo": "nueva@correo.com",
                                          "clave": "miClaveSegura1"})
        ahijado = d["token"]
        self.pedir("/api/recargar", {"correo": "nueva@correo.com",
                                     "importe": "5000,00"}, self.admin())
        self.pedir("/api/carton", {"sala": "sala-nueva-esparta"}, ahijado)
        self.assertEqual(self.almacen.total_cartones_referido("jefa@correo.com"), 1)

    def test_el_admin_ve_las_cartas_gratis(self):
        _, ahijado = self._pareja()
        self.pedir("/api/carton", {"sala": "sala-nueva-esparta"}, ahijado)
        estado, panel = self.pedir("/api/admin/referidos", token=self.admin())
        self.assertEqual(estado, 200)
        self.assertEqual(panel["total"], 1)
        self.assertEqual(panel["cartones"][0]["padrino"], "padrino@correo.com")
        self.assertEqual(panel["cartones"][0]["referido"], "ahijado@correo.com")
        self.assertIn("max_por_dia", panel)

    def test_un_codigo_de_amigo_que_no_existe_se_rechaza(self):
        estado, r = self.pedir("/api/registro", {"correo": "tarde@correo.com",
                                                 "clave": "miClaveSegura1",
                                                 "codigo_amigo": "NOEXISTE"})
        self.assertEqual(estado, 400)
        self.assertIn("código", r["error"].lower())

    def test_el_panel_de_referidos_es_solo_para_admin(self):
        token = self.usuario("curioso@correo.com")
        estado, _ = self.pedir("/api/admin/referidos", token=token)
        self.assertEqual(estado, 403)

    # -- sistema de cobro --

    def test_el_sistema_de_cobro_es_solo_para_admin(self):
        token = self.usuario("curioso@correo.com")
        estado, _ = self.pedir("/api/admin/cobros", token=token)
        self.assertEqual(estado, 403)

    def test_el_sistema_de_cobro_trae_definicion_totales_y_auditoria(self):
        estado, r = self.pedir("/api/admin/cobros", token=self.admin())
        self.assertEqual(estado, 200)
        claves = {d["clave"] for d in r["definicion"]}
        self.assertIn("deposito", claves)
        self.assertIn("anfitrion_trabajo", claves)
        self.assertIn("app_trabajo", claves)
        self.assertTrue(r["auditoria"]["sin_duplicados"])
        self.assertEqual(r["auditoria"]["avisos"], [])
        self.assertTrue(r["totales"]["app_total_texto"].startswith("USDT"))

    def test_el_panel_de_admin_trae_la_ventana_de_cobros(self):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.puerto}/admin", timeout=10) as r:
            html = r.read().decode()
        self.assertIn('data-ventana="cobros"', html)
        with urllib.request.urlopen(f"http://127.0.0.1:{self.puerto}/admin.js", timeout=10) as r:
            js = r.read().decode()
        self.assertIn("cargarCobros", js)
        self.assertIn("/api/admin/cobros", js)


    def test_una_cuenta_sin_codigo_recibe_uno_al_pedir_sus_referidos(self):
        # El caso real: una cuenta creada antes de los referidos (o la de
        # administración) no trae código. Al pedir sus referidos se le genera.
        token = self.usuario("antigua@correo.com")
        self.almacen.fijar_codigo_amigo("antigua@correo.com", "")
        estado, d = self.pedir("/api/referidos", token=token)
        self.assertEqual(estado, 200)
        self.assertTrue(d["codigo"], "la cuenta se quedó sin código de amigo")
        # Y queda guardado: la segunda vez es el mismo.
        _, d2 = self.pedir("/api/referidos", token=token)
        self.assertEqual(d2["codigo"], d["codigo"])

    # -- tarjeta de invitación a la sala de trabajo --

    def test_la_tarjeta_de_invitacion_trae_codigo_sala_y_reparto(self):
        token = self.usuario("trabaja@correo.com")
        estado, r = self.pedir("/api/invitacion", token=token)
        self.assertEqual(estado, 200)
        self.assertTrue(r["codigo"], "sin código de invitación")
        self.assertEqual(r["sala"], "sala-ganar-desde-casa")
        self.assertEqual(r["sala_nombre"], "Ganar Dinero Desde Casa con BingoPiramide777")
        self.assertEqual(r["premio_pct"], 80)
        self.assertEqual(r["anfitrion_pct"], 15)
        self.assertEqual(r["app_pct"], 5)

    def test_el_codigo_de_invitacion_no_es_el_de_amigo(self):
        token = self.usuario("dostrabajos@correo.com")
        _, ref = self.pedir("/api/referidos", token=token)
        _, inv = self.pedir("/api/invitacion", token=token)
        self.assertNotEqual(ref["codigo"], inv["codigo"])

    def test_registrarse_con_un_codigo_de_invitacion_cuenta_al_invitador(self):
        token = self.usuario("jefa@correo.com")
        _, inv = self.pedir("/api/invitacion", token=token)
        self.pedir("/api/registro", {"correo": "nueva@correo.com",
                                     "clave": "miClaveSegura1",
                                     "codigo_invitacion": inv["codigo"]})
        _, r2 = self.pedir("/api/invitacion", token=token)
        self.assertEqual(r2["invitados"], 1)
        self.assertEqual(r2["detalle"][0]["invitado"], "nueva@correo.com")

    def test_un_codigo_de_invitacion_que_no_existe_se_rechaza(self):
        estado, r = self.pedir("/api/registro", {"correo": "tarde2@correo.com",
                                                 "clave": "miClaveSegura1",
                                                 "codigo_invitacion": "NOEXISTE"})
        self.assertEqual(estado, 400)
        self.assertIn("invitación", r["error"].lower())

    def test_la_tarjeta_de_invitacion_es_solo_para_quien_entro(self):
        estado, _ = self.pedir("/api/invitacion")
        self.assertEqual(estado, 401)

    # -- foto de perfil --

    FOTO = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlE"
            "QVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")

    def test_sin_foto_la_sesion_no_trae_url(self):
        token = self.usuario("sinfoto@correo.com")
        _, s = self.pedir("/api/sesion", token=token)
        self.assertEqual(s["foto_url"], "")

    def test_entrar_deja_cookie_de_sesion_larga(self):
        self.pedir("/api/registro", {"correo": "cookie@correo.com",
                                     "clave": "miClaveSegura1"})
        estado, _, cabeceras = self.pedir(
            "/api/entrar", {"correo": "cookie@correo.com", "clave": "miClaveSegura1"},
            devolver_cabeceras=True)
        self.assertEqual(estado, 200)
        cookie = cabeceras.get("Set-Cookie")
        self.assertIn("bp777_token=", cookie)
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        self.assertIn("Max-Age=315360000", cookie)
        self.assertNotIn("Secure", cookie)

    def test_la_cookie_lleva_secure_detras_de_https(self):
        self.pedir("/api/registro", {"correo": "segura@correo.com",
                                     "clave": "miClaveSegura1"})
        _, _, cabeceras = self.pedir(
            "/api/entrar", {"correo": "segura@correo.com", "clave": "miClaveSegura1"},
            cabeceras_extra={"X-Forwarded-Proto": "https"}, devolver_cabeceras=True)
        self.assertIn("Secure", cabeceras.get("Set-Cookie"))

    def test_la_cookie_recupera_la_sesion_sin_bearer(self):
        token = self.usuario("recuperar@correo.com")
        estado, s = self.pedir(
            "/api/sesion", cabeceras_extra={"Cookie": f"bp777_token={token}"})
        self.assertEqual(estado, 200)
        self.assertEqual(s["correo"], "recuperar@correo.com")
        self.assertEqual(s["token"], token)

    def test_la_sesion_refresca_la_cookie(self):
        token = self.usuario("refrescar@correo.com")
        estado, _, cabeceras = self.pedir("/api/sesion", token=token,
                                          devolver_cabeceras=True)
        self.assertEqual(estado, 200)
        self.assertIn(f"bp777_token={token}", cabeceras.get("Set-Cookie"))
        self.assertIn("Max-Age=315360000", cabeceras.get("Set-Cookie"))

    def test_la_cookie_no_sirve_para_el_resto_de_la_api(self):
        token = self.usuario("solo-cookie@correo.com")
        estado, _ = self.pedir(
            "/api/billetera", cabeceras_extra={"Cookie": f"bp777_token={token}"})
        self.assertEqual(estado, 401)

    def test_salir_borra_la_cookie_y_la_sesion(self):
        token = self.usuario("salir@correo.com")
        estado, _, cabeceras = self.pedir("/api/salir", {}, token=token,
                                          devolver_cabeceras=True)
        self.assertEqual(estado, 200)
        self.assertIn("Max-Age=0", cabeceras.get("Set-Cookie"))
        estado, _ = self.pedir("/api/sesion", token=token)
        self.assertEqual(estado, 401)
        estado, _ = self.pedir(
            "/api/sesion", cabeceras_extra={"Cookie": f"bp777_token={token}"})
        self.assertEqual(estado, 401)

    def test_sesion_sin_cookie_borra_la_cookie_vieja(self):
        estado, _, cabeceras = self.pedir("/api/sesion", devolver_cabeceras=True)
        self.assertEqual(estado, 401)
        self.assertIn("Max-Age=0", cabeceras.get("Set-Cookie"))

    def test_guardar_y_servir_la_foto(self):
        token = self.usuario("confoto@correo.com")
        estado, d = self.pedir("/api/foto", {"foto": self.FOTO}, token)
        self.assertEqual(estado, 200)
        self.assertTrue(d["foto_url"])
        # La sesión ya la anuncia.
        _, s = self.pedir("/api/sesion", token=token)
        self.assertEqual(s["foto_url"], d["foto_url"])
        # Y se sirve como imagen de verdad.
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.puerto}{d['foto_url']}", timeout=10) as r:
            self.assertEqual(r.status, 200)
            self.assertTrue(r.headers["Content-Type"].startswith("image/"))
            self.assertGreater(len(r.read()), 0)

    def test_la_mesa_muestra_nombre_y_foto_del_jugador(self):
        token = self.usuario("mesa@correo.com", recarga="5000,00")
        self.pedir("/api/foto", {"foto": self.FOTO}, token)
        self.pedir("/api/sala/entrar", {"sala": "sala-zulia"}, token)
        self.pedir("/api/carton", {"sala": "sala-zulia"}, token)
        _, vista = self.pedir("/api/partida")
        fila = next(f for f in vista["a_cuanto_estan"] if f["jugador"] == "mesa@correo.com")
        self.assertEqual(fila["nombre"], "mesa")
        self.assertTrue(fila["foto_url"])

    def test_la_foto_no_puede_ser_cualquier_cosa(self):
        token = self.usuario("malafoto@correo.com")
        estado, _ = self.pedir("/api/foto", {"foto": "hola"}, token)
        self.assertEqual(estado, 400)
        estado, _ = self.pedir("/api/foto", {"foto": "data:image/png;base64,###"}, token)
        self.assertEqual(estado, 400)
        # Una foto enorme se rechaza, y no deja la cuenta sin la que ya tenía.
        self.pedir("/api/foto", {"foto": self.FOTO}, token)
        enorme = "data:image/png;base64," + "A" * 500_000
        estado, _ = self.pedir("/api/foto", {"foto": enorme}, token)
        self.assertEqual(estado, 400)
        _, s = self.pedir("/api/sesion", token=token)
        self.assertTrue(s["foto_url"], "un rechazo borró la foto buena")

    def test_la_foto_necesita_sesion(self):
        estado, _ = self.pedir("/api/foto", {"foto": self.FOTO})
        self.assertEqual(estado, 401)

    def test_quitar_la_foto(self):
        token = self.usuario("quitarfoto@correo.com")
        self.pedir("/api/foto", {"foto": self.FOTO}, token)
        _, d = self.pedir("/api/foto", {"foto": ""}, token)
        self.assertEqual(d["foto_url"], "")
        _, s = self.pedir("/api/sesion", token=token)
        self.assertEqual(s["foto_url"], "")

    def test_billetera_desafio_y_vincular(self):
        import json as _json
        import time
        from tests.test_billeteras import EVM_DIRECCION, EVM_FIRMA, NONCE

        correo = "ana@correo.com"
        token = self.usuario(correo)

        # Desafío por HTTP: trae un mensaje para firmar con el correo dentro.
        estado, d = self.pedir("/api/billetera/desafio", {}, token)
        self.assertEqual(estado, 200)
        self.assertTrue(d["ok"])
        self.assertIn(correo, d["mensaje"])

        # Con una firma que no corresponde, no se vincula.
        estado, _ = self.pedir("/api/billetera",
                               {"direccion": EVM_DIRECCION, "firma": "00" * 65}, token)
        self.assertNotEqual(estado, 200)

        # Con el desafío fijado al nonce del vector, la firma buena sí vincula.
        self.almacen.guardar_meta("billetera_desafio:" + correo,
                                  _json.dumps({"nonce": NONCE,
                                               "caduca": time.time() + 300}))
        estado, d = self.pedir("/api/billetera",
                               {"direccion": EVM_DIRECCION, "firma": EVM_FIRMA}, token)
        self.assertEqual(estado, 200)
        self.assertTrue(d["ok"])
        _, d = self.pedir("/api/billetera", token=token)
        self.assertTrue(d["billetera"]["configurada"])
        self.assertEqual(d["billetera"]["direccion"], EVM_DIRECCION)

        # Se puede desvincular.
        self.pedir("/api/billetera/borrar", {}, token)
        _, d = self.pedir("/api/billetera", token=token)
        self.assertIsNone(d["billetera"])

    def test_billetera_requiere_sesion(self):
        estado, _ = self.pedir("/api/billetera")
        self.assertEqual(estado, 401)
        estado, _ = self.pedir("/api/billetera/desafio", {})
        self.assertEqual(estado, 401)

    def _marcar_patron(self, sala_id, carton_id, patron):
        """Marca en el cartón el patrón de la partida, para poder cantar bingo.

        Se hace sobre el estado real del servidor (el mismo proceso), que es lo
        único que la cantada comprueba: no se puede falsear por HTTP.
        """
        from bingo.cartones import PATRONES
        with self.juego.candado:
            partida = self.juego.mesa.sala.partidas[self.juego._partida_id]
            partida.cartones[carton_id].marcados |= PATRONES[patron]

    def _jugar_hasta_bingo(self, sala, jugadores, patron):
        """Compra cartón a cada jugador y los hace cantar, sin depender del azar.

        Marca el patrón en cada cartón (como el resto de pruebas) y canta bingo
        puesto a puesto hasta que la partida termina. Devuelve la partida vista.
        """
        tokens = {c: self.usuario(c, recarga="50") for c in jugadores}
        cartones = {}
        for c in jugadores:
            _, d = self.pedir("/api/carton", {"cantidad": 1, "sala": sala}, tokens[c])
            cartones[c] = d["carton"]
        self.pedir("/api/bola", {}, tokens[jugadores[0]])
        vista = None
        for c in jugadores:
            self._marcar_patron(sala, cartones[c], patron)
            self.pedir("/api/bingo", {"carton": cartones[c], "sala": sala}, tokens[c])
            _, vista = self.pedir("/api/partida")
            if vista["estado"] == "terminada":
                break
        return vista

    def test_el_anuncio_de_ganadores_lleva_puesto_y_premio(self):
        # El evento reparte el bote entre el 1º, el 2º y el 3º. Al terminar, el
        # anuncio dice quién ganó, en qué puesto y cuánto cobra.
        vista = self._jugar_hasta_bingo(
            "sala-evento-lago", ["ana@correo.com", "luis@correo.com", "mia@correo.com"],
            "cruz_grande")
        self.assertEqual(vista["estado"], "terminada")
        ganadores = vista["ganadores"]
        self.assertEqual([g["puesto"] for g in ganadores], [1, 2, 3])
        for g in ganadores:
            self.assertTrue(g["nombre"])
            self.assertTrue(g["premio_texto"])
            self.assertGreater(g["premio"], 0)
        # El primer puesto cobra más que el segundo, y el segundo más que el tercero.
        premios = [g["premio"] for g in ganadores]
        self.assertEqual(premios, sorted(premios, reverse=True))

    def test_el_anuncio_de_ganadores_se_queda_unos_segundos(self):
        # Tras cantar bingo, la partida terminada se deja a la vista para poder
        # leer el anuncio, en vez de abrir la revancha de inmediato.
        vista = self._jugar_hasta_bingo("sala-zulia", ["ana@correo.com", "luis@correo.com"],
                                        "carton_lleno")
        self.assertEqual(vista["estado"], "terminada")
        self.assertTrue(vista["ganadores"])
        _, otra = self.pedir("/api/partida")
        self.assertEqual(otra["estado"], "terminada")
        self.assertEqual(len(otra["ganadores"]), len(vista["ganadores"]))

    def test_la_lista_de_jugadores_va_del_mas_cerca_al_mas_lejos(self):
        # La mesa ordena por fichas que faltan: el que está más cerca, primero.
        tokens = {c: self.usuario(c, recarga="50") for c in ("ana@correo.com", "luis@correo.com")}
        for c in tokens:
            self.pedir("/api/carton", {"cantidad": 1, "sala": "sala-zulia"}, tokens[c])
        self.pedir("/api/bola", {}, tokens["ana@correo.com"])
        _, vista = self.pedir("/api/partida")
        faltan = [f["faltan"] for f in vista["a_cuanto_estan"]]
        self.assertEqual(faltan, sorted(faltan))

    # -- enlace del vídeo de la billetera --

    def test_el_enlace_de_la_billetera_empieza_vacio(self):
        _, cfg = self.pedir("/api/config")
        self.assertEqual(cfg["billetera_video_enlace"], "")

    def test_el_admin_cambia_el_enlace_de_la_billetera(self):
        at = self.admin()
        url = "https://vt.tiktok.com/ZSpmgj18p/"
        estado, r = self.pedir("/api/admin/enlace-billetera", {"enlace": url}, at)
        self.assertEqual(estado, 200)
        self.assertEqual(r["enlace"], url)
        # El juego lo ve: sale en la configuración pública.
        _, cfg = self.pedir("/api/config")
        self.assertEqual(cfg["billetera_video_enlace"], url)
        # Y el panel lo vuelve a leer.
        _, leido = self.pedir("/api/admin/enlace-billetera", token=at)
        self.assertEqual(leido["enlace"], url)

    def test_el_admin_quita_el_enlace_de_la_billetera(self):
        at = self.admin()
        self.pedir("/api/admin/enlace-billetera", {"enlace": "https://ejemplo.com/v"}, at)
        estado, r = self.pedir("/api/admin/enlace-billetera", {"enlace": ""}, at)
        self.assertEqual(estado, 200)
        self.assertEqual(r["enlace"], "")
        _, cfg = self.pedir("/api/config")
        self.assertEqual(cfg["billetera_video_enlace"], "")

    def test_el_enlace_de_la_billetera_rechaza_lo_que_no_es_web(self):
        at = self.admin()
        for malo in ("javascript:alert(1)", "no-es-un-enlace", "ftp://archivo.txt", "https://"):
            estado, _ = self.pedir("/api/admin/enlace-billetera", {"enlace": malo}, at)
            self.assertEqual(estado, 400, f"debería rechazar {malo!r}")

    def test_solo_el_admin_cambia_el_enlace_de_la_billetera(self):
        token = self.usuario("ana@correo.com")
        estado, _ = self.pedir("/api/admin/enlace-billetera", {"enlace": "https://ejemplo.com"}, token)
        self.assertEqual(estado, 403)
        # Un visitante sin sesión tampoco.
        estado, _ = self.pedir("/api/admin/enlace-billetera", {"enlace": "https://ejemplo.com"})
        self.assertEqual(estado, 403)

    def test_solo_el_admin_lee_el_enlace_de_la_billetera(self):
        token = self.usuario("ana@correo.com")
        self.assertEqual(self.pedir("/api/admin/enlace-billetera", token=token)[0], 403)

    def test_el_vale_de_mineria_es_eip712(self):
        from unittest.mock import patch
        from nucleo import mineria
        from nucleo.firmas import verificar_digest_evm

        clave = "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d"
        direccion = mineria.direccion_de_clave(clave)
        unidades = {"relay": 3, "store": 2, "uptime": 100, "call": 4, "reputation": 5}
        with patch.dict(os.environ, {
                "MINING_CONTRACT": "0x9d83f357034ffc2e1a2fc5632b9214811bf7e8f0",
                "REPORT_SIGNER_KEY": clave, "CHAIN_ID": "137",
                "REPORT_SIGNER_ADDRESS": direccion}):
            estado, vale = self.pedir("/api/mining/voucher", {
                "user": "0x" + "33" * 20, "peerId": "prueba-eip712",
                "relay": 3, "store": 2, "uptime": 100, "call": 4, "reputation": 5})
        self.assertEqual(estado, 200)
        self.assertEqual(vale["units"], unidades)
        digest = mineria.digest_voucher(
            137, vale["contract"], vale["user"], vale["reportHash"],
            vale["units"], vale["deadline"])
        self.assertTrue(verificar_digest_evm(
            direccion, digest, bytes.fromhex(vale["signature"][2:])))

    def test_el_vale_de_mineria_exige_la_clave_del_oraculo(self):
        from unittest.mock import patch
        with patch.dict(os.environ, {
                "MINING_CONTRACT": "0x9d83f357034ffc2e1a2fc5632b9214811bf7e8f0",
                "REPORT_SIGNER_KEY": ""}):
            estado, _ = self.pedir("/api/mining/voucher", {
                "user": "0x" + "33" * 20, "relay": 1})
        self.assertEqual(estado, 503)

    def test_el_vale_de_mineria_rechaza_una_clave_ajena(self):
        from unittest.mock import patch
        with patch.dict(os.environ, {
                "MINING_CONTRACT": "0x9d83f357034ffc2e1a2fc5632b9214811bf7e8f0",
                "REPORT_SIGNER_KEY":
                    "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d",
                "REPORT_SIGNER_ADDRESS": "0x" + "44" * 20}):
            estado, _ = self.pedir("/api/mining/voucher", {
                "user": "0x" + "33" * 20, "relay": 1})
        self.assertEqual(estado, 503)


if __name__ == "__main__":
    unittest.main()
