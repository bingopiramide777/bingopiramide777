// Verificacion de extremo a extremo (sin gastar gas): lee la cadena, comprueba el
// firmante, firma un vale y simula claimMiningReward con staticCall (acepta el valido,
// rechaza uno firmado por otra clave). No confirma doble cobro (eso exige una tx real).
const fs = require("fs");
const path = require("path");
const { ethers } = require("ethers");

const ROOT = path.join(__dirname, "..");
const RPC = process.env.RPC_URL || "https://polygon-amoy-bor-rpc.publicnode.com";
const CHAIN_ID = 80002;

function req(n){ const v=process.env[n]; if(!v){ console.error("Falta:", n); process.exit(1);} return v; }

(async () => {
  const KEY = req("REPORT_SIGNER_KEY");
  let addr = process.env.MINING_CONTRACT;
  if (!addr) {
    const f = path.join(ROOT, "deployments", CHAIN_ID + ".json");
    if (!fs.existsSync(f)) { console.error("No hay MINING_CONTRACT ni deployments/"+CHAIN_ID+".json"); process.exit(1); }
    addr = JSON.parse(fs.readFileSync(f,"utf8")).address;
  }
  const artifact = JSON.parse(fs.readFileSync(path.join(ROOT,"contracts","artifacts","bingopiramide777.json"),"utf8"));
  const provider = new ethers.JsonRpcProvider(RPC, CHAIN_ID);
  const c = new ethers.Contract(addr, artifact.abi, provider);
  const signer = new ethers.Wallet(KEY);

  console.log("== Lectura de la cadena ==");
  const info = {
    name: await c.name(), symbol: await c.symbol(), decimals: await c.decimals(),
    totalSupply: (await c.totalSupply()).toString(),
    rewardPool: (await c.rewardPool()).toString(),
    owner: await c.owner(), reportSigner: await c.reportSigner(),
    paused: await c.paused(), annualMintCap: (await c.annualMintCap()).toString(),
    halvingInterval: (await c.halvingInterval()).toString(),
    rewardFactor: (await c.rewardFactor()).toString(),
    maxPerClaim: (await c.maxPerClaim()).toString(), cooldown: (await c.cooldown()).toString(),
  };
  console.log(info);

  console.log("\n== Firmante ==");
  console.log("clave ->", signer.address, "| contrato reportSigner:", info.reportSigner);
  console.log("coincide:", signer.address.toLowerCase() === info.reportSigner.toLowerCase());

  console.log("\n== Vale + staticCall ==");
  const user = info.owner; // simulamos el cobro del propio dueño
  const nonce = Date.now();
  const reportHash = ethers.keccak256(ethers.toUtf8Bytes("verify:"+nonce));
  const units = { relay:3, store:2, uptime:100, call:4, reputation:5 };
  const deadline = Math.floor(Date.now()/1000) + 600;
  const digest = ethers.keccak256(ethers.AbiCoder.defaultAbiCoder().encode(
    ["uint256","address","address","bytes32","uint256","uint256","uint256","uint256","uint256","uint256"],
    [CHAIN_ID, addr, user, reportHash, units.relay, units.store, units.uptime, units.call, units.reputation, deadline]
  ));
  const s = signer.signingKey.sign(digest);
  const v = s.v + 27;
  const sig = ethers.concat([s.r, s.s, new Uint8Array([v])]);
  const reward = await c.rewardFor(units.relay, units.store, units.uptime, units.call, units.reputation);
  console.log("rewardFor:", reward.toString(), "(backend espera", (BigInt(units.relay*5+units.store*8+units.uptime*1+units.call*10+units.reputation*3)*info.rewardFactor).toString() + ")");

  try {
    await c.claimMiningReward.staticCall(reportHash, units.relay, units.store, units.uptime, units.call, units.reputation, deadline, sig, { from: user });
    console.log("vale VALIDO: aceptado por staticCall");
  } catch (e) { console.log("vale VALIDO: RECHAZADO ->", e.shortMessage || e.message); }

  const otro = ethers.Wallet.createRandom();
  const s2 = otro.signingKey.sign(digest);
  const sig2 = ethers.concat([s2.r, s2.s, new Uint8Array([s2.v + 27])]);
  try {
    await c.claimMiningReward.staticCall(reportHash, units.relay, units.store, units.uptime, units.call, units.reputation, deadline, sig2, { from: user });
    console.log("vale MANIPULADO: aceptado (MAL)");
  } catch (e) { console.log("vale MANIPULADO: rechazado (bien) ->", e.shortMessage || e.message); }
})().catch((e)=>{ console.error(e); process.exit(1); });