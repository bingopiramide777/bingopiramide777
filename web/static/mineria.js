/* Mineria BP777 (bingopiramide777) en Polygon. Ethers v6 por CDN bajo demanda.
   El contrato NUNCA confia en las unidades del cliente: pide un vale firmado por el
   backend (oraculo) y lo envia a claimMiningReward con la wallet del usuario. */
(function () {
  "use strict";

  var CHAIN = 137;
  var KNOWN = {
    name: "Polygon",
    rpc: "https://polygon-bor-rpc.publicnode.com",
    symbol: "POL",
    explorer: "https://polygonscan.com",
  };
  var MINING_ABI = [
    "function claimMiningReward(bytes32 reportHash,uint256 relayUnits,uint256 storeUnits,uint256 uptimeUnits,uint256 callUnits,uint256 reputationUnits,uint256 deadline,bytes signature)",
    "function rewardFor(uint256 relayUnits,uint256 storeUnits,uint256 uptimeUnits,uint256 callUnits,uint256 reputationUnits) view returns (uint256)",
    "function rewardPool() view returns (uint256)",
    "function name() view returns (string)",
    "function symbol() view returns (string)",
    "function decimals() view returns (uint8)",
  ];

  var units = { relay: 0, store: 0, uptime: 0, call: 0, reputation: 0 };
  var provider = null;
  var ethersLib = null;

  function addUnit(k, n) { units[k] = (units[k] || 0) + (n || 1); render(); }
  setInterval(function () { if (provider) addUnit("uptime", 1); }, 30000);

  function loadEthers() {
    if (ethersLib) return Promise.resolve(ethersLib);
    return new Promise(function (res, rej) {
      if (window.ethers) { ethersLib = window.ethers; return res(ethersLib); }
      var s = document.createElement("script");
      s.src = "https://cdn.jsdelivr.net/npm/ethers@6.13.0/dist/ethers.umd.min.js";
      s.onload = function () { ethersLib = window.ethers; res(ethersLib); };
      s.onerror = function () { rej(new Error("No se pudo cargar ethers.")); };
      document.head.appendChild(s);
    });
  }

  function injected() {
    return window.ethereum || window.BinanceChain || window.phantom?.ethereum || null;
  }

  async function connectWallet() {
    var prov = injected();
    if (prov) { provider = prov; }
    else {
      var pid = window.WALLETCONNECT_PROJECT_ID || "";
      if (pid) {
        try {
          var mod = await import("https://esm.sh/@walletconnect/ethereum-provider@2");
          var EthereumProvider = mod.EthereumProvider || mod.default;
          provider = await EthereumProvider.init({ projectId: pid, chains: [CHAIN], showQrModal: true, rpcMap: { [CHAIN]: KNOWN.rpc } });
        } catch (e) { provider = null; }
      }
      if (!provider) {
        location.href = "https://metamask.app.link/dapp/" + location.host + location.pathname;
        return null;
      }
    }
    var cuentas = await provider.request({ method: "eth_requestAccounts" });
    await ensureChain();
    render();
    return cuentas[0];
  }

  async function ensureChain() {
    try { await provider.request({ method: "eth_chainId" }); } catch (e) {}
    var id = await provider.request({ method: "eth_chainId" });
    if (parseInt(id, 16) === CHAIN) return;
    try {
      await provider.request({ method: "wallet_switchEthereumChain", params: [{ chainId: "0x" + CHAIN.toString(16) }] });
    } catch (e) {
      if (e && e.code === 4902) {
        await provider.request({ method: "wallet_addEthereumChain", params: [{
          chainId: "0x" + CHAIN.toString(16), chainName: KNOWN.name, rpcUrls: [KNOWN.rpc],
          nativeCurrency: { name: KNOWN.symbol, symbol: KNOWN.symbol, decimals: 18 }, blockExplorerUrls: [KNOWN.explorer],
        }] });
      }
    }
  }

  async function api(path, opts) {
    var ctrl = new AbortController();
    var t = setTimeout(function () { ctrl.abort(); }, 8000);
    try {
      var r = await fetch(path, Object.assign({ signal: ctrl.signal }, opts || {}));
      return await r.json();
    } finally { clearTimeout(t); }
  }

  async function claim() {
    var est = document.getElementById("mineria-estado");
    try {
      if (!provider) await connectWallet();
      if (!provider) return;
      var cuenta = (await provider.request({ method: "eth_requestAccounts" }))[0];
      var cfg = await api("/api/mining/config");
      if (!cfg.configured) { if (est) est.textContent = "La mineria on-chain no esta configurada."; return; }

      var v = await api("/api/mining/voucher", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user: cuenta, peerId: cuenta, relay: units.relay, store: units.store, uptime: units.uptime, call: units.call, reputation: units.reputation }),
      });
      if (v.error) { if (est) est.textContent = v.error; return; }

      await ensureChain();
      var E = await loadEthers();
      var bp = new E.BrowserProvider(provider);
      var signer = await bp.getSigner();
      var c = new E.Contract(v.contract, MINING_ABI, signer);
      if (est) est.textContent = "Enviando reclamo...";
      var tx = await c.claimMiningReward(v.reportHash, v.units.relay, v.units.store, v.units.uptime, v.units.call, v.units.reputation, v.deadline, v.signature);
      await tx.wait();
      units = { relay: 0, store: 0, uptime: 0, call: 0, reputation: 0 };
      if (est) est.textContent = "Reclamado. Tx: " + tx.hash;
      render();
    } catch (e) {
      if (est) est.textContent = "Error: " + (e.shortMessage || e.message || e);
    }
  }

  function score() {
    return units.relay * 5 + units.store * 8 + units.uptime * 1 + units.call * 10 + units.reputation * 3;
  }
  function render() {
    function set(id, v) { var e = document.getElementById(id); if (e) e.textContent = String(v); }
    set("m-relay", units.relay);
    set("m-uptime", units.uptime);
    set("m-store", units.store);
    set("m-score", score());
    var nodo = document.getElementById("mineria-nodo");
    if (nodo) nodo.textContent = provider ? "● NODO: Polygon (137) activo" : "● NODO: conecta tu cartera";
  }

  window.Mineria = { connectWallet: connectWallet, claim: claim, addUnit: addUnit, units: function () { return units; } };
  document.addEventListener("DOMContentLoaded", function () {
    var b = document.getElementById("btn-mineria-conectar");
    var r = document.getElementById("btn-mineria-reclamar");
    if (b) b.onclick = connectWallet;
    if (r) r.onclick = claim;
    var d = document.getElementById("btn-mineria-dex");
    if (d) d.onclick = function () { window.open("https://quickswap.exchange/#/swap", "_blank", "noopener"); };
    render();
  });
})();