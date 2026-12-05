# Add entrar_sin_clave method to Usuarios class
with open(r'C:\\Users\\sa\\Desktop\\bingopiramide777\\nucleo\\usuarios.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find the entrar method and add entrar_sin_clave after it
old_method = '''    def entrar(self, correo: str, clave: str) -> Sesion:
        correo = normalizar_correo(correo)
        fallos, hasta = self._intentos.get(correo, (0, 0.0))
        ahora = time.time()
        if hasta > ahora:
            raise ErrorDeUsuario(f\"Demasiados intentos. Prueba en {int(hasta - ahora)} segundos.\")
        fila = self.almacen.usuario(correo)
        if fila is None or not verificar_clave(clave, fila[\"huella\"]):
            fallos += 1
            self._intentos[correo] = (fallos, ahora + self.minutos_bloqueo * 60 if fallos >= self.max_intentos else 0.0)
            raise ErrorDeUsuario(\"Correo o contraseña incorrectos.\")
        if not fila[\"activo\"]:
            raise ErrorDeUsuario(\"Esa cuenta est\xe1 desactivada.\")
        claves = fila.keys()
        if \"verificado\" in claves and not fila[\"verificado\"]:
            raise ErrorDeUsuario(\"Confirma tu correo antes de entrar. Revisa tu bandeja.\")
        self._intentos.pop(correo, None)
        token = secrets.token_urlsafe(24)
        caduca = ahora + self.horas_sesion * 3600
        self.almacen.crear_sesion(token, correo, ahora, caduca)
        return Sesion(token=token, correo=correo, creada=ahora, caduca=caduca)

    def sesion(self, token: str) -> Sesion | None:'''

new_method = '''    def entrar(self, correo: str, clave: str) -> Sesion:
        correo = normalizar_correo(correo)
        fallos, hasta = self._intentos.get(correo, (0, 0.0))
        ahora = time.time()
        if hasta > ahora:
            raise ErrorDeUsuario(f\"Demasiados intentos. Prueba en {int(hasta - ahora)} segundos.\")
        fila = self.almacen.usuario(correo)
        if fila is None or not verificar_clave(clave, fila[\"huella\"]):
            fallos += 1
            self._intentos[correo] = (fallos, ahora + self.minutos_bloqueo * 60 if fallos >= self.max_intentos else 0.0)
            raise ErrorDeUsuario(\"Correo o contraseña incorrectos.\")
        if not fila[\"activo\"]:
            raise ErrorDeUsuario(\"Esa cuenta est\xe1 desactivada.\")
        claves = fila.keys()
        if \"verificado\" in claves and not fila[\"verificado\"]:
            raise ErrorDeUsuario(\"Confirma tu correo antes de entrar. Revisa tu bandeja.\")
        self._intentos.pop(correo, None)
        token = secrets.token_urlsafe(24)
        caduca = ahora + self.horas_sesion * 3600
        self.almacen.crear_sesion(token, correo, ahora, caduca)
        return Sesion(token=token, correo=correo, creada=ahora, caduca=caduca)

    def entrar_sin_clave(self, correo: str) -> Sesion:
        \"\"\"Crea una sesi\xf3n sin verificar contrase\xf1a (para OAuth).\"\"\"
        correo = normalizar_correo(correo)
        fila = self.almacen.usuario(correo)
        if fila is None:
            raise ErrorDeUsuario(\"Usuario no encontrado.\")
        if not fila[\"activo\"]:
            raise ErrorDeUsuario(\"Esa cuenta est\xe1 desactivada.\")
        claves = fila.keys()
        if \"verificado\" in claves and not fila[\"verificado\"]:
            raise ErrorDeUsuario(\"Confirma tu correo antes de entrar. Revisa tu bandeja.\")
        ahora = time.time()
        token = secrets.token_urlsafe(24)
        caduca = ahora + self.horas_sesion * 3600
        self.almacen.crear_sesion(token, correo, ahora, caduca)
        return Sesion(token=token, correo=correo, creada=ahora, caduca=caduca)

    def sesion(self, token: str) -> Sesion | None:'''

content = content.replace(old_method, new_method)

with open(r'C:\\Users\\sa\\Desktop\\bingopiramide777\\nucleo\\usuarios.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('entrar_sin_clave added')