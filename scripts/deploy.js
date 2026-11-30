// Despliega bingopiramide777 en Polygon mainnet (chainId 137). No hay claves en el codigo: todo por entorno.
// Variables: RPC_URL, DEPLOYER_KEY, REPORT_SIGNER_ADDRESS, OWNER_ADDRESS,
//            INITIAL_SUPPLY, HALVING_SECONDS, REWARD_FACTOR, ANNUAL_MINT_CAP
const fs = require("fs");
const path = require("path");
const { ethers } = require("ethers");

const ROOT = path.join(__dirname, "..");
const OWNER = (process.env.OWNER_ADDRESS || "0xb8AE095350e8B141204b4bD61894be08EFed54fc").trim();
const RPC = process.env.RPC_URL || "https://polygon-bor-rpc.publicnode.com";
const CHAIN_ID = 137;

function req(name) {
  const v = process.env[name];
  if (!v) { console.error("Falta variable de entorno:", name); process.exit(1); }
  return v;
}

(async () => {
  const DEPLOYER_KEY = req("DEPLOYER_KEY");
  const REPORT_SIGNER = req("REPORT_SIGNER_ADDRESS");
  const provider = new ethers.JsonRpcProvider(RPC, CHAIN_ID);
  const wallet = new ethers.Wallet(DEPLOYER_KEY, provider);

  const supply = process.env.INITIAL_SUPPLY ? ethers.parseUnits(process.env.INITIAL_SUPPLY, 18)
                                            : ethers.parseUnits("1000000", 18);
  const halving = process.env.HALVING_SECONDS ? BigInt(process.env.HALVING_SECONDS)
                                              : BigInt(365 * 24 * 3600);
  const factor = process.env.REWARD_FACTOR ? BigInt(process.env.REWARD_FACTOR) : 1000000000000000n;
  const cap = process.env.ANNUAL_MINT_CAP ? ethers.parseUnits(process.env.ANNUAL_MINT_CAP, 18) : supply;

  const artifact = JSON.parse(fs.readFileSync(path.join(ROOT, "contracts", "artifacts", "bingopiramide777.json"), "utf8"));
  const factory = new ethers.ContractFactory(artifact.abi, artifact.bytecode, wallet);

  console.log("Desplegando desde:", wallet.address);
  console.log("Dueño (owner) objetivo:", OWNER);
  console.log("Firmante (reportSigner):", REPORT_SIGNER);
  console.log("Suministro inicial:", ethers.formatEther(supply), "BGP | halving(s):", halving.toString(), "| factor:", factor.toString());

  const c = await factory.deploy(REPORT_SIGNER, supply, halving, factor, cap);
  const despliegue = await c.deploymentTransaction();
  console.log("Tx enviada:", despliegue.hash);
  const rec = await despliegue.wait();
  const addr = await c.getAddress();
  console.log("Contrato desplegado en:", addr, "(bloque", rec.blockNumber + ")");

  // El dueño debe ser TU MetaMask, no el servidor.
  if (OWNER.toLowerCase() !== wallet.address.toLowerCase()) {
    console.log("Transfiriendo propiedad a", OWNER, "...");
    const tx = await c.transferOwnership(OWNER);
    await tx.wait();
    console.log("Propiedad transferida.");
  } else {
    console.log("El deployer ya es el dueño.");
  }

  const gasUsed = rec.gasUsed;
  const gasPrice = rec.gasPrice;
  const costWei = gasUsed * gasPrice;
  console.log("Gas usado:", gasUsed.toString(), "| coste:", ethers.formatEther(costWei), "POL");

  const dir = path.join(ROOT, "deployments");
  fs.mkdirSync(dir, { recursive: true });
  const out = { chainId: CHAIN_ID, address: addr, owner: OWNER, reportSigner: REPORT_SIGNER, tx: despliegue.hash, block: rec.blockNumber, gasCostPOL: ethers.formatEther(costWei) };
  fs.writeFileSync(path.join(dir, CHAIN_ID + ".json"), JSON.stringify(out, null, 2));
  console.log("Guardado en deployments/" + CHAIN_ID + ".json (guardalo tambien fuera del repo)");
})().catch((e) => { console.error(e); process.exit(1); });