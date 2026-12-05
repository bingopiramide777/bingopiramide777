with open(r"C:\Users\sa\Desktop\bingopiramide777\web\servidor.py", "r", encoding="utf-8") as f:
    content = f.read()

old_config = """            self._json({
                "preguntas": list(PREGUNTAS),
                "modos": list(MODOS),
                "tipos_juego": [{"id": i, "nombre": n} for i, n in TIPOS_JUEGO],
                "metodos_deposito": list(METODOS_DEPOSITO),
                "deposito_minimo_texto": a_texto(self.juego.depositos.config.minimo),
                "deposito_tope_texto": a_texto(self.juego.depositos.config.tope_diario),
                "retiro_minimo": self.juego.retiros.config.minimo,
                "retiro_minimo_texto": a_texto(self.juego.retiros.config.minimo),
                "retiro_tope_texto": a_texto(self.juego.retiros.config.tope_diario),
                "metodos": list(self.juego.retiros.config.metodos),
                # Multi-país: el país activo, la moneda y el método de cobro.
                "pais": pais,
                "moneda": _paises.moneda_de(pais),
                "simbolo": _paises.simbolo_de(pais),
                "metodo_pago": metodo.a_dict() if metodo else None,
                "metodos_pago": [m.a_dict() for m in _paises.metodos_de_pais(pais)],
                "catalogo_paises": _paises.catalogo(),
                "cuentas_admin": [c.a_dict() for c in _paises.cuentas_admin()],
                "pais_base": _paises.PAIS_BASE,
                "tasas": _paises.tasas(),
                # Enlace al vídeo de la billetera (editable desde el panel/Glenis).
                "billetera_video_enlace": (self.juego.almacen.meta(CLAVE_VIDEO_BILLETERA) or "").strip(),
            })"""

new_config = """            self._json({
                "preguntas": list(PREGUNTAS),
                "modos": list(MODOS),
                "tipos_juego": [{"id": i, "nombre": n} for i, n in TIPOS_JUEGO],
                "metodos_deposito": list(METODOS_DEPOSITO),
                "deposito_minimo_texto": a_texto(self.juego.depositos.config.minimo),
                "deposito_tope_texto": a_texto(self.juego.depositos.config.tope_diario),
                "retiro_minimo": self.juego.retiros.config.minimo,
                "retiro_minimo_texto": a_texto(self.juego.retiros.config.minimo),
                "retiro_tope_texto": a_texto(self.juego.retiros.config.tope_diario),
                "metodos": list(self.juego.retiros.config.metodos),
                # Multi-país: el país activo, la moneda y el método de cobro.
                "pais": pais,
                "moneda": _paises.moneda_de(pais),
                "simbolo": _paises.simbolo_de(pais),
                "metodo_pago": metodo.a_dict() if metodo else None,
                "metodos_pago": [m.a_dict() for m in _paises.metodos_de_pais(pais)],
                "catalogo_paises": _paises.catalogo(),
                "cuentas_admin": [c.a_dict() for c in _paises.cuentas_admin()],
                "pais_base": _paises.PAIS_BASE,
                "tasas": _paises.tasas(),
                # Enlace al vídeo de la billetera (editable desde el panel/Glenis).
                "billetera_video_enlace": (self.juego.almacen.meta(CLAVE_VIDEO_BILLETERA) or "").strip(),
                # Google OAuth
                "google_client_id": os.environ.get("GOOGLE_CLIENT_ID", ""),
            })"""

content = content.replace(old_config, new_config)

with open(r"C:\Users\sa\Desktop\bingopiramide777\web\servidor.py", "w", encoding="utf-8") as f:
    f.write(content)

print("GOOGLE_CLIENT_ID added to config")