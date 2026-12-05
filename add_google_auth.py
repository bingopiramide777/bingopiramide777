with open(r"C:\Users\sa\Desktop\bingopiramide777\web\static\admin.js", "r", encoding="utf-8") as f:
    content = f.read()

# Find the end of abrirAcceso function and add iniciarGoogleAuth after it
old_end = """  $("#btn-google").onclick = () => iniciarGoogleAuth();
}

function abrirDialogo(html) {"""

new_end = """  $("#btn-google").onclick = () => iniciarGoogleAuth();
}

function iniciarGoogleAuth() {
  // Cargar Google Identity Services si no está cargado
  if (typeof google === "undefined" || !google.accounts) {
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.defer = true;
    script.onload = () => mostrarGoogleBoton();
    document.head.appendChild(script);
  } else {
    mostrarGoogleBoton();
  }
}

function mostrarGoogleBoton() {
  const clientId = "TU_GOOGLE_CLIENT_ID"; // Se puede configurar desde .env o panel
  if (!clientId || clientId === "TU_GOOGLE_CLIENT_ID") {
    avisar("Configura GOOGLE_CLIENT_ID en .env", "error");
    return;
  }
  
  google.accounts.id.initialize({
    client_id: clientId,
    callback: handleGoogleCredential,
    auto_select: false,
    cancel_on_tap_outside: true,
  });
  
  google.accounts.id.renderButton(
    document.getElementById("btn-google"),
    { theme: "outline", size: "large", width: "100%" }
  );
}

function handleGoogleCredential(response) {
  const id_token = response.credential;
  if (!id_token) {
    avisar("No se obtuvo token de Google", "error");
    return;
  }
  
  post("/api/auth/google", { id_token })
    .then((res) => {
      token = res.token;
      localStorage.setItem(CLAVE_TOKEN, token);
      localStorage.setItem("bp777_correo", res.correo);
      $("#dialogo").hidden = true;
      pintarSesion(res.correo);
      cargarTodo();
      avisar(res.nuevo ? "Cuenta creada y sesión iniciada" : "Sesión iniciada con Google", "bien");
    })
    .catch((err) => avisar(err.message, "error"));
}

function abrirDialogo(html) {"""

content = content.replace(old_end, new_end)

with open(r"C:\Users\sa\Desktop\bingopiramide777\web\static\admin.js", "w", encoding="utf-8") as f:
    f.write(content)

print("iniciarGoogleAuth added")