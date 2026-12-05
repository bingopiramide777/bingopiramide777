with open(r"C:\Users\sa\Desktop\bingopiramide777\web\static\admin.js", "r", encoding="utf-8") as f:
    content = f.read()

# Update the iniciarGoogleAuth function to get client_id from config
old_func = """function iniciarGoogleAuth() {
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
}"""

new_func = """function iniciarGoogleAuth() {
  // Obtener client_id desde la config del servidor
  get("/api/config")
    .then((cfg) => {
      const clientId = cfg.google_client_id;
      if (!clientId) {
        avisar("GOOGLE_CLIENT_ID no configurado en el servidor", "error");
        return;
      }
      inicializarGoogle(clientId);
    })
    .catch((err) => avisar("Error cargando config: " + err.message, "error"));
}

function inicializarGoogle(clientId) {
  // Cargar Google Identity Services si no está cargado
  if (typeof google === "undefined" || !google.accounts) {
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.defer = true;
    script.onload = () => renderGoogleButton(clientId);
    document.head.appendChild(script);
  } else {
    renderGoogleButton(clientId);
  }
}

function renderGoogleButton(clientId) {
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
}"""

content = content.replace(old_func, new_func)

with open(r"C:\Users\sa\Desktop\bingopiramide777\web\static\admin.js", "w", encoding="utf-8") as f:
    f.write(content)

print("Updated Google auth to use config")