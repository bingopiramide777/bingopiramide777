# Proyecto: Bingo Pirámide 777

Bingo de 75 bolas ORIGINAL del usuario. Repo `bingopiramide777/bingopiramide777`,
rama `main`. **NO copiar** nada de Juegoactivo (ni diseño, ni textos, ni login Facebook).
Diseño: morado + dorado + verde, portada con el puente sobre el lago de Maracaibo.

## Cuenta de administración
`bingopiramide777@gmail.com`. Se crea al primer arranque con `BINGO_ADMIN_CLAVE`
(o aleatoria, se imprime una vez). Los jugadores se registran con su correo
(nunca como admin: `registrar()` fuerza rol `jugador`).

## Arquitectura
- `nucleo/almacen.py` — **SQLite**, un fichero (`BINGO_DB`, por defecto `bingo777.db`).
  Cada movimiento de dinero va en una transacción; `CHECK (centimos >= 0)` +
  `resolver_retiro` con `WHERE estado='pendiente'` dan idempotencia.
- `nucleo/monedero.py` — **solo céntimos int**. Conversión en el borde con `a_centimos`.
- `nucleo/usuarios.py` — PBKDF2 200k, roles `jugador`/`admin`, sesiones en la DB.
- `nucleo/retiros.py` — el dinero se descuenta **al pedir**; pagar NO mueve saldo,
  rechazar **devuelve**. Un retiro solo se resuelve una vez.
- `web/servidor.py` — `http.server` puro. Estado en `servidor.juego` (clase `Juego`),
  no en globales. `crear_servidor(puerto=0)` para aislar pruebas.
- La partida abierta se rehidrata de la DB (`_rehidratar`), no se pierde al reiniciar.
- `web/static/` — sin librerías. `app.js` (jugador), `admin.js` (panel en `/admin`).

## Reglas que no hay que romper
- El monedero NO convierte unidades: si le llega un float, **lanza error** a propósito.
- Cobrar la apuesta y dar el cartón van juntos; si falla el cobro no queda cartón vendido.
- `test_bingo.py` y `test_retiros.py` necesitan `Almacen(":memory:")` en `setUp` y
  `almacen.cerrar()` en `tearDown` (si no, SQLite se queja al cerrar).

## Pruebas
226 tests: `python3 -m unittest discover -s tests -t .` (necesita `tests/__init__.py`).

## DESPLEGADO EN RENDER (2026-11-07)
- **URL pública: https://bingopiramide777.onrender.com** (live, HTTP 200).
- Servicio Render `bingopiramide777`, id **`srv-dbnn2upsrm7s739tio40`**, owner `tea-d737nuvkijhs73dbvnb0`
  (equipo TakTak-App), repo GitHub público, rama `main`, autoDeploy sí, plan **free**, región oregon.
- Creado por API con `$TAKTAKapikey` (la key SÍ puede crear servicios). `POST /v1/services` exige
  `buildCommand` no vacío → `pip install -r requirements.txt` (el repo no tiene dependencias).
- Env vars puestas: BINGO_ADMIN_EMAIL, GMAIL_USER, BINGO_ADMIN_CLAVE, GROQ_API_KEY, PYTHON_VERSION.
- **PROBLEMA GRAVE: sin disco persistente (plan free no lo permite).** La base de datos
  (`bingo777.db`) vive en el sistema de ficheros efímero: **cada deploy o reinicio borra TODAS
  las cuentas, saldos, salas, depósitos y retiros**. Además el plan free **duerme el servicio
  a los 15 min sin visitas** (tarda ~30s en despertar). Para producción de verdad: plan de pago
  + disco montado en `/var/data` + `BINGO_DB=/var/data/bingo777.db` (ya previsto en `render.yaml`).
- La app arranca y responde SIN claves (Glenis y correo son opcionales): probado con
  `env -u GROQ_API_KEY`. Si falta `BINGO_ADMIN_CLAVE` genera una aleatoria y la imprime en el log.
- `GET /v1/repos` NO existe en la API de Render (404); los logs por API tampoco (`/logs` 404).

## Salas y economía del bingo (2026-11-07)
- **Modelo copiado de Juegoactivo** (verificado en su web): 3 salas de la casa (Dubai/Roma/
  Estelar) con precio propio, 3 modos (Normal/Cartón lleno/Competencia) y **salas
  personalizadas de jugadores con 10% de comisión para el anfitrión**. Pago Móvil y
  transferencia; ganancias acreditadas "tras las verificaciones"; retiros a los 4 días.
- **Reparto** (`nucleo/salas.py`, `reparto_del_bote`): ganador **80%** siempre; el 20%
  restante es de la app, y en sala de jugador la mitad (10% del bote) va al anfitrión.
  El 10% sale del margen de la app, NO del premio: el ganador cobra igual en cualquier sala.
  `app = bote - premio - anfitrion` (por construcción cuadra; el resto del redondeo es del
  ganador). Probado con 20.000 botes en `test_salas.py`.
- Salas: máx **3 por jugador**, cartón entre Bs 1 y Bs 500, nombres de la casa reservados.
  El anfitrión cobra su comisión **en el momento** vía `resolver_cantada`.
- `MesaBingo(repartidor=...)`: el reparto se inyecta; el reparto devuelve `anfitrion_correo`
  (no un atributo aparte en la mesa — ese diseño falló y se cambió).
- La partida es **por sala**: `partida(sala_id)`, `almacen.partida_abierta_de(sala)`,
  columna `sala` en `partidas` (con migración). Salas de fábrica en `SALAS_INICIALES`.
- Rutas: `GET /api/salas`, `/api/mis-salas`, `/api/admin/salas`; `POST /api/sala/crear`,
  `/api/sala/cerrar`, `/api/sala/entrar`. `/api/config` expone `modos`.
- UI: selector de salas + sección "Tus salas" en `index.html`; pestaña **Ganancias** en
  `admin.html`. Herramientas de Glenis: `listar_salas`, `ganancias`.
- **BUG RESUELTO (Glenis, 2026-11-07)**: los parámetros **opcionales** de las herramientas
  deben declarar `type: ["string","null"]`. El modelo manda `null` en lo que no usa y Groq
  valida estricto: con `type:"string"` tumba la llamada entera (error 400 "tool call
  validation failed"). Lo arregla el helper `f()` en `esquemas()` automáticamente. No
  volver a declarar opcionales con `type` simple.

## Glenis IA + depósitos (2026-11-07)
- **Glenis IA** (`nucleo/glenis.py` + `nucleo/glenis_herramientas.py`): chat en el panel
  (`/api/admin/glenis`). Modelo **`openai/gpt-oss-120b` de Groq**; clave en `GROQ_API_KEY`
  (la del usuario que funciona es **`$Asistente`**; `$IAasistenteGlenis` está INVÁLIDA, 401).
  Cloudflare bloquea el UA de Python: hay que mandar `User-Agent` propio. El plan gratuito
  limita **8000 tokens/minuto** → `_pedir` reintenta leyendo "try again in X" del 429.
  10 herramientas; las que tocan dinero se anotan a nombre de "Glenis IA".
  **El premio NO se paga solo** y el depósito NO se acredita solo: Glenis avisa, la persona paga.
- **Depósitos** (`nucleo/depositos.py`): Pago Móvil/transferencia. El jugador declara monto,
  referencia, banco y día; queda `pendiente` hasta que el admin acredita. Frenos: **misma
  referencia no vale dos veces el mismo día** (índice único parcial), tope diario (cuenta
  pendientes Y acreditados: si no, se salta el tope), y solo 3 días atrás, nunca futuro.
- `_estatico` manda **`Cache-Control: no-store`**: sin esto el navegador servía JS viejo y
  parecía que el chat no funcionaba.
- Ojo al editar `admin.js` con `str.replace`: un bloque se coló DENTRO de `resolverDeposito`.
  Los enganches de eventos van al final, antes de `cargarTodo()`.

## Recuperación de cuenta (2026-11-07)
Tres vías: **código por correo** (6 cifras, 15 min, 1 uso, 5 intentos, tope 3/hora),
**pregunta secreta** (lista cerrada `PREGUNTAS` en `usuarios.py`; respuesta normalizada
sin tildes/mayúsculas) y **restablecer desde el panel** (`/api/admin/restablecer`,
genera `Pepa-xxxxxx`). En las tres, `cambiar_clave()` llama a
`almacen.borrar_sesiones_de()`: **cierra TODAS las sesiones de la cuenta**.
- Correo: `nucleo/correo.py` lee `GMAIL_USER` + `GMAIL_APP_PASSWORD` (contraseña de
  **aplicación**, no la normal). Sin configurar **no miente**: devuelve False, imprime
  el código por consola. Necesita `PYTHONUNBUFFERED=1` para verlo en los logs.
- Anti-enumeración: pedir código de un correo inexistente devuelve lo mismo.
- Las rutas `/api/recuperar/*` van en **do_POST**, no en do_GET.

## Móvil primero
El usuario trabaja desde el teléfono. Botones ≥44 px, `font-size:16px` en inputs
(evita el zoom de iPhone), tablas con scroll horizontal dentro de su caja,
`.mesa` a una columna y cartón antes que el bombo por debajo de 900 px.

## Panel de admin: ventanas y ver cada sala (2026-11-07)
- El panel ya **no es una página larga**: cada apartado (Resumen, Glenis, Depósitos,
  Retiros, Jugadores, Partidas, Salas, Ganancias, Movimientos) se abre como **ventana**
  con su barra y su botón de cerrar. Se abre desde el `nav` o desde la **lanzadera**
  (`#lanzadera`). Cada ventana carga **solo lo suyo** (`VENTANAS[clave].cargar`), así el
  panel no pide datos que no estás mirando. `admin.html` quedó casi vacío: solo la
  lanzadera y `<div id="ventanas">`; las tablas las construye el JS en `cuerpo(clave)`.
  `abiertas` (Set) controla qué ventanas están abiertas; el refresco de 15 s solo toca
  las que están abiertas.
- **Ver cada sala por dentro**: `GET /api/admin/sala?sala=<id>` (solo admin) →
  `Juego.sala_viva()` en `web/servidor.py`. Devuelve sala, estado, jugadores (correo +
  cartones con números y marcas), bolas sacadas, bote, plazas y ganadores.
  En el panel: ventana "Salas en vivo" → botón **Ver sala** por fila.
- **Trampa resuelta**: `sala_viva` debe buscar la partida **en memoria** primero
  (`self.mesa.sala.partidas.values()`); si se rehidrata desde la DB cuando el objeto ya
  está cargado, `abrir_partida` lanza "La partida X ya existe". Y `Juego` **no** tiene
  `_sala_json` (eso vive en el `Manejador`): tiene su propio `_sala_publica`.
- CSS de ventanas: `.lanzadera`, `.ventana*`, `.mesa-jugador*`, `.carton-mini*` en
  `estilos.css`. El `nav` usa `<button data-ventana>` (no enlaces) → hace falta
  `.nav button` en CSS.

## El sistema de juego NO es (todavía) el de Juegoactivo (2026-11-07)
- Faltan las tres cosas que definen a Juegoactivo: **ventanitas de cada jugador sobre la
  mesa**, **bolas que salen solas** (aquí solo salen al pulsar "Sacar bola", no hay hilo
  ni temporizador) y **una partida por sala en pantalla** (hoy hay una sola mesa
  compartida en `_partida_sala`). No hay websockets ni SSE: el front pregunta cada 5 s.
- Lo que sí es bingo real de 75 bolas: cartones 5x5 con rangos B-I-N-G-O, centro libre,
  patrones (`linea_*`, `diagonal`, `esquinas`, `carton_lleno`) y modos normal/
  carton_lleno/competencia.
- **Juegoactivo (solo mirar estructura, nunca copiar)**: `juegoactivo.com` es una landing
  estática; menú: Iniciar sesión / Bingo Activo (Jugar, Más información) / Animalitos
  (Resultados, Jugar, Más información). El juego está en `/jugar/bingo`. Su distintivo
  ("Imagina saber cuántas fichas les faltan a tus oponentes") confirma las ventanitas.
  Derechos: Clickker C.A. — NO copiar diseño ni textos.

## Despliegue (2026-11-08)
- Servicio Render `bingopiramide777` = `srv-dbnn2upsrm7s739tio40`, rama `main`, autoDeploy.
  URL https://bingopiramide777.onrender.com. Plan **free** y **sin disco** → la BD se borra
  en cada deploy (subir a plan de pago + disco `/var/data` para conservarla).
- El servicio **NO se creó desde `render.yaml`** (no es Blueprint): solo tiene 5 env vars.
  Las claves del `render.yaml` (BINGO_PAGO_*, BINGO_ADMIN_CUENTA_*, BINGO_REFERIDO_PCT,
  BINGO_DB) **hay que añadirlas a mano** en Render o recrear el servicio como Blueprint.
- Push: hace falta un **PAT de la cuenta `bingopiramide777`** (admin/push). `$taktak` y
  `$GITHUB_TOKEN` son de `taktakmessenger` y **solo leen** este repo (403 al empujar).
  Empujar con `https://x-access-token:<PAT>@github.com/bingopiramide777/bingopiramide777.git`.
- `main` en GitHub al 2026-11-08: `9e246f3` (multi-país, referidos, Wise, i18n, Postgres).

## Salas de trabajo y comisión de depósitos (2026-11-10)
- **Zulia y Lara** ahora juegan **cartón lleno** (migración `VERSION_JUEGOS` para bases ya
  creadas en `nucleo/salas.py::_subir_juegos_antiguos`).
- **Salas de trabajo** (`salas.es_trabajo`): el anfitrión pone juego y precio desde dentro
  de la sala; se lleva **15 %** del bote (la app el 5 %). Normales: 10 % / 10 %.
  Ruta `POST /api/sala/trabajo` (solo el dueño); `crear` acepta `es_trabajo`.
- **Depósitos**: al acreditar, la app retiene **10 %** (anti-lavado) y guarda `comision` +
  `acreditado` en el depósito. `_economia()` en `web/servidor.py` = bingo + esa comisión.
- Front: `#sala-es-trabajo` en el form, `#dialogo-trabajo`/`#form-trabajo`, aviso
  `#aviso-carton-lleno`, CSS `.sala-tarjeta--trabajo`/`.interruptor`/`.aviso-carton-lleno`.
- Detalle en `.openhands/memory/2026-11-10.md`.

## Billeteras de cripto (2026-11-10)
- Vincular billetera (EVM/Solana) firmando un mensaje de un solo uso (caduca 5 min).
  **Solo biblioteca estándar**: `nucleo/firmas.py` (keccak256, secp256k1/ECDSA con
  recuperación, ed25519) y `nucleo/billeteras.py` (desafío + vinculación). Verificado
  contra `eth_account`/PyNaCl **solo en local** (jamás al repo). Tabla `billeteras` en
  SQLite y PG. Rutas `/api/billetera`, `/api/billetera/desafio`, `/api/billetera/borrar`.
  Front: apartado `#billetera`; `personal_sign` si hay `window.ethereum`, si no copiar/pegar.
- Pruebas: **425 en verde**.
- **DESPLEGADO (2026-11-10)**: rama `openhands/billeteras-cripto` → **PR #4** →
  squash-merge a `main` (`43ed5be`). Render (`srv-dbnn2upsrm7s739tio40`, auto-deploy desde
  `main`) construyó y quedó **live**. Verificado en `https://bingopiramide777.vip/#billetera`:
  sale el apartado "Your crypto wallet" y `/api/billetera` responde 401 sin sesión.
- **El dominio `bingopiramide777.vip` YA está en Render** (Cloudflare delante; apex y `www`
  → `srv-dbnn2upsrm7s739tio40`).
- **Para empujar hace falta un PAT de la cuenta `bingopiramide777`** (fine-grained,
  *Contents: read and write*), NO de `taktakmessenger`: el `$GITHUB_TOKEN` del entorno es de
  `taktakmessenger` y solo tiene lectura (`push=false`). El usuario aporta el PAT de
  `bingopiramide777` (admin/push) cuando toca empujar; **no guardar el token**.

## Entorno, pagos y flecha del panel (2026-11-11)
- **El entorno se reinicia y borra `/tmp` y `HOME`. `/workspace/project/` SÍ
  persiste** → guardar el trabajo en `/workspace/project/bingo777`, nunca en `/tmp`.
  Recuperación: reaplicar en orden los edits del `file_editor` del registro
  `/workspace/conversations/<id>/events/` (los `i18n.js` hechos por heredoc NO están
  ahí y hay que reañadirlos a mano). Detalle en `2026-11-11.md`.
- **Flecha "Volver al juego" del panel**: `html, body { overflow-x: hidden }` rompía
  el `position: sticky` de la cabecera (el botón se iba a `y=-2000`). Arreglo:
  `overflow-x: clip`. El panel ya tenía `popstate` para la flecha del móvil.
- **Dos pagos separados** (petición del usuario): *entra* dinero = depósito
  (botón "Depositar" en el juego; ventana "Entradas (cobros)" en el panel);
  *sale* dinero = retiro (botón "Retirar" en el juego; ventana "Salidas (pagos)").
  La comisión del anfitrión/trabajador ya se acredita sola al cantar el 1er puesto,
  así que al personal de trabajo se le paga por el flujo de salida (retiro).
- **Billetera en móvil**: el backend funciona (firma EVM real verificada). El móvil
  fallaba por no tener proveedor inyectado; se añaden deep links de MetaMask/Phantom
  (`#billetera-abrir`) que solo salen si `!billeteraInyectada() && esMovil()`.
- **Subida a GitHub: bloqueada**. `$GITHUB_TOKEN` es solo lectura; el resto de tokens
  dan "Bad credentials". Hace falta un PAT fine-grained de `bingopiramide777` con
  *Contents: read and write*.

## Minería BGP on-chain: validación EIP-712 (2026-12-14)
- Contrato desplegado en Polygon (137): `0x9d83f357034ffc2e1a2fc5632b9214811bf7e8f0`.
  `owner` = `reportSigner` = `0xb8AE095350e8B141204b4bD61894be08EFed54fc`; no está pausado.
- El contrato **no** usa `keccak256(abi.encode(chainId, contrato, ...))`: usa **EIP-712**
  `MiningClaim(address user,bytes32 reportHash,uint256 relayUnits,uint256 storeUnits,
  uint256 uptimeUnits,uint256 callUnits,uint256 reputationUnits,uint256 deadline)` con
  dominio `BingoPiramide777` / versión `1`. Typehash del vale:
  `0xce0e0610f5c408b61390054f5545b194a117387548b01346e048d614906ffc66`; domainSeparator:
  `0xb8727fdae9ff7a7355fdb6d050045b1010a76cf5399a86c52de52ab51e332e62`.
- `nucleo/mineria.py` corregido a EIP-712; `nucleo/firmas.py` añade
  `verificar_digest_evm`; `/api/mining/config` valida que la clave derive la dirección
  esperada (`REPORT_SIGNER_ADDRESS` u `OWNER_ADDRESS`) y `/api/mining/voucher` rechaza
  una clave ajena. Commit local **`b9f314f`** (aún sin empujar).
- `scripts/verify.js` valida contra el bytecode real sin gastar gas: con
  `REPORT_SIGNER_KEY` firma con el oráculo real; sin ella usa un *state override*
  temporal de `reportSigner` y comprueba que la firma buena se acepta y la ajena se
  rechaza (`firma invalida`). `rewardFor(3,2,100,4,5)` = `186000000000000000` (186 × 10¹⁵).
- **Falta**: `REPORT_SIGNER_KEY` (clave privada de `0xb8AE...`) en Render para firmar
  como el oráculo real, y empujar `b9f314f` con un PAT de `bingopiramide777`. Sin eso,
  `/api/mining/config` responde `configured: false` y `/api/mining/voucher` da 503.

## Pendiente / avisos
Falta pasarela de pago real, verificación de identidad en retiros, límite de
recargas y HTTPS. En Venezuela las apuestas requieren autorización: el usuario
fue avisado. "Pirámide" en un producto financiero tiene mala connotación.

## Reclamo real BGP verificado (2026-12-15)
- Página para firmar con MetaMask: `https://bingopiramide777-3w7x.onrender.com/reclamar-oraculo.html`
  (commit `ac29cf7`). No usa `REPORT_SIGNER_KEY`: firma EIP-712 con la wallet del oráculo.
- Tx real: `0xfb5a4acce66c8a187cf728ef198187166490e55e7741806e2d118e3af709a61d`,
  bloque `99091171`, status `1`, de/hacia `0xb8AE...` / `0x9d83...`.
- Vale: `reportHash=0x749c471b...`, unidades `3,2,100,4,5`, deadline `1797343122`;
  firma EIP-712 de 65 bytes. `usedReport=true`; `lastClaimAt` actualizado; `claimCooldown=3600`.
- Resultado: `MiningRewardClaimed` por `186000000000000000` (0,186 BGP).
  `balanceOf(owner)=0,186 BGP`; `rewardPool=999.999,814 BGP`; `totalSupply=1.000.000 BGP`
  (paga del fondo, no acuña). Gas: `167770` a `318443200000` wei/gas = `0,053425215664 POL`;
  owner quedó con `40,39485381982209471 POL`.
- La firma EIP-712 recupera `0xb8AE...`; la variante `abi.encode` recupera otra dirección.
  **El contrato desplegado usa EIP-712.** El archivo local `contracts/bingopiramide777.sol`
  está desactualizado (usa `abi.encode` y getters distintos); la fuente verificada en
  PolygonScan es `Token.sol` (OpenZeppelin EIP712, dominio `BingoPiramide777`/`1`).
- `/api/mining/config` sigue `configured:false` porque falta `REPORT_SIGNER_KEY` en Render;
  la página MetaMask funciona sin esa variable.

## Auditoría de otros repos (2026-12-15)
- **GuardianCraft** (rama `guardiancraft-ia` + servicio Render `guardiancraft-ia`,
  `https://guardiancraft-ia.onrender.com`): ya tiene el mismo flujo.
  Contrato GCC `0xf95BC83D3892D39B85E1b347638F46b9eBff2910`; `reportSigner`
  `0x042F47fD790B8B6Ee1097fc72045FbF2EC5A7087`; dominio EIP-712
  `GuardianCraft Coin`/`1`/137; tipo `MiningReport` (mismos campos que BGP).
  El backend (`/api/mining/config`) está `configured:true` y
  `/api/mining/voucher` firma vales de 65 bytes que recuperan `0x042f...`.
  `eth_call` de `claimMiningReward` con un vale real pasa. La app ya tiene
  "Minar y cobrar GCC" con MetaMask. No hay que construir otra página.
- **bingo777app**: solo tiene vista de lectura del token (WTK/BGP777) y
  `polygon.py`; no tiene contrato, minería, voucher ni `claimMiningReward`.
  Para hacer lo mismo habría que portar todo el sistema de minería.
- **Recashea**: repo vacío. **taktak-brave-web**: solo README.
  **GuardianCraft-IA `main`**: TAK TAK (TTC), sin blockchain.

## Validación institucional en MetaMask (2026-12-15)
- Página `web/static/validacion-institucional.html`, live en
  `https://bingopiramide777-3w7x.onrender.com/validacion-institucional.html`
  (commit `6425416`). Deep link MetaMask y QR incluidos.
- Conecta MetaMask, exige Polygon 137 y la cartera institucional
  `0xb8AE095350e8B141204b4bD61894be08EFed54fc` (dueña de BGP y GCC).
- Lee ambos contratos (BGP `0x9d83...`, GCC `0xf95B...`) y firma EIP-712
  `InstitutionalAttestation(institution,bgpContract,gccContract,chainId,purpose,nonce,deadline)`
  con dominio `BingoPiramide777`/`1`/137. No envía transacción ni cobra gas.
- Genera certificado JSON con dominio, tipos, mensaje, digest y firma para que
  terceros lo verifiquen. No es KYC legal, ni MetaMask Institutional (MMI), ni
  la verificación de token de PolygonScan/BscScan.
