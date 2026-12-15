// Reclamo REAL de minería BGP contra el contrato desplegado en Polygon.
//
// Firma un vale EIP-712 con la clave del oráculo (REPORT_SIGNER_KEY) y manda
// claimMiningReward desde esa misma cuenta, que paga el gas en POL. El vale
// mintea a msg.sender, así que la cuenta del oráculo es también la que cobra.
//
// Uso:
//   REPORT_SIGNER_KEY=0x... node scripts/claim_real.js
//   DRY_RUN=1 REPORT_SIGNER_KEY=0x... node scripts/claim_real.js   (solo eth_call)
//
// Variables: MINING_CONTRACT (o deployments/137.json), RPC_URL, CHAIN_ID.
const fs = require("fs");
const path = require("path");
const { ethers } = require("ethers");

const ROOT = path.join(__dirname, "..");
const RPC = process.env.RPC_URL || "https://polygon-bor-rpc.publicnode.com";
const CHAIN_ID = Number(process.env.CHAIN_ID || 137);
const KEY = (process.env.REPORT_SIGNER_KEY || "").trim();

function fail(msg) {
  console.error(msg);
  process.exit(1);
}

(async () => {
  if (!KEY) fail("Falta REPORT_SIGNER_KEY (clave privada de la cuenta reportSigner).");
  let addr = (process.env.MINING_CONTRACT || "").trim();
  if (!addr) {
    const f = path.join(ROOT, "deployments", CHAIN_ID + ".json");
    if (!fs.existsSync(f)) fail("No hay MINING_CONTRACT ni deployments/" + CHAIN_ID + ".json");
    addr = JSON.parse(fs.readFileSync(f, "utf8")).address;
  }
  const artifact = JSON.parse(fs.readFileSync(
    path.join(ROOT, "contracts", "artifacts", "bingopiramide777.json"), "utf8"));
  const provider = new ethers.JsonRpcProvider(RPC, CHAIN_ID);
  const wallet = new ethers.Wallet(KEY, provider);
  const c = new ethers.Contract(addr, artifact.abi, wallet);

  const signer = await c.reportSigner();
  if (signer.toLowerCase() !== wallet.address.toLowerCase()) {
    fail(`La clave es de ${wallet.address}, pero reportSigner es ${signer}.`);
  }
  const pol = await provider.getBalance(wallet.address);
  console.log("Cuenta del oráculo:", wallet.address);
  console.log("Gas disponible:", ethers.formatEther(pol), "POL");
  if (pol === 0n) fail("La cuenta no tiene POL para el gas.");

  const units = {
    relay: Number(process.env.RELAY_UNITS || 3),
    store: Number(process.env.STORE_UNITS || 2),
    uptime: Number(process.env.UPTIME_UNITS || 100),
    call: Number(process.env.CALL_UNITS || 4),
    reputation: Number(process.env.REPUTATION_UNITS || 5),
  };
  const reportHash = ethers.keccak256(
    ethers.toUtf8Bytes("claim-real:" + Date.now() + ":" + Math.random()));
  const deadline = Math.floor(Date.now() / 1000) + 600;
  const domain = {
    name: "BingoPiramide777",
    version: "1",
    chainId: CHAIN_ID,
    verifyingContract: addr,
  };
  const types = {
    MiningClaim: [
      { name: "user", type: "address" },
      { name: "reportHash", type: "bytes32" },
      { name: "relayUnits", type: "uint256" },
      { name: "storeUnits", type: "uint256" },
      { name: "uptimeUnits", type: "uint256" },
      { name: "callUnits", type: "uint256" },
      { name: "reputationUnits", type: "uint256" },
      { name: "deadline", type: "uint256" },
    ],
  };
  const value = {
    user: wallet.address,
    reportHash,
    relayUnits: units.relay,
    storeUnits: units.store,
    uptimeUnits: units.uptime,
    callUnits: units.call,
    reputationUnits: units.reputation,
    deadline,
  };
  const signature = await wallet.signTypedData(domain, types, value);
  const reward = await c.rewardFor(
    units.relay, units.store, units.uptime, units.call, units.reputation);
  console.log("Vale:", reportHash);
  console.log("Recompensa:", reward.toString(), "unidades base de BGP");

  const args = [
    reportHash, units.relay, units.store, units.uptime, units.call,
    units.reputation, deadline, signature,
  ];
  if (process.env.DRY_RUN === "1") {
    await c.claimMiningReward.staticCall(...args);
    console.log("DRY_RUN: el contrato acepta el vale (no se envió transacción).");
    return;
  }

  const antes = await c.balanceOf(wallet.address);
  const tx = await c.claimMiningReward(...args);
  console.log("Transacción enviada:", tx.hash);
  const rc = await tx.wait();
  const despues = await c.balanceOf(wallet.address);
  console.log("Confirmada en el bloque", rc.blockNumber, "| estado", rc.status);
  console.log("Gas usado:", rc.gasUsed.toString());
  console.log("BGP antes:", antes.toString());
  console.log("BGP después:", despues.toString());
  console.log("BGP cobrado:", (despues - antes).toString());
})().catch((e) => {
  console.error("Falló el reclamo:", e.shortMessage || e.message);
  process.exit(1);
});
