// Stands in for show.py when the page is static: answers the page's api/* requests here,
// and runs the GPU (compiled to WebAssembly) in Web Workers.
(() => {
  const real = window.fetch.bind(window), jobs = {}, queue = [];
  let info = null;
  const json = (o) => new Response(JSON.stringify(o), { headers: { "Content-Type": "application/json" } });
  const n = Math.max(1, Math.min(3, (navigator.hardwareConcurrency || 2) - 1));
  const idle = Array.from({ length: n }, () => new Worker("worker.js"));
  function pump() {
    while (idle.length && queue.length) {
      const w = idle.pop(), p = queue.shift();
      jobs[p.id] = { status: "starting" };
      w.onmessage = (e) => {
        jobs[p.id] = e.data;
        if (e.data.status === "done" || e.data.status === "error") { idle.push(w); pump(); }
      };
      w.postMessage({ id: p.id, launches: p.launches });
    }
  }
  function start(id) {
    const s = jobs[id]?.status;
    if (s && s !== "done" && s !== "error") return;
    jobs[id] = { status: "queued" };
    queue.push(info.programs.find((p) => p.id === id)); pump();
  }
  window.fetch = async (url, opt) => {
    const u = String(url);
    if (u === "api/info") { info = info || await (await real("info.json")).json(); return json(info); }
    if (u === "api/jobs") return json(jobs);
    if (u.startsWith("api/run/")) {
      const id = u.slice(8);
      for (const p of info.programs) if (id === "all" || id === p.id) start(p.id);
      return json({ ok: true });
    }
    return real(url, opt);
  };
})();
