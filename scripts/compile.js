// Compila el contrato y guarda el artifact. Usa solc 0.8.20 si se puede bajar;
// si no, cae al compilador incluido en el paquete (compatible con ^0.8.20).
const fs = require("fs");
const path = require("path");
const solc = require("solc");

const ROOT = path.join(__dirname, "..");
const FILE = path.join(ROOT, "contracts", "bingopiramide777.sol");
const OUT = path.join(ROOT, "contracts", "artifacts");
const VERSION = "v0.8.20+commit.a1b79de6";

function findImports(p) {
  try { return { contents: fs.readFileSync(p, "utf8") }; }
  catch (e) { return { error: e.message }; }
}

function loadRemote(version) {
  return new Promise((resolve, reject) => {
    solc.loadRemoteVersion(version, (err, snapshot) => (err ? reject(err) : resolve(snapshot)));
  });
}

(async () => {
  let compiler;
  try {
    compiler = await loadRemote(VERSION);
    console.log("solc remoto:", VERSION);
  } catch (e) {
    compiler = solc;
    console.log("solc local:", solc.version(), "(no se pudo bajar", VERSION + ")");
  }

  const source = fs.readFileSync(FILE, "utf8");
  const input = {
    language: "Solidity",
    sources: { "bingopiramide777.sol": { content: source } },
    settings: {
      optimizer: { enabled: true, runs: 200 },
      outputSelection: { "*": { "*": ["abi", "evm.bytecode.object"] } },
    },
  };

  const out = JSON.parse(compiler.compile(JSON.stringify(input), { import: findImports }));
  if (out.errors) {
    for (const e of out.errors) console.error(e.formattedMessage);
    if (out.errors.some((e) => e.severity === "error")) process.exit(1);
  }

  const c = out.contracts["bingopiramide777.sol"]["bingopiramide777"];
  const artifact = { abi: c.abi, bytecode: "0x" + c.evm.bytecode.object, solc: compiler.version() };
  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(path.join(OUT, "bingopiramide777.json"), JSON.stringify(artifact, null, 2));
  const funcs = c.abi.filter((x) => x.type === "function").map((x) => x.name);
  console.log("OK ->", path.join(OUT, "bingopiramide777.json"));
  console.log("funciones:", funcs.length, "| rescueERC20:", funcs.includes("rescueERC20"), "| acceptOwnership:", funcs.includes("acceptOwnership"));
})();
