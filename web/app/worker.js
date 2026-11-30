/* Runs the Sarin Engine's fast survey in the browser with Pyodide (Python compiled to WebAssembly).
   Nothing is sent anywhere: the physics runs on the visitor's own device. */
importScripts("pyodide/pyodide.js");
let ready = null;
async function boot() {
  postMessage({ type: "status", text: "Starting Python in your browser" });
  const py = await loadPyodide({ indexURL: "pyodide/" });
  await py.loadPackage("numpy");
  postMessage({ type: "status", text: "Loading the engine and JPL planet positions" });
  const files = await (await fetch("py-manifest.json")).json();
  py.FS.mkdirTree("/app");
  await Promise.all(files.map(async (f) => {
    const buf = new Uint8Array(await (await fetch("py/" + f)).arrayBuffer());
    const dir = "/app/" + f.split("/").slice(0, -1).join("/");
    py.FS.mkdirTree(dir);
    py.FS.writeFile("/app/" + f, buf);
  }));
  py.FS.mkdirTree("/work");
  py.runPython(`
import sys, os, warnings
sys.path.insert(0, "/app"); os.chdir("/work")
warnings.filterwarnings("ignore")
import numpy as np; np.seterr(all="ignore")
from sarin_engine import search421, report
`);
  return py;
}
onmessage = async (e) => {
  const { window: w } = e.data;
  try {
    if (!ready) ready = boot();
    const py = await ready;
    if (!/^\d{4}$/.test(w)) throw new Error("Pick a window year");
    postMessage({ type: "status", text: "Searching flyby dates for " + w });
    py.globals.set("_progress", (p) => postMessage({ type: "progress", p }));
    py.globals.set("_w", w);
    const t0 = performance.now();
    const out = py.runPython(`
import json
search421.run(_w, progress=_progress)
json.dumps(report.result(f"w421_{_w}.npz", _w))
`);
    postMessage({ type: "done", result: JSON.parse(out), seconds: Math.round((performance.now() - t0) / 1000) });
  } catch (err) {
    postMessage({ type: "error", text: String(err && err.message ? err.message : err).split("\n").slice(-3).join(" ") });
  }
};
