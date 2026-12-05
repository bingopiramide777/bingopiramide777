import re
with open(r'C:\\Users\\sa\\Desktop\\bingopiramide777\\web\\servidor.py', 'r', encoding='utf-8') as f:
    content = f.read()

old_block = '''        if ruta == "/api/entrar":
            try:
                with self.juego.candado:
                    sesion = self.juego.usuarios.entrar(datos.get("correo", ""), datos.get("clave", ""))
                    admin = self.juego.usuarios.es_admin(sesion.correo)
                self._json({"ok": True, "token": sesion.token, "caduca": sesion.caduca,
                            "correo": sesion.correo, "admin": admin})
            except Exception as exc:  # noqa: BLE001
                self._error(str(exc), 401)
            return

        if ruta == "/api/salir":'''

new_block = '''        if ruta == "/api/entrar":
            try:
                with self.juego.candado:
                    sesion = self.juego.usuarios.entrar(datos.get("correo", ""), datos.get("clave", ""))
                    admin = self.juego.usuarios.es_admin(sesion.correo)
                self._json({"ok": True, "token": sesion.token, "caduca": sesion.caduca,
                            "correo": sesion.correo, "admin": admin})
            except Exception as exc:  # noqa: BLE001
                self._error(str(exc), 401)
            return

        # Google OAuth login
        if ruta == "/api/auth/google":
            try:
                id_token = datos.get("id_token", "")
                if not id_token:
                    self._error("Falta id_token", 400)
                    return
                
                # Verify Google ID token
                google_user = self._verificar_google_token(id_token)
                if not google_user:
                    self._error("Token de Google inv\u00e1lido", 401)
                    return
                
                correo = google_user["email"].lower()
                nombre = google_user.get("name", correo.split("@")[0])
                
                with self.juego.candado:
                    # Check if user exists
                    usuario = self.juego.usuarios.usuario(correo)
                    if usuario is None:
                        # Create new user from Google
                        clave_temp = secrets.token_urlsafe(16)
                        self.juego.usuarios.registrar(correo, clave_temp, nombre, verificado=True)
                        usuario = self.juego.usuarios.usuario(correo)
                    
                    if not usuario.activo:
                        self._error("Cuenta desactivada", 403)
                        return
                    
                    # Create session
                    sesion = self.juego.usuarios.entrar_sin_clave(correo)
                    admin = self.juego.usuarios.es_admin(correo)
                
                self._json({"ok": True, "token": sesion.token, "caduca": sesion.caduca,
                            "correo": sesion.correo, "admin": admin, "nuevo": usuario is None})
            except Exception as exc:  # noqa: BLE001
                self._error(str(exc), 401)
            return

        if ruta == "/api/salir":'''

content = content.replace(old_block, new_block)

with open(r'C:\\Users\\sa\\Desktop\\bingopiramide777\\web\\servidor.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Google OAuth endpoint added')