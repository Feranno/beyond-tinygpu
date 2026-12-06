// Runs one program's saved launches on the GPU compiled to WebAssembly, then compares every
// output word and the clock count with the saved run. Mirrors show.py's job().
importScripts("gpu.js", "gpu-beyond.js");
const STEPS = 120;
const wasm = {};
const OPS = { 0: "NOP", 1: "BR", 2: "CMP", 3: "ADD", 4: "SUB", 5: "MUL", 6: "DIV", 7: "LDR", 8: "STR", 9: "CONST", 10: "XOR", 15: "RET" };
const reg = (n) => ({ 13: "%blockIdx", 14: "%blockDim", 15: "%threadIdx" }[n] || `R${n}`);
function disasm(w) {
  const op = OPS[w >> 12] || "NOP", d = w >> 8 & 15, s = w >> 4 & 15, t = w & 15, imm = w & 255;
  if (["ADD", "SUB", "MUL", "DIV", "XOR"].includes(op)) return `${op} ${reg(d)}, ${reg(s)}, ${reg(t)}`;
  if (op === "CONST") return `CONST ${reg(d)}, ${imm}`;
  if (op === "LDR") return `LDR ${reg(d)}, ${reg(s)}`;
  if (op === "STR" || op === "CMP") return `${op} ${reg(s)}, ${reg(t)}`;
  if (op === "BR") return "BR" + [["n", 8], ["z", 4], ["p", 2]].filter(([, b]) => d & b).map(([c]) => c).join("") + ` ${imm}`;
  return op;
}
const num = (h) => { const v = parseInt(h, 16); return v >= 2 ** 31 ? v - 2 ** 32 : v; };
function rows(lines) {
  return lines.filter(Boolean).map((l) => {
    const [clk, pc, word, ...lanes] = l.trim().split(/\s+/), w = parseInt(word, 16), op = w >> 12;
    const vals = lanes.slice(0, 4).map((lane) => {
      const [rs, rt, alu, lsu] = lane.split(",").map(num);
      if (op === 7) return `loaded ${lsu}`;
      if (op === 8) return `mem[${rs}] = ${rt}`;
      if (op === 9) return String(w & 255);
      if (op === 2) return alu === 4 ? "<" : alu === 2 ? "=" : ">";
      return op >= 3 && op <= 6 ? String(alu) : "";
    });
    return { clock: +clk, pc: +pc, text: disasm(w), lanes: vals };
  });
}
function trim(text) {   // memory dump -> one word per line, like sim.trim
  const v = [];
  for (const l of text.split("\n")) if (!l.startsWith("//")) for (const x of l.split(/\s+/)) if (x) v.push(x.replace(/^0+/, "") || "0");
  while (v.length && v[v.length - 1] === "0") v.pop();
  return v.join("\n") + "\n";
}
const get = async (p, kind = "text") => { const r = await fetch(p); if (!r.ok) throw new Error(`${p}: ${r.status}`); return r[kind](); };

onmessage = async ({ data: { id, launches, gpu = "gpu", trace: wantTrace = true } }) => {
  try {
    wasm[gpu] = wasm[gpu] || await get(`${gpu}.wasm`, "arrayBuffer");
    let wrong = 0, ok = true, clocks = 0, want = 0, trace = [], threads = 0, program = "";
    for (let i = 0; i < launches.length; i++) {
      postMessage({ status: `running launch ${i + 1} of ${launches.length}` });
      const k = launches[i], run = JSON.parse(await get(`${k}/run.json`));
      const [prog, data, expect] = await Promise.all([get(`${k}/program.hex`), get(`${k}/input.hex`), get(`${k}/output.hex`)]);
      const outLines = [];
      const M = await (gpu === "gpu" ? GPU : GPUB)({ wasmBinary: wasm[gpu], print: (l) => outLines.push(l), printErr: () => {} });
      M.FS.writeFile("/p", prog); M.FS.writeFile("/d", data);
      const args = ["+prog=/p", "+data=/d", "+out=/o", `+threads=${run.threads}`, "+max=20000000"];
      if (i === 0 && wantTrace) args.push("+trace=/t", `+steps=${STEPS}`);
      try { M.callMain(args); } catch (e) { if (!(e && e.name === "ExitStatus")) throw e; }
      const m = outLines.join("\n").match(/RESULT done=1 cycles=(\d+)/);
      if (!m) throw new Error("the GPU never finished");
      const got = trim(M.FS.readFile("/o", { encoding: "utf8" })).split("\n"), exp = expect.split("\n");
      const bad = exp.reduce((n, v, j) => n + (got[j] !== v), 0); wrong += bad; ok = ok && bad === 0;
      clocks += +m[1]; want += run.clocks;
      if (i === 0) {
        if (wantTrace) trace = rows(M.FS.readFile("/t", { encoding: "utf8" }).split("\n"));
        threads = run.threads; program = await get(`${k}/program.txt`);
      }
    }
    postMessage({ status: "done", match: ok, wrong, clocks, recorded: want, trace, threads, launches: launches.length, program });
  } catch (e) {
    postMessage({ status: "error", error: String(e && e.message || e) });
  }
};
