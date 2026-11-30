// Compila el contrato con solc 0.8.20 (optimizador 200 runs) y guarda el artifact.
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

(async () => {
  const source = fs.readFileSync(FILE, "utf8");
  const input = {
    language: "Solidity",
    sources: { "bingopiramide777.sol": { content: source } },
    settings: {
      optimizer: { enabled: true, runs: 200 },
      outputSelection: { "*": { "*": ["abi", "evm.bytecode.object"] } },
    },
  };

  const sol = await solc.loadRemoteVersion(VERSION);
  const out = JSON.parse(sol.compile(JSON.stringify(input), { import: findImports }));

  if (out.errors) {
    const graves = out.errors.filter((e) => e.severity === "error");
    for (const e of out.errors) console.error(e.formattedMessage);
    if (graves.length) process.exit(1);
  }

  const c = out.contracts["bingopiramide777.sol"]["bingopiramide777"];
  fs.mkdirSync(OUT, { recursive: true });
  const artifact = { abi: c.abi, bytecode: "0x" + c.evm.bytecode.object, solc: VERSION };
  fs.writeFileSync(path.join(OUT, "bingopiramide777.json"), JSON.stringify(artifact, null, 2));

  const bin = Buffer.from(c.evm.bytecode.object, "hex");
  console.log("COMPILA OK");
  console.log("  bytecode bytes:", bin.length);
  console.log("  'bingopiramide777' en bytecode:", bin.includes(Buffer.from("bingopiramide777")));
  console.log("  artifact:", path.join(OUT, "bingopiramide777.json"));
})().catch((e) => { console.error(e); process.exit(1); });