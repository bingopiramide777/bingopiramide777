// Verificacion real on-chain del vale de mineria (sin gastar gas).
//
// Lee el contrato desplegado, comprueba el firmante y simula
// claimMiningReward con eth_call. El vale es EIP-712:
//
//   domain: name "BingoPiramide777", version "1", chainId y contrato
//   struct: MiningClaim(user, reportHash, relay, store, uptime, call,
//                       reputation, deadline)
//
// Con REPORT_SIGNER_KEY valida el vale bueno con el firmante real.
// Sin la clave, valida el digest contra el bytecode desplegado usando un
// state override temporal de reportSigner (no cambia la cadena) y comprueba
// que una firma ajena sea rechazada.
const fs = require("fs");
const path = require("path");
const { ethers } = require("ethers");

const ROOT = path.join(__dirname, "..");
const RPC = process.env.RPC_URL || "https://polygon-bor-rpc.publicnode.com";
const CHAIN_ID = Number(process.env.CHAIN_ID || 137);
const SLOT_REPORT_SIGNER = "0x" + (10).toString(16).padStart(64, "0");

const abi = ethers.AbiCoder.defaultAbiCoder();
const hashText = (s) => ethers.keccak256(ethers.toUtf8Bytes(s));

function voucherDigest(contract, user, reportHash, units, deadline) {
  const domainTypehash = hashText(
    "EIP712Domain(string name,string version,uint256 chainId,address verifyingContract)");
  const nameHash = hashText("BingoPiramide777");
  const versionHash = hashText("1");
  const domainSeparator = ethers.keccak256(abi.encode(
    ["bytes32", "bytes32", "bytes32", "uint256", "address"],
    [domainTypehash, nameHash, versionHash, CHAIN_ID, contract]));
  const typehash = hashText(
    "MiningClaim(address user,bytes32 reportHash,uint256 relayUnits,uint256 storeUnits," +
    "uint256 uptimeUnits,uint256 callUnits,uint256 reputationUnits,uint256 deadline)");
  const structHash = ethers.keccak256(abi.encode(
    ["bytes32", "address", "bytes32", "uint256", "uint256", "uint256", "uint256", "uint256", "uint256"],
    [typehash, user, reportHash, units.relay, units.store, units.uptime, units.call, units.reputation, deadline]));
  return {
    typehash,
    domainSeparator,
    structHash,
    digest: ethers.keccak256(ethers.concat([
      ethers.toUtf8Bytes("\x19\x01"), domainSeparator, structHash,
    ])),
  };
}

function wordAddress(a) {
  return "0x" + a.toLowerCase().replace(/^0x/, "").padStart(64, "0");
}

async function simulate(provider, iface, contract, user, reportHash, units, deadline, signature, override) {
  const data = iface.encodeFunctionData("claimMiningReward", [
    reportHash, units.relay, units.store, units.uptime, units.call,
    units.reputation, deadline, signature,
  ]);
  const params = [{ from: user, to: contract, data }, "latest"];
  if (override) params.push(override);
  await provider.send("eth_call", params);
}

(async () => {
  const KEY = (process.env.REPORT_SIGNER_KEY || "").trim();
  let addr = process.env.MINING_CONTRACT;
  if (!addr) {
    const f = path.join(ROOT, "deployments", CHAIN_ID + ".json");
    if (!fs.existsSync(f)) {
      console.error("No hay MINING_CONTRACT ni deployments/" + CHAIN_ID + ".json");
      process.exit(1);
    }
    addr = JSON.parse(fs.readFileSync(f, "utf8")).address;
  }
  const artifact = JSON.parse(fs.readFileSync(
    path.join(ROOT, "contracts", "artifacts", "bingopiramide777.json"), "utf8"));
  const provider = new ethers.JsonRpcProvider(RPC, CHAIN_ID);
  const iface = new ethers.Interface(artifact.abi);
  const c = new ethers.Contract(addr, artifact.abi, provider);

  console.log("== Lectura de la cadena ==");
  const info = {
    name: await c.name(), symbol: await c.symbol(), decimals: await c.decimals(),
    totalSupply: (await c.totalSupply()).toString(),
    rewardPool: (await c.rewardPool()).toString(),
    owner: await c.owner(), reportSigner: await c.reportSigner(),
    paused: await c.paused(), annualMintCap: (await c.annualMintCap()).toString(),
    halvingInterval: (await c.halvingInterval()).toString(),
    rewardFactor: (await c.rewardFactor()).toString(),
  };
  console.log(info);

  const units = { relay: 3, store: 2, uptime: 100, call: 4, reputation: 5 };
  const user = ethers.Wallet.createRandom().address;
  const reportHash = ethers.keccak256(ethers.toUtf8Bytes("verify:" + Date.now() + ":" + Math.random()));
  const deadline = Math.floor(Date.now() / 1000) + 600;
  const v = voucherDigest(addr, user, reportHash, units, deadline);
  console.log("\n== Vale EIP-712 ==");
  console.log("typehash:", v.typehash);
  console.log("domainSeparator:", v.domainSeparator);
  console.log("structHash:", v.structHash);
  console.log("digest:", v.digest);

  const reward = await c.rewardFor(units.relay, units.store, units.uptime, units.call, units.reputation);
  console.log("rewardFor:", reward.toString());

  if (!KEY) {
    console.log("\n== Sin REPORT_SIGNER_KEY ==");
    const testSigner = ethers.Wallet.createRandom();
    const s = testSigner.signingKey.sign(v.digest);
    const sig = ethers.concat([s.r, s.s, new Uint8Array([s.v])]);
    const override = { [addr]: { stateDiff: { [SLOT_REPORT_SIGNER]: wordAddress(testSigner.address) } } };
    try {
      await simulate(provider, iface, addr, user, reportHash, units, deadline, sig, override);
      console.log("digest/signature accepted with reportSigner override: OK");
    } catch (e) {
      console.log("digest/signature REJECTED with override:", e.shortMessage || e.message);
    }
    try {
      await simulate(provider, iface, addr, user, reportHash, units, deadline, sig);
      console.log("signature accepted against the real reportSigner: UNEXPECTED");
    } catch (e) {
      console.log("signature rejected against the real reportSigner (expected):", e.shortMessage || e.message);
    }
    console.log("\nFalta REPORT_SIGNER_KEY para validar el vale con el firmante real.");
    console.log("Añádela en Render (Environment) o en tu shell y vuelve a ejecutar.");
    return;
  }

  console.log("\n== Firmante real ==");
  const signer = new ethers.Wallet(KEY);
  console.log("clave ->", signer.address, "| contrato reportSigner:", info.reportSigner);
  const coincide = signer.address.toLowerCase() === info.reportSigner.toLowerCase();
  console.log("coincide:", coincide);
  if (!coincide) {
    console.log("La clave no es la del reportSigner: el contrato rechazará el vale.");
  }

  const s = signer.signingKey.sign(v.digest);
  const sig = ethers.concat([s.r, s.s, new Uint8Array([s.v])]);
  try {
    await simulate(provider, iface, addr, user, reportHash, units, deadline, sig);
    console.log("vale VALIDO: aceptado por staticCall");
  } catch (e) {
    console.log("vale VALIDO: RECHAZADO ->", e.shortMessage || e.message);
  }

  const otro = ethers.Wallet.createRandom();
  const s2 = otro.signingKey.sign(v.digest);
  const sig2 = ethers.concat([s2.r, s2.s, new Uint8Array([s2.v])]);
  try {
    await simulate(provider, iface, addr, user, reportHash, units, deadline, sig2);
    console.log("vale MANIPULADO: aceptado (MAL)");
  } catch (e) {
    console.log("vale MANIPULADO: rechazado (bien) ->", e.shortMessage || e.message);
  }
})().catch((e) => { console.error(e); process.exit(1); });
