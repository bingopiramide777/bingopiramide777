with open(r"C:\Users\sa\Desktop\bingopiramide777\web\static\admin.js", "r", encoding="utf-8") as f:
    content = f.read()

old_func = """function abrirAcceso() {
  $("#dialogo-contenido").innerHTML = `
    <h2>Entrar como administraci\u00f3n</h2>
    <p style="color:var(--gris);font-size:.9rem">Usa la cuenta de administraci\u00f3n.</p>
    <form id="form-acceso">
      <label>Correo<input type="email" name="correo" required value="bingopiramide777@gmail.com"></label>
      <label>Contrase\u00f1a<input type="password" name="clave" required placeholder="\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022"></label>
      <button class="boton boton--principal" type="submit">Entrar</button>
    </form>`;
  $("#dialogo").hidden = false;
  activarOjosClave($("#dialogo-contenido"));
  asegurarCapa();
  $("#dialogo-cerrar").onclick = () => ($("#dialogo").hidden = true);
  $("#form-acceso").onsubmit = async (e) => {
    e.preventDefault();
    const datos = Object.fromEntries(new FormData(e.target));
    try {
      const res = await post("/api/entrar", datos);
      if (!res.admin) throw new Error("Esa cuenta no es de administraci\u00f3n.");
      token = res.token;
      localStorage.setItem(CLAVE_TOKEN, token);
      localStorage.setItem("bp777_correo", res.correo);
      $("#dialogo").hidden = true;
      pintarSesion(res.correo);
      cargarTodo();
    } catch (err) { avisar(err.message, "error"); }
  };
}"""

new_func = """function abrirAcceso() {
  $("#dialogo-contenido").innerHTML = `
    <h2>Entrar como administraci\u00f3n</h2>
    <p style="color:var(--gris);font-size:.9rem">Usa la cuenta de administraci\u00f3n.</p>
    <form id="form-acceso">
      <label>Correo<input type="email" name="correo" required value="bingopiramide777@gmail.com"></label>
      <label>Contrase\u00f1a<input type="password" name="clave" required placeholder="\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022"></label>
      <button class="boton boton--principal" type="submit">Entrar con correo</button>
    </form>
    <div style="margin-top:1rem;text-align:center;color:var(--gris);font-size:.85rem">o</div>
    <button class="boton boton--fantasma" id="btn-google" style="width:100%;display:flex;align-items:center;justify-content:center;gap:.5rem">
      <svg width="20" height="20" viewBox="0 0 24 24"><path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/><path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/><path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/><path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/></svg>
      Continuar con Google
    </button>`;
  $("#dialogo").hidden = false;
  activarOjosClave($("#dialogo-contenido"));
  asegurarCapa();
  $("#dialogo-cerrar").onclick = () => ($("#dialogo").hidden = true);
  $("#form-acceso").onsubmit = async (e) => {
    e.preventDefault();
    const datos = Object.fromEntries(new FormData(e.target));
    try {
      const res = await post("/api/entrar", datos);
      if (!res.admin) throw new Error("Esa cuenta no es de administraci\u00f3n.");
      token = res.token;
      localStorage.setItem(CLAVE_TOKEN, token);
      localStorage.setItem("bp777_correo", res.correo);
      $("#dialogo").hidden = true;
      pintarSesion(res.correo);
      cargarTodo();
    } catch (err) { avisar(err.message, "error"); }
  };
  $("#btn-google").onclick = () => iniciarGoogleAuth();
}"""

content = content.replace(old_func, new_func)

with open(r"C:\Users\sa\Desktop\bingopiramide777\web\static\admin.js", "w", encoding="utf-8") as f:
    f.write(content)

print("Google button added to admin.js")