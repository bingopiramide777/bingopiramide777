/* Bingo Pirámide 777 — interfaz. Sin dependencias: JavaScript a pelo. */

const $ = (sel) => document.querySelector(sel);
const CLAVE_TOKEN = "bp777_token";
const CLAVE_SALIDA = "bp777_salida";   // marca de cierre explícito: no restaurar la cookie

let token = localStorage.getItem(CLAVE_TOKEN) || "";
let esAdmin = false;
let carton = null;
let misCartones = [];          // todos los cartones comprados en la partida
let automarcar = false;        // marca solo las bolas que salgan
let cuentaAtras = null;        // temporizador de la cuenta atrás de la partida

/* --- país y moneda --- */
// La app sirve a varios países. El país activo decide cómo se muestra la moneda
// (USDT) y el método de cobro. Se recuerda la elección y, si no hay, la detecta el
// servidor por el idioma o por IP.
const CLAVE_PAIS = "bp777_pais";
let paisActual = localStorage.getItem(CLAVE_PAIS) || "";
let paisInfo = null;           // { code, name, currency, currencySymbol, locale, flag }
let catalogoPaises = [];       // todos los países soportados
let geoInfo = null;            // { pais, region, ciudad, zona } detectado por IP

/* --- idioma --- */
// El idioma va aparte del país: el país decide la moneda y el cobro; el idioma,
// los textos. Así un jugador chino en Estados Unidos lee la mesa en chino y paga
// en dólares. Las funciones t() y el selector viven en i18n.js.

function simboloMoneda() {
  return (paisInfo && paisInfo.currencySymbol) || "USDT";
}

/* Nombre de la moneda para los textos. Siempre USDT. */
function nombreMoneda() {
  return t("moneda.nombre");
}

/* El nombre del país en el idioma elegido ("Japón", "Japan", "日本"). */
function nombrePais(code, porDefecto) {
  try {
    const n = new Intl.DisplayNames([idiomaElegido()], { type: "region" }).of(code);
    if (n && n !== code) return n;
  } catch (err) { /* sin Intl se usa el nombre que manda el servidor */ }
  return porDefecto || code;
}

/* --- peticiones --- */

async function pedir(ruta, opciones = {}) {
  const cabeceras = { "Content-Type": "application/json" };
  if (token) cabeceras["Authorization"] = "Bearer " + token;
  if (paisActual) cabeceras["X-Pais"] = paisActual;
  if (idiomaElegido()) cabeceras["X-Idioma"] = idiomaElegido();
  let respuesta;
  try {
    respuesta = await fetch(ruta, { ...opciones, headers: cabeceras });
  } catch (err) {
    const e = new Error(t("aviso.algo_mal"));
    e.sinConexion = true;
    throw e;
  }
  const datos = await respuesta.json().catch(() => ({}));
  if (!respuesta.ok) {
    const e = new Error(datos.error || t("aviso.algo_mal"));
    e.status = respuesta.status;
    throw e;
  }
  return datos;
}

const get = (ruta) => pedir(ruta);
const post = (ruta, cuerpo) => pedir(ruta, { method: "POST", body: JSON.stringify(cuerpo || {}) });

/* --- avisos --- */

let temporizador;
function avisar(mensaje, tipo = "") {
  const caja = $("#brindis");
  caja.textContent = mensaje;
  caja.className = "brindis" + (tipo ? " brindis--" + tipo : "");
  caja.hidden = false;
  clearTimeout(temporizador);
  temporizador = setTimeout(() => (caja.hidden = true), 3600);
}

/* --- dibujo de cartones --- */

function pintarCarton(destino, numeros, marcados = []) {
  const rejilla = $(destino);
  rejilla.innerHTML = "";
  const clave = new Set(marcados.map(([f, c]) => f + "," + c));
  for (let f = 0; f < 5; f++) {
    for (let c = 0; c < 5; c++) {
      const celda = document.createElement("div");
      celda.className = "celda";
      const esLibre = f === 2 && c === 2;
      if (esLibre) {
        celda.classList.add("celda--libre");
        // El centro libre lleva el emblema de la app; si no cargara, queda la estrella.
        celda.innerHTML = '<img class="celda__logo" src="/logo-bingo-777-nuevo.jpg" alt="' + t("mesa.libre") + '">';
      } else {
        celda.textContent = numeros[f][c];
      }
      if (clave.has(f + "," + c) || esLibre) celda.classList.add("celda--marcada");
      rejilla.appendChild(celda);
    }
  }
}

function pintarCartonDemo() {
  const numeros = [
    [3, 18, 33, 47, 62],
    [7, 22, 39, 51, 70],
    [11, 27, 0, 55, 74],
    [14, 29, 41, 58, 68],
    [1, 16, 44, 49, 66],
  ];
  pintarCarton("#carton-demo", numeros, [[0, 0], [0, 2], [1, 1], [3, 4], [4, 0]]);
}

/* --- sesión --- */

function pintarSesion() {
  const caja = $("#sesion");
  caja.innerHTML = "";
  // La portada cambia según haya sesión o no: acceso o entrar a jugar.
  const acceso = $("#portada-acceso");
  const jugar = $("#portada-jugar");
  if (acceso && jugar) {
    acceso.hidden = !!token;
    jugar.hidden = !token;
  }
  // Sin sesión, la portada es la primera pantalla completa y la cabecera se
  // queda debajo (no la tapa): así el primer contacto es la portada de entrada.
  document.body.classList.toggle("sin-sesion", !token);
  if (token) {
    const correo = document.createElement("span");
    correo.textContent = localStorage.getItem("bp777_correo") || "";
    correo.style.color = "var(--gris)";
    caja.append(correo);
    // El enlace al panel depende del estado real de esta sesión, no de nada
    // guardado antes: si entras con otra cuenta, desaparece solo.
    if (esAdmin) {
      const panel = document.createElement("a");
      panel.className = "boton boton--fantasma";
      panel.href = "/admin";
      panel.style.padding = ".4rem 1rem";
      panel.textContent = t("sesion.panel");
      caja.appendChild(panel);
    }
    const perfil = document.createElement("button");
    perfil.className = "boton boton--fantasma";
    perfil.style.padding = ".4rem 1rem";
    perfil.innerHTML = `<span id="mini-avatar" class="mini-avatar">${iniciales(localStorage.getItem("bp777_correo") || "")}</span> ${t("perfil.boton")}`;
    perfil.onclick = () => abrirPerfil();
    caja.appendChild(perfil);
    const salir = document.createElement("button");
    salir.className = "boton boton--fantasma";
    salir.textContent = t("sesion.salir");
    salir.style.padding = ".4rem 1rem";
    salir.onclick = () => cerrarSesion();
    caja.append(salir);
  } else {
    const entrar = document.createElement("button");
    entrar.className = "boton boton--principal";
    entrar.style.padding = ".45rem 1.1rem";
    entrar.textContent = t("sesion.entrar");
    entrar.onclick = () => abrirAcceso("entrar");
    caja.appendChild(entrar);
  }
  pintarMiniAvatar();
}

/* Borra la sesión de este dispositivo. El panel de administración es una página
   aparte: nunca se recuerda aquí, así que este cierre no afecta a nadie más. */
function limpiarSesionLocal() {
  localStorage.removeItem(CLAVE_TOKEN);
  localStorage.removeItem("bp777_correo");
  localStorage.removeItem("bp777_admin");
  localStorage.removeItem("bp777_foto");
  token = "";
  esAdmin = false;
}

async function cerrarSesion() {
  // La marca impide que la cookie HttpOnly vuelva a abrir la sesión si el
  // servidor no alcanza a borrarla (por ejemplo, sin conexión).
  localStorage.setItem(CLAVE_SALIDA, "1");
  try { await post("/api/salir"); } catch (e) { /* sin conexión: la marca basta */ }
  limpiarSesionLocal();
  location.reload();
}

/* --- perfil: foto del jugador --- */

function pintarMiniAvatar() {
  const caja = $("#mini-avatar");
  if (!caja) return;
  const foto = localStorage.getItem("bp777_foto") || "";
  caja.innerHTML = foto
    ? `<img src="${foto}" alt="" onerror="this.parentNode.textContent='${iniciales(localStorage.getItem("bp777_correo") || "")}'">`
    : iniciales(localStorage.getItem("bp777_correo") || "");
}

function abrirPerfil() {
  const foto = localStorage.getItem("bp777_foto") || "";
  $("#dialogo-contenido").innerHTML = `
    <h2>${t("perfil.titulo")}</h2>
    <p style="color:var(--gris);font-size:.9rem">${t("perfil.ayuda")}</p>
    <div class="perfil-previa" id="perfil-previa">
      ${foto ? `<img src="${foto}" alt="">` : `<span class="perfil-previa__vacia">${iniciales(localStorage.getItem("bp777_correo") || "")}</span>`}
    </div>
    <input type="file" id="perfil-archivo" accept="image/png,image/jpeg,image/webp,image/gif">
    <div style="display:flex;gap:.6rem;margin-top:.8rem">
      <button class="boton boton--principal boton--alto" id="perfil-guardar" type="button">${t("perfil.guardar")}</button>
      <button class="boton boton--fantasma boton--alto" id="perfil-quitar" type="button">${t("perfil.quitar")}</button>
    </div>`;
  $("#dialogo").hidden = false;
  activarOjosClave($("#dialogo-contenido"));
  $("#dialogo-cerrar").onclick = () => ($("#dialogo").hidden = true);

  let dataUrl = foto;
  $("#perfil-archivo").onchange = (e) => {
    const archivo = e.target.files[0];
    if (!archivo) return;
    const lector = new FileReader();
    lector.onload = () => {
      // Se reduce la imagen a 256×256 para que pese poco y quepa en la base.
      const img = new Image();
      img.onload = () => {
        const lado = 256;
        const lienzo = document.createElement("canvas");
        lienzo.width = lado; lienzo.height = lado;
        const ctx = lienzo.getContext("2d");
        const min = Math.min(img.width, img.height);
        ctx.drawImage(img, (img.width - min) / 2, (img.height - min) / 2, min, min, 0, 0, lado, lado);
        dataUrl = lienzo.toDataURL("image/jpeg", 0.85);
        $("#perfil-previa").innerHTML = `<img src="${dataUrl}" alt="">`;
      };
      img.onerror = () => avisar(t("perfil.no_imagen"), "error");
      img.src = lector.result;
    };
    lector.readAsDataURL(archivo);
  };
  $("#perfil-guardar").onclick = async () => {
    try {
      const res = await post("/api/foto", { foto: dataUrl });
      if (res.foto_url) localStorage.setItem("bp777_foto", res.foto_url + "&t=" + Date.now());
      else localStorage.removeItem("bp777_foto");
      pintarMiniAvatar();
      $("#dialogo").hidden = true;
      avisar(res.mensaje || t("perfil.guardada"), "bien");
      refrescarPartida();
    } catch (err) { avisar(err.message, "error"); }
  };
  $("#perfil-quitar").onclick = async () => {
    try {
      const res = await post("/api/foto", { foto: "" });
      localStorage.removeItem("bp777_foto");
      pintarMiniAvatar();
      $("#dialogo").hidden = true;
      avisar(res.mensaje || t("perfil.quitada"), "bien");
      refrescarPartida();
    } catch (err) { avisar(err.message, "error"); }
  };
}

/* --- diálogo de acceso --- */

let preguntas = [];

function activarOjosClave(contenedor) {
  if (!contenedor) return;
  contenedor.querySelectorAll('input[type="password"]').forEach((input) => {
    if (input.parentElement && input.parentElement.classList.contains("campo-clave")) return;
    const envoltorio = document.createElement("span");
    envoltorio.className = "campo-clave";
    input.parentNode.insertBefore(envoltorio, input);
    envoltorio.appendChild(input);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "ojo-clave";
    btn.setAttribute("aria-label", "Mostrar u ocultar contraseña");
    btn.textContent = "👁️";
    btn.onclick = () => {
      const visible = input.type === "text";
      input.type = visible ? "password" : "text";
      btn.textContent = visible ? "👁️" : "🙈";
    };
    envoltorio.appendChild(btn);
  });
}

function abrirAcceso(modo) {
  const cabeceras = {
    entrar: [t("acceso.entrar_t"), t("acceso.entrar_d")],
    registrar: [t("acceso.crear_t"), t("acceso.crear_d")],
    recuperar: [t("acceso.recuperar_t"), t("acceso.recuperar_d")],
  };
  const [titulo, ayuda] = cabeceras[modo] || cabeceras.entrar;

  const campos = {
    entrar: `
      <label>${t("acceso.correo")}<input type="email" name="correo" required placeholder="${t("acceso.correo_ph")}" autocomplete="email"></label>
      <label>${t("acceso.clave")}<input type="password" name="clave" required placeholder="••••••••" autocomplete="current-password"></label>
      <button class="boton boton--principal boton--alto" type="submit">${t("acceso.entrar_t")}</button>`,
    registrar: `
      <label>${t("acceso.nombre")}<input type="text" name="nombre" placeholder="${t("acceso.nombre_ph")}"></label>
      <label>${t("acceso.correo")}<input type="email" name="correo" required placeholder="${t("acceso.correo_ph")}" autocomplete="email"></label>
      <label>${t("acceso.clave")}<input type="password" name="clave" required minlength="8" placeholder="••••••••" autocomplete="new-password"></label>
      <label>${t("acceso.codigo_amigo")}<input type="text" name="codigo_amigo" maxlength="10" placeholder="${t("acceso.codigo_amigo_ph")}" style="text-transform:uppercase"></label>
      <input type="hidden" name="codigo_invitacion">
      <label>${t("acceso.pregunta")}
        <select name="pregunta"><option value="">${t("acceso.sin_pregunta")}</option></select>
      </label>
      <label>${t("acceso.respuesta")}<input type="text" name="respuesta" placeholder="${t("acceso.respuesta_ph")}"></label>
      <button class="boton boton--principal boton--alto" type="submit">${t("acceso.crear_t")}</button>`,
    recuperar: `
      <label>${t("acceso.correo")}<input type="email" name="correo" required placeholder="${t("acceso.correo_ph")}" autocomplete="email"></label>
      <button class="boton boton--principal" type="submit" id="btn-enviar-codigo">${t("acceso.enviar_codigo")}</button>
      <div id="paso-codigo" hidden>
        <label>${t("acceso.codigo")}<input type="text" name="codigo" inputmode="numeric" maxlength="6" placeholder="000000"></label>
        <label>${t("acceso.clave_nueva")}<input type="password" name="clave" minlength="8" placeholder="••••••••" autocomplete="new-password"></label>
        <button class="boton boton--principal" type="submit" id="btn-cambiar-codigo">${t("acceso.cambiar_clave")}</button>
      </div>
      <p class="ayuda">${t("acceso.usar_pregunta")}
        <button type="button" class="enlace" id="usar-pregunta">${t("acceso.usar_pregunta_b")}</button></p>
      <div id="paso-pregunta" hidden>
        <label>${t("acceso.pregunta")}<input type="text" name="pregunta_mostrada" readonly></label>
        <label>${t("acceso.respuesta")}<input type="text" name="respuesta" placeholder="${t("acceso.respuesta_ph")}"></label>
        <label>${t("acceso.clave_nueva")}<input type="password" name="clave2" minlength="8" placeholder="••••••••" autocomplete="new-password"></label>
        <button class="boton boton--principal" type="submit" id="btn-cambiar-pregunta">${t("acceso.cambiar_clave")}</button>
      </div>`,
  };

  $("#dialogo-contenido").innerHTML = `
    <h2>${titulo}</h2>
    <p style="color:var(--gris);font-size:.9rem">${ayuda}</p>
    <form id="form-acceso">${campos[modo]}</form>
    <p class="dialogo__cambio">
      ${modo === "entrar" ? `${t("acceso.no_cuenta")} <button id="ir-registrar">${t("acceso.creala")}</button> · <button id="ir-recuperar">${t("acceso.olvide")}</button>`
        : `<button id="ir-entrar">${t("acceso.volver")}</button>`}
    </p>`;
  $("#dialogo").hidden = false;
  activarOjosClave($("#dialogo-contenido"));
  $("#dialogo-cerrar").onclick = () => ($("#dialogo").hidden = true);
  const ir = (sel, m) => { const b = $(sel); if (b) b.onclick = () => abrirAcceso(m); };
  ir("#ir-registrar", "registrar");
  ir("#ir-entrar", "entrar");
  ir("#ir-recuperar", "recuperar");

  if (modo === "registrar") {
    const sel = $("#form-acceso select[name=pregunta]");
    preguntas.forEach((p) => {
      const o = document.createElement("option");
      o.value = p; o.textContent = p;
      sel.appendChild(o);
    });
  }

  if (modo === "recuperar") {
    const form = $("#form-acceso");
    const correoDe = () => form.querySelector("[name=correo]").value.trim();
    $("#btn-enviar-codigo").onclick = async (e) => {
      e.preventDefault();
      if (!correoDe()) return avisar(t("acceso.falta_correo"), "error");
      try {
        const res = await post("/api/recuperar/codigo", { correo: correoDe() });
        $("#paso-codigo").hidden = false;
        avisar(res.mensaje, res.enviado ? "bien" : "");
      } catch (err) { avisar(err.message, "error"); }
    };
    $("#btn-cambiar-codigo").onclick = async (e) => {
      e.preventDefault();
      const codigo = form.querySelector("[name=codigo]").value.trim();
      const clave = form.querySelector("#paso-codigo [name=clave]").value;
      try {
        const res = await post("/api/recuperar/codigo/cambiar", { correo: correoDe(), codigo, clave });
        $("#dialogo").hidden = true;
        avisar(res.mensaje, "bien");
        abrirAcceso("entrar");
      } catch (err) { avisar(err.message, "error"); }
    };
    $("#usar-pregunta").onclick = async (e) => {
      e.preventDefault();
      if (!correoDe()) return avisar(t("acceso.falta_correo2"), "error");
      try {
        const res = await post("/api/recuperar/pregunta", { correo: correoDe() });
        form.querySelector("[name=pregunta_mostrada]").value = res.pregunta;
        $("#paso-pregunta").hidden = false;
      } catch (err) { avisar(err.message, "error"); }
    };
    $("#btn-cambiar-pregunta").onclick = async (e) => {
      e.preventDefault();
      const respuesta = form.querySelector("#paso-pregunta [name=respuesta]").value;
      const clave = form.querySelector("#paso-pregunta [name=clave2]").value;
      try {
        const res = await post("/api/recuperar/pregunta/cambiar",
                               { correo: correoDe(), respuesta, clave });
        $("#dialogo").hidden = true;
        avisar(res.mensaje, "bien");
        abrirAcceso("entrar");
      } catch (err) { avisar(err.message, "error"); }
    };
    return;
  }

  $("#form-acceso").onsubmit = async (e) => {
    e.preventDefault();
    const datos = Object.fromEntries(new FormData(e.target));
    try {
      if (modo === "entrar") {
        const res = await post("/api/entrar", datos);
        token = res.token;
        localStorage.removeItem(CLAVE_SALIDA);
        localStorage.setItem(CLAVE_TOKEN, token);
        localStorage.setItem("bp777_correo", res.correo);
        localStorage.setItem("bp777_admin", res.admin ? "1" : "0");
        esAdmin = !!res.admin;
        $("#dialogo").hidden = true;
        avisar(t("acceso.bienvenido"), "bien");
        pintarSesion();
        refrescarTodo();
        refrescarRetiros();
  refrescarDepositos();
        // Al entrar, la portada deja de ser la pantalla de inicio: se baja al
        // juego para que se note el cambio y no parezca que no pasó nada.
        const jugar = $("#jugar");
        if (jugar) jugar.scrollIntoView({ behavior: "smooth", block: "start" });
        if (salaInvitada) {
          const id = salaInvitada;
          salaInvitada = "";
          await entrarASala(id);
        }
      } else {
        const res = await post("/api/registro", datos);
        if (res.verificacion_requerida) {
          // Hay correo configurado: hay que confirmar el código antes de entrar.
          avisar(res.mensaje, "bien");
          abrirVerificacion(datos.correo);
        } else {
          avisar(t("acceso.cuenta_creada"), "bien");
          abrirAcceso("entrar");
        }
      }
    } catch (err) {
      avisar(err.message, "error");
    }
  };
}

/* --- confirmar el correo al crear la cuenta --- */

function abrirVerificacion(correo) {
  $("#dialogo-contenido").innerHTML = `
    <h2>${t("acceso.confirmar_t")}</h2>
    <p style="color:var(--gris);font-size:.9rem">${t("acceso.confirmar_d", { correo })}</p>
    <form id="form-verificar">
      <label>${t("acceso.codigo")}
        <input type="text" name="codigo" inputmode="numeric" maxlength="6" placeholder="000000" required>
      </label>
      <button class="boton boton--principal" type="submit">${t("acceso.confirmar")}</button>
    </form>
    <p class="dialogo__cambio">
      <button type="button" id="verificar-reenviar">${t("acceso.reenviar")}</button> ·
      <button type="button" id="verificar-entrar">${t("acceso.ya_confirme")}</button>
    </p>`;
  $("#dialogo").hidden = false;
  activarOjosClave($("#dialogo-contenido"));
  $("#dialogo-cerrar").onclick = () => ($("#dialogo").hidden = true);
  $("#form-verificar").onsubmit = async (e) => {
    e.preventDefault();
    const codigo = e.target.querySelector("[name=codigo]").value.trim();
    try {
      const res = await post("/api/verificar", { correo, codigo });
      $("#dialogo").hidden = true;
      avisar(res.mensaje, "bien");
      abrirAcceso("entrar");
    } catch (err) { avisar(err.message, "error"); }
  };
  $("#verificar-reenviar").onclick = async () => {
    try {
      const res = await post("/api/verificar/reenviar", { correo });
      avisar(res.mensaje, res.enviado ? "bien" : "");
    } catch (err) { avisar(err.message, "error"); }
  };
  $("#verificar-entrar").onclick = () => { $("#dialogo").hidden = true; abrirAcceso("entrar"); };
}

/* --- depósitos --- */

async function refrescarDepositos() {
  const caja = $("#mis-depositos");
  if (!caja) return;
  if (!token) { caja.innerHTML = ""; return; }
  try {
    const res = await get("/api/depositos");
    if (!res.depositos.length) {
      caja.innerHTML = `<p class="ayuda">${t("deposito.sin_pagos")}</p>`;
      return;
    }
    caja.innerHTML = `
      <h3 class="tabla__titulo">${t("deposito.mis_pagos")}</h3>
      <div class="tabla-scroll"><table class="tabla">
        <thead><tr><th>${t("deposito.tabla_monto")}</th><th>${t("deposito.tabla_referencia")}</th><th>${t("deposito.tabla_dia")}</th><th>${t("deposito.tabla_estado")}</th></tr></thead>
        <tbody>${res.depositos.map((d) => `
          <tr><td>${d.importe_texto}</td><td>${d.referencia}</td><td>${d.dia}</td>
          <td><span class="etiqueta etiqueta--${d.estado}">${
            { pendiente: t("deposito.estado_pendiente"), acreditado: t("deposito.estado_acreditado"),
              rechazado: t("deposito.estado_rechazado") }[d.estado] || d.estado}</span></td></tr>`).join("")}
        </tbody></table></div>`;
  } catch (err) { /* sin sesión: no se muestra nada */ }
}

/* Recargar saldo ya no se hace a mano: el jugador declara un pago (PayPal o
   USDT) y la administración lo revisa y lo acredita. */
function abrirDeposito() {
  const sim = simboloMoneda();
  const hoy = new Date().toISOString().slice(0, 10);
  const metodos = (configRetiro && configRetiro.metodos_pago) || [];
  const opciones = metodos.length ? metodos : [
    { id: "paypal", name: "PayPal", platformAccount: [] },
    { id: "cripto", name: "USDT (cripto)", platformAccount: [] },
  ];
  // El bloque de a dónde pagar cambia según el método elegido.
  const bloqueDe = (m) => {
    const cuentas = (m && m.platformAccount) || [];
    if (!cuentas.length) return "";
    return `<div class="cuenta-pago">
      <p class="cuenta-pago__titulo">${t("deposito.paga_a_metodo", { metodo: m.name })}</p>
      ${cuentas.map((c) => `<p class="cuenta-pago__linea"><span>${c.label}</span>
        <strong class="mono">${c.value}</strong>
        <button type="button" class="boton boton--fantasma boton--mini"
                data-copiar="${c.value}">${t("deposito.copiar")}</button></p>`).join("")}
    </div>`;
  };
  $("#dialogo-contenido").innerHTML = `
    <h2>${t("deposito.titulo")}</h2>
    <div id="deposito-cuenta">${bloqueDe(opciones[0])}</div>
    <p style="color:var(--gris);font-size:.9rem">
      ${t("deposito.instrucciones", { minimo: configRetiro ? configRetiro.deposito_minimo_texto : "" })}</p>
    <form id="form-deposito">
      <label>${t("deposito.metodo")}
        <select name="metodo">
          ${opciones.map((m) => `<option value="${m.id}">${m.name}</option>`).join("")}
        </select>
      </label>
      <label>${t("deposito.monto", { moneda: sim })}
        <input type="text" name="importe" inputmode="decimal" placeholder="${sim} 100,00" required>
      </label>
      <label>${t("deposito.referencia")}
        <input type="text" name="referencia" placeholder="${t("deposito.referencia_ph")}" required>
      </label>
      <label>${t("deposito.dia")}
        <input type="text" name="dia" value="${hoy}" placeholder="AAAA-MM-DD">
      </label>
      <button class="boton boton--principal boton--alto" type="submit">${t("deposito.anotar")}</button>
    </form>`;
  $("#dialogo").hidden = false;
  activarOjosClave($("#dialogo-contenido"));
  $("#dialogo-cerrar").onclick = () => ($("#dialogo").hidden = true);
  const conectarCopiar = () =>
    $("#dialogo-contenido").querySelectorAll("[data-copiar]").forEach((b) =>
      (b.onclick = async () => {
        try { await navigator.clipboard.writeText(b.dataset.copiar); avisar(t("deposito.copiado"), "bien"); }
        catch (err) { avisar(t("deposito.copiar_manual"), "error"); }
      }));
  conectarCopiar();
  const sel = $("#form-deposito select[name=metodo]");
  sel.onchange = () => {
    const m = opciones.find((x) => x.id === sel.value) || opciones[0];
    $("#deposito-cuenta").innerHTML = bloqueDe(m);
    conectarCopiar();
  };
  $("#form-deposito").onsubmit = async (e) => {
    e.preventDefault();
    const datos = Object.fromEntries(new FormData(e.target));
    datos.pais = paisActual;
    try {
      const res = await post("/api/deposito", datos);
      $("#dialogo").hidden = true;
      avisar(res.mensaje, "bien");
      refrescarDepositos();
    } catch (err) { avisar(err.message, "error"); }
  };
}

/* --- salas --- */

let salaActual = "";
let salasDisponibles = [];
let topeSalaActual = 0;
let salaInvitada = "";

const SALAS_DESTACADAS = ["Mérida", "Carabobo", "Zulia", "Nueva Esparta"];

function pintarSalasDestacadas() {
  const caja = $("#salas-destacadas");
  if (!caja) return;
  const porNombre = new Map(salasDisponibles.map((s) => [s.nombre, s]));
  const elegidas = SALAS_DESTACADAS.map((n) => porNombre.get(n)).filter(Boolean);
  caja.innerHTML = elegidas.map((s) => {
    const destacada = s.nombre === "Zulia";
    return `<article class="lobby__card${destacada ? " lobby__card--destacada" : ""}" data-sala="${s.id}">
      <header class="lobby__card-cabecera">
        <h3>${s.nombre}</h3>
        <span class="lobby__precio">${s.precio_texto}</span>
      </header>
      <p class="lobby__modo">${nombreModo(s.modo)}</p>
      <div class="lobby__detalle">
        <span>${t("lobby.juego")}</span>
        <strong>${s.tipo_juego_texto || nombreModo(s.modo)}</strong>
      </div>
      <button class="boton boton--principal" type="button" data-sala="${s.id}">${t("lobby.entrar", { sala: s.nombre })}</button>
    </article>`;
  }).join("");
  caja.querySelectorAll("button[data-sala]").forEach((b) =>
    (b.onclick = async () => {
      await entrarASala(b.dataset.sala);
      const destino = document.getElementById("jugar");
      if (destino) destino.scrollIntoView({ behavior: "smooth", block: "start" });
    }));
  const vivo = $("#lobby-en-vivo");
  if (vivo) vivo.textContent = t("lobby.en_vivo", { n: salasDisponibles.length });
}

async function cargarSalas() {
  const caja = $("#lista-salas");
  if (!caja) return;
  try {
    const res = await get("/api/salas");
    salasDisponibles = res.salas;
    caja.innerHTML = salasDisponibles.map((s) => s.es_evento
      ? `<button class="sala-tarjeta sala-tarjeta--evento ${s.id === salaActual ? "sala-tarjeta--activa" : ""}"
                 data-sala="${s.id}">
           <span class="sala-tarjeta__etiqueta">${t("salas.evento_etiqueta")}</span>
           <div class="sala-tarjeta__nombre">${s.nombre}</div>
           <div class="sala-tarjeta__modo">${nombreModo(s.modo)}</div>
           <div class="sala-tarjeta__precio">${t("mesa.carton_precio", { precio: s.precio_texto })}</div>
           <div class="sala-tarjeta__dueno">${t("salas.evento_pie")}</div>
         </button>`
      : `<button class="sala-tarjeta ${s.es_trabajo ? "sala-tarjeta--trabajo" : ""} ${s.id === salaActual ? "sala-tarjeta--activa" : ""}"
                 data-sala="${s.id}">
           ${s.es_trabajo ? `<span class="sala-tarjeta__etiqueta sala-tarjeta__etiqueta--trabajo">${t("salas.trabajo_etiqueta")}</span>` : ""}
           <div class="sala-tarjeta__nombre">${s.nombre}</div>
           <div class="sala-tarjeta__modo">${nombreModo(s.modo)}</div>
           <div class="sala-tarjeta__precio">${t("mesa.carton_precio", { precio: s.precio_texto })}</div>
           ${s.es_de_jugador ? `<div class="sala-tarjeta__dueno">${t("salas.de_jugador", { dueno: s.dueno })}</div>`
                             : `<div class="sala-tarjeta__dueno">${t("salas.de_casa")}</div>`}
           ${s.tipo_juego === "carton_lleno"
             ? `<div class="sala-tarjeta__carton-lleno">${t("salas.carton_lleno_etiqueta")}</div>` : ""}
           ${s.reparte_varios_puestos
             ? `<div class="sala-tarjeta__dueno">${t("salas.tres_premios_etiqueta", { pcts: s.premios_pct.join(" / ") })}</div>` : ""}
           ${s.es_trabajo ? `<div class="sala-tarjeta__dueno">${t("salas.trabajo_pie")}</div>` : ""}
           ${s.max_cartones > 0
             ? `<div class="sala-tarjeta__dueno">${t("salas.max_cartones", { n: s.max_cartones })}</div>`
             : ""}
         </button>`).join("");
    caja.querySelectorAll("[data-sala]").forEach((b) =>
      (b.onclick = () => entrarASala(b.dataset.sala)));
    const evento = salasDisponibles.find((s) => s.es_evento);
    pintarEvento(evento ? evento.id : "");
    pintarSalasDestacadas();
    // Enlace exclusivo: ?sala=<id> entra directo a esa sala, aunque sea privada
    // (las privadas no salen en el listado; el id es el secreto del enlace).
    const invitada = new URLSearchParams(location.search).get("sala");
    if (invitada) {
      if (!token) {
        // Sin sesión: se pide entrar y, al hacerlo, se entra a la sala del enlace.
        salaInvitada = invitada;
        abrirAcceso("entrar");
        return;
      }
      await entrarASala(invitada);
      return;
    }
    if (!salaActual && salasDisponibles.length) {
      await entrarASala(salasDisponibles[0].id);
    }
  } catch (err) { /* sin salas aún */ }
}

/* El evento Lago de Maracaibo: aforo, bote y premios por puesto. */
async function pintarEvento(salaId) {
  const caja = $("#evento-info");
  if (!caja) return;
  if (!salaId) { caja.innerHTML = ""; return; }
  try {
    const e = await get("/api/evento");
    const premios = (e.premios || []).map((p) => `
      <div class="premio">
        <div class="premio__puesto">${nombrePuesto(p.puesto)}</div>
        <div class="premio__importe">${p.premio_texto}</div>
        <div class="premio__pct">${t("torneo.del_bote", { pct: p.pct_texto })}</div>
      </div>`).join("");
    caja.innerHTML = `
      <div class="evento">
        <div class="evento__cabecera">
          <h3 class="evento__titulo">${e.nombre}</h3>
          <span class="evento__aforo ${e.llena ? "evento__aforo--lleno" : ""}">
            ${e.llena ? t("torneo.aforo_completo")
              : t("torneo.jugadores", { n: e.jugadores, aforo: e.aforo || "∞" })}
          </span>
        </div>
        <p class="evento__cuenta" id="evento-cuenta" hidden></p>
        <p class="evento__bote">${t("torneo.bote", { precio: e.precio_texto, bote: e.bote_texto })}</p>
        <div class="evento__premios">${premios || `<p class="ayuda">${t("torneo.sin_premios")}</p>`}</div>
      </div>`;
    fijarCuentaEvento(e.fecha_partida, e.hora_partida);
  } catch (err) { caja.innerHTML = ""; }
}

/* La cuenta atrás del evento: va en la cabecera de la sala de Lago de Maracaibo.
   Se calcula una vez el momento de inicio y un reloj global la refresca cada
   segundo, aunque la cabecera se vuelva a dibujar. */
let marcaEvento = NaN;
let textoEvento = "";

function fijarCuentaEvento(fecha, hora) {
  marcaEvento = marcaDe(fecha, hora);
  textoEvento = [fecha, hora].filter(Boolean).join(" ");
  refrescarCuentaEvento();
}

function refrescarCuentaEvento() {
  const caja = $("#evento-cuenta");
  if (!caja) return;
  if (Number.isFinite(marcaEvento)) {
    const segundos = Math.max(0, Math.round(marcaEvento - Date.now() / 1000));
    if (segundos <= 0) {
      caja.textContent = t("cuenta.ya");
      caja.classList.add("evento__cuenta--ya");
      return;
    }
    caja.classList.remove("evento__cuenta--ya");
    const h = Math.floor(segundos / 3600);
    const m = String(Math.floor((segundos % 3600) / 60)).padStart(2, "0");
    const s = String(segundos % 60).padStart(2, "0");
    const tiempo = h > 0 ? `${h}:${m}:${s}` : `${m}:${s}`;
    caja.textContent = t("cuenta.empieza", { tiempo });
    caja.hidden = false;
  } else if (textoEvento) {
    caja.textContent = t("torneo.se_juega", { cuando: textoEvento });
    caja.hidden = false;
  } else {
    caja.hidden = true;
  }
}

setInterval(refrescarCuentaEvento, 1000);

function nombrePuesto(n) {
  return t("puesto." + n) || n + "º";
}

function nombreModo(modo) {
  const clave = "modo." + modo;
  const nombre = t(clave);
  return nombre === clave ? modo : nombre;
}

async function entrarASala(id) {
  try {
    const res = await post("/api/sala/entrar", { sala: id });
    salaActual = id;
    topeSalaActual = res.partida ? (res.partida.max_cartones || 0) : 0;
    document.querySelectorAll("[data-sala]").forEach((b) =>
      b.classList.toggle("sala-tarjeta--activa", b.dataset.sala === id));
    const sala = salasDisponibles.find((s) => s.id === id);
    const nombreArriba = $("#nombre-sala-actual");
    if (nombreArriba) {
      nombreArriba.textContent = (res.partida && res.partida.sala_nombre) || (sala ? sala.nombre : "");
    }
    carton = null;
    const caja = $("#carton-jugador");
    if (caja) caja.innerHTML = `<p class="vacio">${t("mesa.sin_carton")}</p>`;
    const botonBingo = $("#btn-bingo");
    if (botonBingo) botonBingo.disabled = true;
    ajustarSelectorCartones();
    refrescarPartida();
  } catch (err) { avisar(err.message, "error"); }
}

/* El selector de cartones nunca ofrece más de los que permite la sala. */
function ajustarSelectorCartones() {
  const select = $("#cuantos-cartones");
  if (!select) return;
  const sala = salasDisponibles.find((s) => s.id === salaActual);
  // Si la sala no está en el listado (enlace privado), se usa el tope que
  // devolvió el servidor al entrar.
  const tope = sala && sala.max_cartones > 0 ? Math.min(sala.max_cartones, 10)
    : (topeSalaActual > 0 ? Math.min(topeSalaActual, 10) : 10);
  select.querySelectorAll("option").forEach((o) => {
    o.disabled = parseInt(o.value, 10) > tope;
  });
  if (parseInt(select.value, 10) > tope) select.value = String(tope);
}

/* El enlace exclusivo de una sala: lleva su id para entrar directo. */
function enlaceDeSala(id) {
  return `${location.origin}${location.pathname}?sala=${encodeURIComponent(id)}`;
}

async function copiarEnlaceSala(id) {
  const enlace = enlaceDeSala(id);
  try {
    await navigator.clipboard.writeText(enlace);
    avisar(t("salas.enlace_copiado"), "bien");
  } catch (err) {
    // Sin permiso de portapapeles (o sin HTTPS): se muestra para copiar a mano.
    prompt(t("salas.copiar_manual"), enlace);
  }
}

async function cargarMisSalas() {
  const caja = $("#tabla-mis-salas");
  if (!caja) return;
  if (!token) { caja.innerHTML = `<p class="ayuda">${t("salas.entra_crear")}</p>`; return; }
  try {
    const res = await get("/api/mis-salas");
    const g = res.ganancias;
    const p = $("#ganancias-pastilla");
    if (p) p.textContent = t("salas.ganas", { monto: g.anfitrion_texto });
    if (!res.salas.length) {
      caja.innerHTML = `<p class="ayuda">${t("salas.sin_salas")}</p>`;
      return;
    }
    caja.innerHTML = `
      <div class="tabla-scroll"><table class="tabla">
        <thead><tr><th>${t("salas.tabla_sala")}</th><th>${t("salas.tabla_modo")}</th><th>${t("salas.tabla_carton")}</th><th>${t("salas.tabla_partidas")}</th>
          <th>${t("salas.tabla_botes")}</th><th>${t("salas.tabla_ganado")}</th><th></th></tr></thead>
        <tbody>${res.salas.map((s) => `
          <tr><td><strong>${s.nombre}</strong>${s.es_trabajo
                ? `<br><span class="sala-tarjeta__etiqueta sala-tarjeta__etiqueta--trabajo">${t("salas.trabajo_etiqueta")}</span>` : ""}<br>
                <span class="ayuda">${s.publica ? t("salas.publica_corta") : t("salas.privada_corta")}</span>${s.reparte_varios_puestos
                ? `<br><span class="ayuda">${t("salas.tres_premios_etiqueta", { pcts: s.premios_pct.join(" / ") })}</span>` : ""}</td>
          <td>${nombreModo(s.modo)}</td>
          <td>${s.precio_texto}</td><td>${g.partidas}</td><td>${g.botes_texto}</td>
          <td><strong>${g.anfitrion_texto}</strong></td>
          <td class="acciones-celda">
            ${s.es_trabajo ? `<button class="boton boton--fantasma boton--mini"
                    data-trabajo="${s.id}" data-tipo="${s.tipo_juego}"
                    data-precio="${s.precio_texto}">${t("salas.trabajo_config")}</button>` : ""}
            <button class="boton boton--fantasma boton--mini"
                    data-enlace="${s.id}">${t("salas.copiar_enlace")}</button>
            <button class="boton boton--fantasma boton--mini"
                    data-cerrar="${s.id}">${t("salas.cerrar")}</button></td></tr>`).join("")}
        </tbody></table></div>
      <p class="ayuda">${t("salas.pie", { pct: g.comision_pct, ganado: g.anfitrion_texto, botes: g.botes_texto })}</p>`;
    caja.querySelectorAll("[data-enlace]").forEach((b) =>
      (b.onclick = () => copiarEnlaceSala(b.dataset.enlace)));
    caja.querySelectorAll("[data-trabajo]").forEach((b) =>
      (b.onclick = () => abrirTrabajo(b.dataset.trabajo, b.dataset.tipo, b.dataset.precio)));
    caja.querySelectorAll("[data-cerrar]").forEach((b) =>
      (b.onclick = async () => {
        if (!confirm(t("salas.confirmar_cerrar"))) return;
        try {
          await post("/api/sala/cerrar", { sala: b.dataset.cerrar });
          avisar(t("salas.cerrada"), "bien");
          cargarMisSalas();
          cargarSalas();
        } catch (err) { avisar(err.message, "error"); }
      }));
  } catch (err) { /* sin sesión */ }
}

/* El dueño de una sala de trabajo decide el juego y el precio del cartón. */
function abrirTrabajo(id, tipo, precio) {
  const caja = $("#dialogo-trabajo");
  if (!caja) return;
  const form = $("#form-trabajo");
  form.sala.value = id;
  if (tipo) form.tipo_juego.value = tipo;
  if (precio) form.precio.value = precio;
  caja.hidden = false;
}

/* --- juego --- */

async function refrescarPartida() {
  try {
    const p = await get("/api/partida");
    $("#estado-partida").textContent =
      p.estado === "vendiendo" ? t("mesa.vendiendo")
      : p.estado === "jugando" ? t("mesa.en_juego") : t("mesa.terminada");
    $("#precio-carton").textContent = t("mesa.carton_precio", { precio: formatear(p.precio_carton) });
    $("#contador-bolas").textContent = t("mesa.bolas_sacadas", { n: p.bolas_sacadas.length });
    const aviso = $("#aviso-carton-lleno");
    if (aviso) aviso.hidden = p.tipo_juego !== "carton_lleno";
    pintarBolas(p.bolas_sacadas);
    pintarOponentes(p.a_cuanto_estan);
    pintarAnuncioGanadores(p.ganadores, p.estado);
    const mio = (p.a_cuanto_estan || []).find(
      (f) => f.jugador === (localStorage.getItem("bp777_correo") || ""));
    refrescarCercania(mio ? mio.faltan : null);
    pintarCuentaAtras(p.fecha_partida, p.hora_partida);
    const botonBola = $("#btn-bola");
    botonBola.disabled = !token || p.estado === "terminada";
    if (p.ganador) $("#estado-partida").textContent = t("mesa.gano", { nombre: p.ganador });
  } catch (err) {
    $("#estado-partida").textContent = t("mesa.sin_conexion");
  }
}

function letraDeBola(n) {
  if (n <= 15) return "b";
  if (n <= 30) return "i";
  if (n <= 45) return "n";
  if (n <= 60) return "g";
  return "o";
}

// Voz en español: canta la bolita que sale ("B, 12").
let ultimaBolaCantada;
function cantarBola(n) {
  if (!window.speechSynthesis || window.vozActivada === false) return;
  const u = new SpeechSynthesisUtterance(letraDeBola(n).toUpperCase() + ", " + n);
  u.lang = "es-VE";
  u.rate = 0.95;
  try {
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(u);
  } catch (e) {}
}

function pintarBolas(bolas) {
  const caja = $("#bolas-sacadas");
  caja.innerHTML = "";
  bolas.slice(-14).forEach((n) => {
    const s = document.createElement("span");
    s.textContent = n;
    s.className = "bola-sacada--" + letraDeBola(n);
    caja.appendChild(s);
  });
  const ultima = $("#ultima-bola");
  ultima.classList.remove("bola--b", "bola--i", "bola--n", "bola--g", "bola--o");
  if (bolas.length) {
    const n = bolas[bolas.length - 1];
    ultima.textContent = n;
    ultima.classList.add("bola--" + letraDeBola(n));
    ultima.classList.remove("bola--nueva");
    void ultima.offsetWidth;
    ultima.classList.add("bola--nueva");
    if (ultimaBolaCantada === undefined) {
      ultimaBolaCantada = n; // primera carga: no cantar
    } else if (n !== ultimaBolaCantada) {
      ultimaBolaCantada = n;
      cantarBola(n);
    }
  }
}

async function refrescarSaldo() {
  const linea = $("#cartas-gratis-linea");
  if (!token) {
    $("#saldo").textContent = formatear(0);
    if (linea) linea.hidden = true;
    return;
  }
  try {
    const s = await get("/api/saldo");
    $("#saldo").textContent = s.saldo_texto;
    // Las cartas gratis por referidos no son dinero: se muestran aparte y no
    // cambian el saldo ni la billetera.
    if (linea) {
      const n = Number(s.cartones_gratis || 0);
      linea.hidden = false;
      linea.textContent = t("mesa.cartas_gratis", { n });
    }
  } catch (err) { /* sin sesión válida */ }
}

async function refrescarHistorial() {
  if (!token) { $("#historial").innerHTML = `<li class="vacio">${t("mesa.sin_movimientos")}</li>`; return; }
  try {
    const h = await get("/api/historial");
    const lista = $("#historial");
    if (!h.movimientos.length) { lista.innerHTML = `<li class="vacio">${t("mesa.sin_movimientos")}</li>`; return; }
    lista.innerHTML = "";
    h.movimientos.slice().reverse().forEach((m) => {
      const li = document.createElement("li");
      const signo = m.centimos > 0 ? "mas" : "menos";
      const nombre = t("mov." + m.tipo);
      li.innerHTML = `<span>${nombre === "mov." + m.tipo ? m.tipo : nombre}</span>
        <span class="${signo}">${m.centimos > 0 ? "+" : ""}${formatear(m.centimos)}</span>`;
      lista.appendChild(li);
    });
  } catch (err) { /* nada */ }
}

function formatear(centimos) {
  const negativo = centimos < 0;
  const n = Math.abs(centimos);
  // Mismo formato que el servidor (nucleo/money.a_texto): punto para los miles,
  // coma para los decimales y dígitos latinos. Así los importes que llegan ya
  // formateados y los que pinta el navegador nunca se contradicen.
  const entero = String(Math.floor(n / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const resto = String(n % 100).padStart(2, "0");
  return (negativo ? "-" : "") + simboloMoneda() + " " + entero + "," + resto;
}

function refrescarTodo() {
  refrescarPartida();
  refrescarSaldo();
  refrescarHistorial();
  refrescarRetiros();
  refrescarDepositos();
  refrescarBilletera();
  cargarMisSalas();
  cargarReferidos();
  cargarEstadisticas();
  cargarTorneo();
  cargarGanadores();
}

/* --- escaparate de ganadores recientes (portada) --- */

function haceCuanto(segundos) {
  if (!segundos) return t("ganadores.ahora");
  const s = Math.max(0, Math.floor(Date.now() / 1000 - segundos));
  if (s < 60) return t("ganadores.ahora");
  const m = Math.floor(s / 60);
  if (m < 60) return t("ganadores.hace_min", { n: m });
  const h = Math.floor(m / 60);
  if (h < 24) return t("ganadores.hace_hora", { n: h });
  return t("ganadores.hace_dia", { n: Math.floor(h / 24) });
}

async function cargarGanadores() {
  const caja = $("#portada-ganadores");
  const lista = $("#lista-ganadores");
  if (!caja || !lista) return;
  try {
    const d = await get("/api/ganadores");
    const filas = d.ganadores || [];
    if (!filas.length) { caja.hidden = true; return; }
    lista.innerHTML = filas.map((g) => `
      <li class="ganador">
        <span class="ganador__medalla" aria-hidden="true">🏆</span>
        <span class="ganador__quien">${g.nombre}</span>
        <span class="ganador__sala">${g.sala ? t("ganadores.en_sala", { sala: g.sala }) : ""}</span>
        <span class="ganador__premio">${g.premio_texto}</span>
        <span class="ganador__cuando">${haceCuanto(g.cuando)}</span>
      </li>`).join("");
    caja.hidden = false;
  } catch (err) { /* si falla, el escaparate no se muestra */ }
}

/* --- billetera de cripto: se conecta y se firma un mensaje --- */

let mensajeBilletera = "";

async function refrescarBilletera() {
  const estado = $("#billetera-estado");
  if (!estado) return;
  if (!token) {
    estado.textContent = t("billetera.entra");
    $("#billetera-form").hidden = true;
    $("#billetera-vinculada").hidden = true;
    $("#billetera-entrar").hidden = false;
    return;
  }
  $("#billetera-entrar").hidden = true;
  try {
    const r = await get("/api/billetera");
    const b = r.billetera;
    if (b && b.configurada) {
      const red = (r.redes && r.redes[b.red]) || b.red;
      estado.textContent = t("billetera.vinculada_a", { direccion: acortar(b.direccion), red });
      $("#billetera-form").hidden = true;
      $("#billetera-vinculada").hidden = false;
    } else {
      estado.textContent = t("billetera.sin_vincular");
      $("#billetera-form").hidden = false;
      $("#billetera-vinculada").hidden = true;
      $("#billetera-paso2").hidden = true;
      $("#btn-billetera-desafio").hidden = false;
      const manual = $("#billetera-manual");
      if (manual) manual.hidden = true;
      $("#btn-billetera-firmar").hidden = true;
      const abrir = $("#billetera-abrir");
      if (abrir) abrir.hidden = true;
      const elegirCaja = $("#billetera-elegir");
      if (elegirCaja) elegirCaja.hidden = true;
    }
  } catch (err) {
    estado.textContent = "";
  }
}

function acortar(direccion) {
  if (!direccion || direccion.length <= 14) return direccion || "";
  return direccion.slice(0, 8) + "…" + direccion.slice(-6);
}

function conectarBilletera() {
  const pedirDesafio = $("#btn-billetera-desafio");
  if (!pedirDesafio) return;

  // --- Descubrimiento de billeteras ---
  // MetaMask, Coinbase, Rabby, Trust, OKX… se anuncian por su cuenta con el
  // estándar EIP-6963, así que se listan todas aunque convivan en el navegador.
  const elegir = $("#billetera-elegir");
  const anunciadas = [];
  window.addEventListener("eip6963:announceProvider", (e) => {
    const d = e.detail;
    if (!d || !d.provider || !d.info) return;
    if (anunciadas.some((x) => x.uuid === d.info.uuid)) return;
    anunciadas.push({ uuid: d.info.uuid, nombre: d.info.name,
                      icono: d.info.icon, provider: d.provider, red: "evm" });
    if (elegir && !elegir.hidden) pintarOpciones();
  });
  window.dispatchEvent(new Event("eip6963:requestProvider"));

  // Todas las billeteras que se pueden usar aquí: las anunciadas, la inyectada
  // de siempre (navegadores viejos) y Phantom para Solana.
  function billeterasDisponibles() {
    const lista = [...anunciadas];
    if (!lista.length && window.ethereum && window.ethereum.request) {
      const e = window.ethereum;
      const nombre = (e.isMetaMask && "MetaMask") || (e.isCoinbaseWallet && "Coinbase Wallet")
        || (e.isRabby && "Rabby") || (e.isTrust && "Trust Wallet")
        || (e.isOKExWallet && "OKX Wallet") || "Billetera del navegador";
      lista.push({ uuid: "inyectada", nombre, icono: "", provider: e, red: "evm" });
    }
    const sol = window.phantom?.solana
      || (window.solana && window.solana.isPhantom ? window.solana : null);
    if (sol && sol.signMessage) {
      lista.push({ uuid: "phantom", nombre: "Phantom", icono: "", provider: sol, red: "solana" });
    }
    return lista;
  }

  function hayBilletera() { return billeterasDisponibles().length > 0; }

  function pintarOpciones() {
    const caja = $("#billetera-opciones");
    if (!caja) return;
    const lista = billeterasDisponibles();
    caja.innerHTML = lista.map((b, i) => `
      <button class="boton boton--principal" type="button" data-billetera="${i}">
        ${b.icono ? `<img src="${b.icono}" alt="" width="20" height="20" style="vertical-align:middle;margin-right:.4rem">` : ""}${b.nombre}
      </button>`).join("");
    caja.querySelectorAll("[data-billetera]").forEach((btn) =>
      (btn.onclick = () => firmarYElegir(lista[Number(btn.dataset.billetera)])));
  }

  // Conecta y firma el mensaje con la billetera elegida.
  // Devuelve {direccion, firma, red} o null.
  async function firmarConBilletera(billetera) {
    if (!billetera) return null;
    const { provider, red } = billetera;
    let direccion;
    let firma;
    if (red === "evm") {
      const cuentas = await provider.request({ method: "eth_requestAccounts" });
      direccion = cuentas && cuentas[0];
      if (!direccion) { avisar(t("billetera.sin_cuenta"), "error"); return null; }
      firma = await provider.request({
        method: "personal_sign",
        params: [mensajeBilletera, direccion],
      });
    } else {
      const resp = await provider.connect();
      direccion = (resp && resp.publicKey ? resp.publicKey : provider.publicKey).toString();
      if (!direccion) { avisar(t("billetera.sin_cuenta"), "error"); return null; }
      const firmado = await provider.signMessage(new TextEncoder().encode(mensajeBilletera), "utf8");
      firma = "0x" + Array.from(firmado.signature, (b) => b.toString(16).padStart(2, "0")).join("");
    }
    $("#billetera-direccion").value = direccion;
    $("#billetera-firma").value = firma;
    return { direccion, firma, red };
  }

  async function firmarYElegir(billetera) {
    try {
      const firmado = await firmarConBilletera(billetera);
      if (firmado) await enviarBilletera(firmado.direccion, firmado.firma, firmado.red);
    } catch (err) { avisar(err.message || t("billetera.cancelo"), "error"); }
  }


  async function enviarBilletera(direccion, firma, red) {
    if (!direccion) return avisar(t("billetera.falta_direccion"), "error");
    if (!firma) return avisar(t("billetera.falta_firma"), "error");
    try {
      const r = await post("/api/billetera", { direccion, firma, red });
      avisar(r.mensaje || t("billetera.lista"), "bien");
      $("#billetera-direccion").value = "";
      $("#billetera-firma").value = "";
      refrescarBilletera();
    } catch (err) { avisar(err.message, "error"); }
  }

  // En el teléfono no hay billetera dentro del navegador: se ofrecen enlaces
  // que abren la app dentro de MetaMask/Phantom, donde sí se conecta sola.
  function esMovil() {
    return /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent || "");
  }

  function enlacesDeBilletera() {
    const destino = location.href.split("#")[0];
    const sinProtocolo = destino.replace(/^https?:\/\//, "");
    const mm = `https://metamask.app.link/dapp/${sinProtocolo}`;
    const ph = `https://phantom.app/ul/browse/${encodeURIComponent(destino)}?ref=${encodeURIComponent(location.origin)}`;
    return { mm, ph };
  }

  function mostrarEnlacesSiHaceFalta() {
    const caja = $("#billetera-abrir");
    if (!caja) return;
    const mostrar = !hayBilletera() && esMovil();
    caja.hidden = !mostrar;
    // En el teléfono el camino a mano (copiar y pegar) no tiene sentido: se
    // ofrecen solo los enlaces que abren la web dentro de la billetera.
    const manual = $("#billetera-manual");
    if (manual && mostrar) manual.hidden = true;
    if (!mostrar) return;
    const { mm, ph } = enlacesDeBilletera();
    const a = $("#btn-abrir-metamask");
    const b = $("#btn-abrir-phantom");
    if (a) a.href = mm;
    if (b) b.href = ph;
  }

  // Ofrece elegir billetera; con una sola, firma directamente.
  async function conectarConAlguna() {
    const lista = billeterasDisponibles();
    if (lista.length === 1) return firmarYElegir(lista[0]);
    if (lista.length > 1) {
      if (elegir) elegir.hidden = false;
      pintarOpciones();
      return null;
    }
    mostrarEnlacesSiHaceFalta();
    return null;
  }

  pedirDesafio.onclick = async () => {
    if (!token) return abrirAcceso("entrar");
    try {
      // Con billetera en el navegador se conecta y firma de una sola vez, sin
      // más pasos: el jugador solo confirma en su billetera.
      const hay = hayBilletera();
      const r = await post("/api/billetera/desafio", {});
      mensajeBilletera = r.mensaje;
      $("#billetera-mensaje").value = r.mensaje;
      $("#billetera-paso2").hidden = false;
      pedirDesafio.hidden = true;
      // Si hay billetera, el camino es de un toque: solo el botón de firmar.
      // Sin billetera, se muestra el camino a mano (copiar y pegar).
      $("#btn-billetera-firmar").hidden = !hay;
      const manual = $("#billetera-manual");
      if (manual) manual.hidden = hay;
      const instr = $("#billetera-instrucciones");
      if (instr) instr.textContent = t(hay ? "billetera.confirma" : "billetera.instrucciones");
      await conectarConAlguna();
    } catch (err) { avisar(err.message || t("billetera.cancelo"), "error"); }
  };

  mostrarEnlacesSiHaceFalta();

  const entrar = $("#btn-billetera-entrar");
  if (entrar) entrar.onclick = () => abrirAcceso("entrar");

  $("#btn-billetera-copiar").onclick = async () => {
    try {
      await navigator.clipboard.writeText(mensajeBilletera);
      avisar(t("billetera.copiado"), "bien");
    } catch (err) {
      prompt(t("billetera.copiar_manual"), mensajeBilletera);
    }
  };

  $("#btn-billetera-firmar").onclick = async () => {
    try {
      const lista = billeterasDisponibles();
      if (lista.length === 1) return firmarYElegir(lista[0]);
      return conectarConAlguna();
    } catch (err) { avisar(err.message || t("billetera.cancelo"), "error"); }
  };

  $("#btn-billetera-enviar").onclick = async () => {
    if (!token) return abrirAcceso("entrar");
    await enviarBilletera($("#billetera-direccion").value.trim(),
                          $("#billetera-firma").value.trim(), "");
  };

  $("#btn-billetera-borrar").onclick = async () => {
    if (!token) return;
    try {
      const r = await post("/api/billetera/borrar", {});
      avisar(r.mensaje || t("billetera.borrada"), "bien");
      refrescarBilletera();
    } catch (err) { avisar(err.message, "error"); }
  };
}

/* --- referidos: invita y gana --- */

async function cargarReferidos() {
  const caja = $("#tabla-referidos");
  if (!caja) return;
  const codigo = $("#referidos-codigo");
  const enlace = $("#referidos-enlace");
  const pie = $("#referidos-pie");
  const pastilla = $("#referidos-pastilla");
  const reglaPadrino = $("#referidos-regla-padrino");
  const tarjetaBilletera = $("#billetera-referidos");
  const cartasBilletera = $("#billetera-cartas-gratis");
  if (!token) {
    if (codigo) codigo.textContent = "—";
    if (enlace) enlace.textContent = "—";
    if (pie) pie.textContent = t("referidos.entra");
    if (reglaPadrino) reglaPadrino.hidden = true;
    if (tarjetaBilletera) tarjetaBilletera.hidden = true;
    caja.innerHTML = "";
    return;
  }
  try {
    const r = await get("/api/referidos");
    if (tarjetaBilletera) tarjetaBilletera.hidden = false;
    if (cartasBilletera) cartasBilletera.textContent = String(r.cartones_gratis || 0);
    if (codigo) codigo.textContent = r.codigo || "—";
    if (enlace) enlace.textContent = r.codigo
      ? `${location.origin}${location.pathname}?amigo=${encodeURIComponent(r.codigo)}#registro`
      : "—";
    if (pastilla) pastilla.textContent = t("referidos.pastilla", { n: r.cartones_gratis || 0 });
    if (pie) pie.textContent = t("referidos.pie", {
      invitados: r.invitados, cartones: r.cartones_gratis || 0, max: r.max_por_dia,
    });
    if (reglaPadrino) {
      reglaPadrino.hidden = !r.exige_padrino_activo;
      reglaPadrino.textContent = t("referidos.regla_padrino");
    }
    if (!r.detalle.length) {
      caja.innerHTML = `<p class="ayuda">${t("referidos.sin_cartas")}</p>`;
      return;
    }
    caja.innerHTML = `
      <div class="tabla-scroll"><table class="tabla">
        <thead><tr><th>${t("referidos.tabla_amigo")}</th><th>${t("referidos.tabla_partida")}</th><th>${t("referidos.tabla_cuando")}</th></tr></thead>
        <tbody>${r.detalle.map((d) => `
          <tr><td>${d.invitado}</td><td>${d.partida}</td><td>${formatearFecha(d.cuando)}</td></tr>`).join("")}
        </tbody></table></div>`;
  } catch (err) { /* sin sesión */ }
}

function formatearFecha(cuando) {
  if (!cuando) return "—";
  try {
    return new Date(cuando * 1000).toLocaleString(localeDeIdioma());
  } catch (err) { return "—"; }
}

/* --- estadísticas del jugador --- */

async function cargarEstadisticas() {
  const caja = $("#mis-stats");
  if (!caja) return;
  if (!token) {
    caja.innerHTML = `<p class="vacio">${t("stats.entra_ver")}</p>`;
    $("#tabla-ranking").innerHTML = `<p class="vacio">${t("stats.entra_ranking")}</p>`;
    return;
  }
  try {
    const e = await get("/api/estadisticas");
    const j = e.jugador;
    const netoClase = j.neto >= 0 ? "mas" : "menos";
    caja.innerHTML = `
      <div class="stat"><span class="stat__numero">${j.cartones}</span><span class="stat__texto">${t("stats.cartones")}</span></div>
      <div class="stat"><span class="stat__numero">${j.partidas}</span><span class="stat__texto">${t("stats.partidas")}</span></div>
      <div class="stat"><span class="stat__numero">${j.premios_ganados}</span><span class="stat__texto">${t("stats.premios")}</span></div>
      <div class="stat"><span class="stat__numero">${j.total_ganado_texto}</span><span class="stat__texto">${t("stats.ganado")}</span></div>
      <div class="stat"><span class="stat__numero">${j.total_apostado_texto}</span><span class="stat__texto">${t("stats.apostado")}</span></div>
      <div class="stat"><span class="stat__numero ${netoClase}">${j.neto_texto}</span><span class="stat__texto">${t("stats.neto")}</span></div>`;
    $("#estadisticas-pastilla").textContent = j.puesto
      ? t("stats.puesto", { n: j.puesto }) : t("stats.sin_premios");

    const filas = e.ranking || [];
    const tabla = $("#tabla-ranking");
    if (!filas.length) {
      tabla.innerHTML = `<p class="vacio">${t("stats.sin_ganadores")}</p>`;
      return;
    }
    tabla.innerHTML = `
      <table class="tabla">
        <thead><tr><th>#</th><th>${t("stats.tabla_jugador")}</th><th>${t("stats.tabla_premios")}</th><th>${t("stats.tabla_ganado")}</th></tr></thead>
        <tbody>${filas.map((f) => `
          <tr class="${f.correo === j.correo ? "tabla__yo" : ""}">
            <td>${f.puesto}</td><td>${f.correo}</td><td>${f.premios}</td>
            <td>${f.ganado_texto}</td>
          </tr>`).join("")}</tbody>
      </table>`;
  } catch (err) { /* sin sesión válida */ }
}

/* --- torneo del día --- */

async function cargarTorneo() {
  const caja = $("#torneo-info");
  if (!caja) return;
  try {
    const e = await get("/api/evento");
    if (!e || e.activa === false || !e.nombre) {
      caja.innerHTML = `<p class="vacio">${t("torneo.sin_torneo")}</p>`;
      $("#torneo-pastilla").textContent = "—";
      return;
    }
    const premios = (e.premios || []).map((p) => `
      <div class="premio">
        <div class="premio__puesto">${nombrePuesto(p.puesto)}</div>
        <div class="premio__importe">${p.premio_texto}</div>
        <div class="premio__pct">${t("torneo.del_bote", { pct: p.pct_texto })}</div>
      </div>`).join("");
    caja.innerHTML = `
      <div class="evento">
        <div class="evento__cabecera">
          <h3 class="evento__titulo">${e.nombre}</h3>
          <span class="evento__aforo ${e.llena ? "evento__aforo--lleno" : ""}">
            ${e.llena ? t("torneo.aforo_completo")
              : t("torneo.jugadores", { n: e.jugadores, aforo: e.aforo || "∞" })}
          </span>
        </div>
        <p class="evento__bote">${t("torneo.bote", { precio: e.precio_texto, bote: e.bote_texto })}</p>
        <div class="evento__premios">${premios || `<p class="ayuda">${t("torneo.sin_premios")}</p>`}</div>
      </div>`;
    $("#torneo-pastilla").textContent = e.llena ? t("torneo.aforo_completo") : t("torneo.plazas");
  } catch (err) {
    caja.innerHTML = `<p class="vacio">${t("torneo.sin_torneo")}</p>`;
  }
}

/* --- acciones --- */

function conectarPortada() {
  const entrar = $("#portada-entrar");
  const crear = $("#portada-crear");
  const seguir = $("#portada-seguir");
  if (entrar) entrar.onclick = () => abrirAcceso("entrar");
  if (crear) crear.onclick = () => abrirAcceso("registrar");
  if (seguir) seguir.onclick = () => {
    const jugar = $("#jugar");
    if (jugar) jugar.scrollIntoView({ behavior: "smooth" });
  };
}

function conectarBotones() {
  const botonBilletera = $("#boton-billetera");
  if (botonBilletera) {
    botonBilletera.onclick = () => {
      const seccion = $("#billetera");
      if (seccion) seccion.scrollIntoView({ behavior: "smooth", block: "start" });
    };
  }

  // Enlace del vídeo de la billetera: se copia de un toque para verlo fuera.
  const botonCopiarEnlace = $("#btn-copiar-enlace-billetera");
  if (botonCopiarEnlace) {
    botonCopiarEnlace.onclick = async () => {
      const enlace = $("#billetera-video-url");
      const url = enlace ? enlace.href : "";
      if (!url) return;
      try {
        await navigator.clipboard.writeText(url);
        avisar(t("billetera.enlace_copiado"), "bien");
      } catch (err) {
        // Sin permiso de portapapeles (o sin HTTPS): se muestra para copiar a mano.
        prompt(t("billetera.copiar_enlace_manual"), url);
      }
    };
  }
  $("#btn-recargar").onclick = () => {
    if (!token) return abrirAcceso("entrar");
    abrirDeposito();
  };

  // "Retirar" (sale dinero) baja al apartado de retiro: es el flujo contrario
  // al de "Depositar" (entra dinero), y se mantienen separados a propósito.
  const irRetirar = $("#btn-ir-retirar");
  if (irRetirar) irRetirar.onclick = () => {
    if (!token) return abrirAcceso("entrar");
    const seccion = $("#retirar");
    if (seccion) seccion.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const copiarCodigo = $("#btn-copiar-codigo");
  if (copiarCodigo) copiarCodigo.onclick = async () => {
    if (!token) return abrirAcceso("entrar");
    const codigo = $("#referidos-codigo").textContent.trim();
    try {
      await navigator.clipboard.writeText(codigo);
      avisar(t("referidos.codigo_copiado"), "bien");
    } catch (err) {
      // Sin permiso de portapapeles: se muestra para copiar a mano.
      prompt(t("referidos.copiar_manual"), codigo);
    }
  };

  const copiarEnlace = $("#btn-copiar-enlace-referido");
  if (copiarEnlace) copiarEnlace.onclick = async () => {
    if (!token) return abrirAcceso("entrar");
    const enlace = $("#referidos-enlace").textContent.trim();
    try {
      await navigator.clipboard.writeText(enlace);
      avisar(t("referidos.enlace_copiado"), "bien");
    } catch (err) {
      prompt(t("referidos.copiar_enlace_manual"), enlace);
    }
  };

  $("#btn-carton").onclick = async () => {
    if (!token) return abrirAcceso("entrar");
    const cantidad = parseInt($("#cuantos-cartones")?.value || "1", 10) || 1;
    try {
      const res = await post("/api/carton", { sala: salaActual, cantidad });
      carton = res;
      misCartones = res.cartones || [res];
      pintarCarton("#carton-jugador", res.numeros, []);
      $("#btn-bingo").disabled = false;
      const cuantos = res.cantidad || 1;
      avisar(cuantos > 1
        ? t("jugador.cartones_comprados", { n: cuantos, precio: res.precio_total_texto })
        : t("jugador.carton_comprado", { precio: res.precio_texto }), "bien");
      refrescarSaldo();
      refrescarHistorial();
      refrescarPartida();
    } catch (err) { avisar(err.message, "error"); }
  };

  $("#automarcar").onchange = (e) => {
    automarcar = e.target.checked;
    if (automarcar && carton) {
      // Marca de golpe todas las bolas ya sacadas.
      get("/api/partida").then((p) => marcarEnCarton(p.bolas_sacadas)).catch(() => {});
    }
  };

  $("#btn-bola").onclick = async () => {
    try {
      const res = await post("/api/bola", { sala: salaActual });
      pintarBolas(res.bolas);
      $("#contador-bolas").textContent = t("mesa.bolas_sacadas", { n: res.bolas.length });
      if (carton && automarcar) marcarEnCarton(res.bolas);
      refrescarPartida();
    } catch (err) { avisar(err.message, "error"); }
  };

  $("#btn-retirar").onclick = async () => {
    if (!token) return abrirAcceso("entrar");
    const importe = $("#retiro-importe").value.trim();
    const metodo = $("#retiro-metodo").value;
    const detalles = $("#retiro-detalles").value.trim();
    if (!importe) return avisar(t("retirar.falta_importe"), "error");
    if (detalles.length < 5) return avisar(t("retirar.falta_datos"), "error");
    try {
      const res = await post("/api/retiro", { importe, metodo, detalles });
      avisar(t("retirar.pedido", { saldo: res.saldo_texto }), "bien");
      $("#retiro-importe").value = "";
      $("#retiro-detalles").value = "";
      refrescarSaldo();
      refrescarHistorial();
      refrescarRetiros();
  refrescarDepositos();
    } catch (err) { avisar(err.message, "error"); }
  };

  $("#btn-bingo").onclick = async () => {
    if (!carton) return;
    try {
      const res = await post("/api/bingo", { carton: carton.carton, sala: salaActual });
      avisar(t("jugador.bingo_premio",
        { puesto: res.nombre_puesto || t("jugador.ganaste"), premio: res.premio_texto }), "bien");
      // El confeti lo lanza el anuncio de ganadores al refrescar la partida.
      carton = null;
      misCartones = [];
      $("#btn-bingo").disabled = true;
      $("#btn-bingo").classList.remove("bingo--cerca");
      refrescarSaldo();
      refrescarHistorial();
      refrescarPartida();
      pintarEvento(salaActual);
    } catch (err) { avisar(err.message, "error"); }
  };
}

function marcarEnCarton(bolas) {
  const marcados = [];
  const numeros = carton.numeros;
  const sacadas = new Set(bolas);
  for (let f = 0; f < 5; f++) {
    for (let c = 0; c < 5; c++) {
      if (f === 2 && c === 2) continue;
      if (sacadas.has(numeros[f][c])) marcados.push([f, c]);
    }
  }
  pintarCarton("#carton-jugador", numeros, marcados);
}

/* --- transparencia: a cuánto están los demás --- */

function iniciales(correo) {
  const nombre = (correo || "?").split("@")[0];
  return nombre.slice(0, 2).toUpperCase();
}

/* El avatar muestra la foto del jugador si la tiene; si no, sus iniciales. */
function avatarHTML(f) {
  const foto = f.foto_url
    ? `<img src="${f.foto_url}" alt="" loading="lazy"
         onerror="this.replaceWith(document.createTextNode('${iniciales(f.correo || f.jugador)}'))">`
    : iniciales(f.correo || f.jugador);
  return `<div class="oponente__avatar${f.foto_url ? " oponente__avatar--foto" : ""}">${foto}</div>`;
}

function pintarOponentes(filas) {
  const caja = $("#oponentes");
  if (!caja) return;
  if (!filas || !filas.length) {
    caja.innerHTML = `<p class="vacio">${t("mesa.sin_jugadores")}</p>`;
    return;
  }
  caja.innerHTML = "";
  filas.forEach((f, i) => {
    const yo = f.jugador === (localStorage.getItem("bp777_correo") || "");
    const clase = ["oponente"];
    if (yo) clase.push("oponente--yo");
    // Cerca de cantar: 1 o 2 fichas. Se resalta en verde; a 0, en rojo.
    if (f.faltan === 0) clase.push("oponente--gana");
    else if (f.faltan <= 2) clase.push("oponente--cerca");
    // El primero de la lista es el que está más cerca de cantar.
    if (i === 0) clase.push("oponente--lider");
    const texto = f.faltan === 0 ? t("jugador.bingo")
      : t("jugador.faltan", { n: f.faltan, ficha: f.faltan === 1 ? t("jugador.ficha") : t("jugador.fichas") });
    const nombre = f.nombre || (f.correo || f.jugador).split("@")[0];
    caja.insertAdjacentHTML("beforeend", `
      <div class="${clase.join(" ")}">
        <span class="oponente__puesto" aria-hidden="true">${i + 1}</span>
        ${avatarHTML(f)}
        <div class="oponente__datos">
          <div class="oponente__nombre">${yo ? t("jugador.tu") : nombre}</div>
          <div class="oponente__cartones">${f.cartones === 1
            ? t("jugador.carton", { n: f.cartones })
            : t("jugador.cartones", { n: f.cartones })}</div>
        </div>
        <span class="oponente__faltan">${texto}</span>
      </div>`);
  });
}

/* Anuncio de los ganadores: aparece arriba de la mesa en cuanto alguien canta
   bingo y se queda hasta que la partida se reabra. */
let ultimoAnuncio = "";
function pintarAnuncioGanadores(ganadores, estado) {
  const caja = $("#anuncio-ganadores");
  if (!caja) return;
  const lista = ganadores || [];
  if (!lista.length) {
    caja.hidden = true;
    caja.innerHTML = "";
    ultimoAnuncio = "";
    return;
  }
  const yo = localStorage.getItem("bp777_correo") || "";
  const filas = lista.map((g) => {
    const nombre = g.nombre || (g.correo || "").split("@")[0];
    const esYo = g.correo === yo;
    const puesto = t("puesto." + g.puesto) === "puesto." + g.puesto
      ? `${g.puesto}º` : t("puesto." + g.puesto);
    return `<li class="ganador-partida${esYo ? " ganador-partida--yo" : ""}">
      <span class="ganador-partida__puesto">${puesto}</span>
      ${avatarHTML(g)}
      <span class="ganador-partida__nombre">${esYo ? t("jugador.tu") : nombre}</span>
      <span class="ganador-partida__premio">${g.premio_texto || ""}</span>
    </li>`;
  }).join("");
  const cerrada = estado === "terminada";
  caja.innerHTML = `
    <div class="ganadores-partida__cabecera">
      <span class="ganadores-partida__icono" aria-hidden="true">🏆</span>
      <strong class="ganadores-partida__titulo">${cerrada ? t("ganadores.final") : t("ganadores.en_vivo")}</strong>
    </div>
    <ul class="ganadores-partida__lista">${filas}</ul>`;
  caja.hidden = false;
  // Solo lanzamos confeti cuando aparece un ganador nuevo.
  const firma = lista.map((g) => g.puesto + ":" + g.correo).join(",");
  if (firma !== ultimoAnuncio) {
    ultimoAnuncio = firma;
    lanzarConfeti();
  }
}

/* --- cuenta atrás de la partida --- */

// Cuándo empieza, en segundos epoch. Acepta fecha + hora ISO ("2026-12-31" y
// "20:00") o una marca de tiempo ya hecha. NaN si no se puede calcular.
function marcaDe(fecha, hora) {
  const numero = Number(fecha);
  if (Number.isFinite(numero) && numero > 0) return numero;
  if (fecha && hora) {
    const t = Date.parse(`${fecha}T${hora}`);
    if (Number.isFinite(t)) return t / 1000;
  }
  return NaN;
}

function pintarCuentaAtras(fecha, hora) {
  const caja = $("#cuenta-atras");
  if (!caja) return;
  clearInterval(cuentaAtras);
  const marca = marcaDe(fecha, hora);
  if (!Number.isFinite(marca)) {
    // Sin momento calculable: si hay texto, se enseña tal cual.
    if (fecha || hora) {
      caja.hidden = false;
      caja.textContent = [fecha, hora].filter(Boolean).join(" ");
      caja.classList.remove("cuenta-atras--ya");
    } else {
      caja.hidden = true;
    }
    return;
  }
  caja.hidden = false;
  const refrescar = () => {
    const segundos = Math.max(0, Math.round(marca - Date.now() / 1000));
    if (segundos <= 0) {
      caja.textContent = t("cuenta.ya");
      caja.classList.add("cuenta-atras--ya");
      clearInterval(cuentaAtras);
      return;
    }
    const m = String(Math.floor(segundos / 60)).padStart(2, "0");
    const s = String(segundos % 60).padStart(2, "0");
    caja.textContent = t("cuenta.empieza", { tiempo: `${m}:${s}` });
    caja.classList.remove("cuenta-atras--ya");
  };
  refrescar();
  cuentaAtras = setInterval(refrescar, 1000);
}

/* --- confeti de victoria --- */

function lanzarConfeti() {
  const caja = document.createElement("div");
  caja.className = "confeti";
  const colores = ["#ff6b00", "#ffd700", "#7b2cbf", "#00c853", "#ffffff"];
  for (let i = 0; i < 90; i++) {
    const trozo = document.createElement("span");
    trozo.style.left = Math.random() * 100 + "%";
    trozo.style.background = colores[i % colores.length];
    trozo.style.animationDelay = Math.random() * 0.8 + "s";
    caja.appendChild(trozo);
  }
  document.body.appendChild(caja);
  setTimeout(() => caja.remove(), 4200);
}

function refrescarCercania(faltanMio) {
  const boton = $("#btn-bingo");
  if (!boton) return;
  boton.classList.toggle("bingo--cerca", faltanMio === 1 || faltanMio === 2);
}

/* --- retiros --- */

let configRetiro = null;

async function cargarConfigRetiro() {
  try {
    configRetiro = await get("/api/config");
    preguntas = configRetiro.preguntas || [];
    const sel = $("#retiro-metodo");
    sel.innerHTML = "";
    configRetiro.metodos.forEach((m) => {
      const o = document.createElement("option");
      o.value = m;
      const nombre = t("metodo." + m);
      o.textContent = nombre === "metodo." + m ? m.replace("_", " ") : nombre;
      sel.appendChild(o);
    });
    $("#retiro-ayuda").textContent = t("retirar.limites", {
      minimo: configRetiro.retiro_minimo_texto,
      tope: configRetiro.retiro_tope_texto,
    });
    pintarEnlaceBilletera(configRetiro.billetera_video_enlace);
  } catch (err) { /* sin config no pasa nada */ }
}

// El enlace del vídeo de la Billetera lo pone la administración (panel o Glenis
// IA). Si no hay ninguno, el bloque no se muestra.
function pintarEnlaceBilletera(enlace) {
  const caja = $("#billetera-video-enlace");
  const a = $("#billetera-video-url");
  if (!caja || !a) return;
  const url = (enlace || "").trim();
  if (!url) { caja.hidden = true; return; }
  a.href = url;
  a.textContent = url;
  caja.hidden = false;
}

/* --- país y moneda --- */

/* La IP del servidor puede ser la de Render o estar bloqueada; la del navegador
   es la del jugador. Se pregunta a ipwho.is (CORS abierto) y, si falla, se sigue
   con lo que detecte el servidor o con el idioma del navegador. */
async function detectarPorIp() {
  try {
    const control = new AbortController();
    const limite = setTimeout(() => control.abort(), 3500);
    const respuesta = await fetch("https://ipwho.is/", {
      signal: control.signal,
      cache: "no-store",
      headers: { Accept: "application/json" },
    });
    clearTimeout(limite);
    if (!respuesta.ok) return null;
    const d = await respuesta.json();
    if (!d || d.success === false || !d.country_code) return null;
    return {
      pais: String(d.country_code).toUpperCase(),
      region: d.region || "",
      ciudad: d.city || "",
      zona: (d.timezone && d.timezone.id) || d.timezone || "",
    };
  } catch (err) {
    return null;
  }
}

async function cargarPaises() {
  try {
    const cat = await get("/api/paises");
    catalogoPaises = cat.paises || [];
    // Si el jugador no ha elegido país, se adopta el que detectó el navegador
    // o, en su defecto, el servidor (por IP o por idioma).
    if (!paisActual) {
      paisActual = (geoInfo && geoInfo.pais) || cat.pais_actual || cat.pais_por_defecto || "VE";
    }
    // Si el país guardado ya no existe, se vuelve al de por defecto.
    if (!catalogoPaises.some((p) => p.code === paisActual)) {
      paisActual = cat.pais_por_defecto || "VE";
    }
    paisInfo = catalogoPaises.find((p) => p.code === paisActual) || catalogoPaises[0] || null;
    if (!geoInfo || !geoInfo.region) {
      try { geoInfo = await get("/api/geo"); } catch (err) { /* conserva el del navegador */ }
    }
    pintarSelectorPais();
  } catch (err) { /* sin catálogo se queda en dólares */ }
}

function pintarSelectorPais() {
  const caja = $("#pais-selector");
  if (!caja || !catalogoPaises.length) return;
  caja.innerHTML = `
    <select id="select-pais" aria-label="${t("pais.etiqueta")}">
      ${catalogoPaises.map((p) => `<option value="${p.code}"
        ${p.code === paisActual ? "selected" : ""}>${p.flag} ${nombrePais(p.code, p.name)} USDT</option>`).join("")}
    </select>`;
  const selector = $("#select-pais");
  selector.onchange = (e) => cambiarPais(e.target.value);
  selector.title = geoInfo && geoInfo.region && geoInfo.pais === paisActual
    ? `${t("pais.etiqueta")} · ${geoInfo.region}`
    : t("pais.etiqueta");
  pintarTextosMoneda();
}

/* Rellena las etiquetas con data-i18n. Las que llevan {moneda} reciben el
   símbolo del país activo, para que no se quede el marcador a la vista. */
function pintarEtiquetas() {
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t(el.dataset.i18n, { moneda: simboloMoneda() });
  });
}

/* Los textos que nombran la moneda (títulos, etiquetas) se actualizan al país
   activo y al idioma, para que no digan "dólares" a un jugador colombiano ni
   "cartón" a uno que lee en inglés. */
function pintarTextosMoneda() {
  const sim = simboloMoneda();
  const nombre = nombreMoneda();
  pintarEtiquetas();
  const etiquetaPrecio = $("#etiqueta-precio");
  if (etiquetaPrecio) etiquetaPrecio.textContent = t("salas.precio", { moneda: sim });
  const etiquetaRetiro = $("#etiqueta-retiro-importe");
  if (etiquetaRetiro) etiquetaRetiro.textContent = t("retirar.importe", { moneda: sim });
  const notaPortada = $("#portada-nota");
  if (notaPortada) notaPortada.textContent = t("app.nota_portada", { moneda: nombre });
  const titulo2 = $("#hero-titulo2");
  if (titulo2) titulo2.textContent = t("hero.titulo2", { moneda: nombre });
  const comoP2 = $("#como-p2");
  if (comoP2) comoP2.textContent = t("como.p2_d", { moneda: nombre });
  const entradaSalas = $("#salas-entrada");
  if (entradaSalas) {
    const fuerte = t("salas.cobras");
    entradaSalas.innerHTML = t("salas.entrada", { fuerte: `<strong>${fuerte}</strong>` })
      .replace("{/fuerte}", "");
  }
  document.querySelectorAll("[data-moneda-placeholder]").forEach(
    (el) => (el.placeholder = sim + " 10,00"));
}

async function cambiarPais(code) {
  paisActual = code;
  localStorage.setItem(CLAVE_PAIS, code);
  paisInfo = catalogoPaises.find((p) => p.code === code) || paisInfo;
  // Se recarga todo para que los importes y el método de cobro sean los del país.
  pintarTextosMoneda();
  await cargarConfigRetiro();
  refrescarTodo();
  cargarSalas();
  avisar(t("aviso.pais_cambiado", { pais: paisInfo ? nombrePais(paisInfo.code, paisInfo.name) : code }), "bien");
}

/* --- idioma --- */

async function cargarIdiomas() {
  if (!idiomaActual) idiomaActual = detectarIdioma();
  try {
    const cat = await get("/api/idiomas");
    // Si el jugador no ha elegido idioma, se usa el que detectó el servidor
    // (navegador o país de la IP); si ya eligió, su elección manda.
    const guardado = localStorage.getItem(CLAVE_IDIOMA);
    const valido = guardado && IDIOMAS.some((i) => i.code === guardado);
    if (!valido) {
      if (guardado) localStorage.removeItem(CLAVE_IDIOMA);
      const servidor = cat.idioma_actual;
      idiomaActual = (servidor && IDIOMAS.some((i) => i.code === servidor))
        ? servidor : detectarIdioma();
    }
    idiomaInfo = (cat.idiomas || []).find((i) => i.code === idiomaActual) || null;
  } catch (err) { /* sin catálogo se queda el idioma local */ }
  pintarSelectorIdioma();
}

function pintarSelectorIdioma() {
  const caja = $("#idioma-selector");
  if (!caja) return;
  caja.innerHTML = `
    <select id="select-idioma" aria-label="Idioma / Language / 语言">
      ${IDIOMAS.map((i) => `<option value="${i.code}"
        ${i.code === idiomaElegido() ? "selected" : ""}>${i.flag} ${i.name}</option>`).join("")}
    </select>`;
  $("#select-idioma").onchange = (e) => cambiarIdioma(e.target.value);
}

async function cambiarIdioma(code) {
  idiomaActual = code;
  localStorage.setItem(CLAVE_IDIOMA, code);
  idiomaInfo = IDIOMAS.find((i) => i.code === code) || null;
  aplicarIdioma();
  avisar(t("aviso.idioma_cambiado", { idioma: (idiomaInfo || {}).name || code }), "bien");
}

/* Vuelca el diccionario a todo lo que lleve data-i18n y repinta lo dinámico. */
function aplicarIdioma() {
  document.documentElement.lang = idiomaElegido();
  // El árabe se escribe de derecha a izquierda; el resto, de izquierda a derecha.
  const idioma = IDIOMAS.find((i) => i.code === idiomaElegido());
  document.documentElement.dir = (idioma && idioma.rtl) ? "rtl" : "ltr";
  pintarEtiquetas();
  document.querySelectorAll("[data-i18n-ph]").forEach((el) => {
    el.placeholder = t(el.dataset.i18nPh);
  });
  pintarTextosMoneda();
  pintarSelectorPais();
  pintarSesion();
  cargarConfigRetiro();
  refrescarTodo();
  cargarSalas();
}

async function refrescarRetiros() {
  const lista = $("#lista-retiros");
  if (!token) { lista.innerHTML = `<li class="vacio">${t("retirar.entra_ver")}</li>`; return; }
  try {
    const r = await get("/api/retiros");
    if (!r.retiros.length) {
      lista.innerHTML = `<li class="vacio">${t("retirar.sin_retiros")}</li>`;
      return;
    }
    lista.innerHTML = "";
    r.retiros.forEach((x) => {
      const li = document.createElement("li");
      const nombreMetodo = t("metodo." + x.metodo);
      const nombreEstado = t("retirar.estado_" + x.estado);
      li.innerHTML = `<span class="importe">${x.importe_texto}</span>
        <span>${nombreMetodo === "metodo." + x.metodo ? x.metodo.replace("_", " ") : nombreMetodo}</span>
        <span class="retiro-estado retiro-estado--${x.estado}">${
          nombreEstado === "retirar.estado_" + x.estado ? x.estado : nombreEstado}</span>`;
      lista.appendChild(li);
    });
  } catch (err) { /* nada */ }
}

/* --- arranque --- */

// La sesión se valida contra el servidor, no contra lo guardado en el navegador.
// Así, si el token ya no vale (o es de otra cuenta), el sitio no se queda pegado
// en modo administrador: el servidor manda.
async function comprobarSesion() {
  // Cierre explícito: no se restaura la cookie.
  if (localStorage.getItem(CLAVE_SALIDA) === "1") {
    limpiarSesionLocal();
    pintarSesion();
    return;
  }
  try {
    // Si localStorage se vació (webview que se cierra al minimizar), el
    // servidor aún puede reconocer la cookie HttpOnly y devolver el token.
    const s = await get("/api/sesion");
    if (s.token) {
      token = s.token;
      localStorage.setItem(CLAVE_TOKEN, token);
    }
    esAdmin = !!s.admin;
    localStorage.setItem("bp777_correo", s.correo);
    localStorage.setItem("bp777_admin", s.admin ? "1" : "0");
    if (s.foto_url) localStorage.setItem("bp777_foto", s.foto_url + "&t=" + Date.now());
    else localStorage.removeItem("bp777_foto");
  } catch (err) {
    // Solo se cierra la sesión si el servidor dice que ya no vale. Un corte
    // de red o un servidor dormido no deben echar al jugador.
    if (err.status === 401 || err.status === 403) {
      limpiarSesionLocal();
    }
  }
  pintarSesion();
}

// Si el navegador revive la página desde su caché (botón atrás), se comprueba
// otra vez la sesión: no puede reaparecer un panel que ya no toca.
window.addEventListener("pageshow", async (e) => {
  if (e.persisted) {
    await comprobarSesion();
    if (token) refrescarBilletera();
  }
});
// Al volver a la pestaña (por ejemplo, tras firmar en la app de la billetera)
// se revalida la sesión y la billetera: así el estado se pone al día sin recargar.
// También recupera la sesión si el webview borró localStorage al minimizarse.
window.addEventListener("focus", async () => {
  await comprobarSesion();
  if (token) refrescarBilletera();
});

pintarCartonDemo();
pintarSesion();
conectarBotones();
conectarBilletera();
conectarPortada();
// Primero el idioma (los textos), luego el país (la moneda), y al final las
// salas: así los importes ya salen en la moneda del país y en su idioma.
idiomaActual = idiomaActual || detectarIdioma();
(async () => {
  // Primero el país por la IP del navegador; luego el idioma y la moneda.
  if (!paisActual) {
    const geo = await detectarPorIp();
    if (geo && geo.pais) {
      paisActual = geo.pais;
      geoInfo = geo;
    }
  }
  await cargarIdiomas();
  aplicarIdioma();
  await cargarPaises();
  cargarConfigRetiro();
  cargarSalas();
})();
const formSala = $("#form-sala");
if (formSala) {
  const selectPuestos = $("#select-puestos");
  const premiosTres = $("#premios-tres");
  if (selectPuestos && premiosTres) {
    selectPuestos.onchange = () => { premiosTres.hidden = selectPuestos.value !== "3"; };
  }
  formSala.onsubmit = async (e) => {
    e.preventDefault();
    if (!token) return abrirAcceso("entrar");
    const d = Object.fromEntries(new FormData(e.target));
    const puestos = Number(d.puestos || 1);
    const datos = { nombre: d.nombre, modo: d.modo, precio: d.precio, publica: d.publica === "si", puestos };
    if (puestos === 3) {
      datos.premios_pct = [d.pct_1, d.pct_2, d.pct_3].map((v) => String(v || "0")).join(",");
    }
    try {
      const res = await post("/api/sala/crear", datos);
      avisar(res.mensaje, "bien");
      formSala.reset();
      if (premiosTres) premiosTres.hidden = true;
      cargarSalas();
      cargarMisSalas();
    } catch (err) { avisar(err.message, "error"); }
  };
}

const formTrabajo = $("#form-trabajo");
if (formTrabajo) {
  formTrabajo.onsubmit = async (e) => {
    e.preventDefault();
    if (!token) return abrirAcceso("entrar");
    const d = Object.fromEntries(new FormData(e.target));
    try {
      const res = await post("/api/sala/trabajo", {
        sala: d.sala, tipo_juego: d.tipo_juego, precio: d.precio,
      });
      avisar(res.mensaje || t("salas.trabajo_guardado"), "bien");
      $("#dialogo-trabajo").hidden = true;
      cargarSalas();
      cargarMisSalas();
    } catch (err) { avisar(err.message, "error"); }
  };
  $("#trabajo-cerrar").onclick = () => ($("#dialogo-trabajo").hidden = true);
}
comprobarSesion().then(refrescarTodo);
// Los enlaces de referido traen ?amigo=<código> y los viejos ?invitacion=<código>:
// se abre el registro con el código ya puesto. #registro abre el registro a secas.
(function arrancarInvitacion() {
  const params = new URLSearchParams(location.search);
  const amigo = params.get("amigo") || "";
  const invitacion = params.get("invitacion") || "";
  const quiereRegistrar = location.hash === "#registro";
  if (!amigo && !invitacion && !quiereRegistrar) return;
  if (token) return;   // ya hay sesión: no se le molesta con el registro
  abrirAcceso("registrar");
  if (amigo) {
    const campo = $("#form-acceso [name=codigo_amigo]");
    if (campo) campo.value = amigo.toUpperCase();
  }
  if (invitacion) {
    const campo = $("#form-acceso [name=codigo_invitacion]");
    if (campo) campo.value = invitacion.toUpperCase();
  }
})();
setInterval(refrescarPartida, 5000);
// El escaparate se refresca de vez en cuando: los tiempos ("hace 2 min") se
// quedan al día y aparece un ganador nuevo sin recargar la página.
setInterval(cargarGanadores, 30000);
