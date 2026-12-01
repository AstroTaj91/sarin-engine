"""Build the Sarin Engine web app into web/app/dist (a static site; host anywhere).

- copies the engine's survey code so it runs in the browser with Pyodide
- ships the engine's JPL DE442 SPICE kernel slice (2025-2051, 2.9 MB) and jplephem's SPK reader
- inlines the 2035 trajectory and window data into the page
Needs: pip install jplephem numpy. Pyodide itself is added by fetch_pyodide.sh.
"""
import json, os, shutil
from pathlib import Path

import numpy as np

here = Path(__file__).parent
root = here.parent.parent
dist = here / "dist"
if dist.exists():
    keep = dist / "pyodide"
    for p in dist.iterdir():
        if p != keep:
            shutil.rmtree(p) if p.is_dir() else p.unlink()
dist.mkdir(exist_ok=True)

# 1. engine code for the browser
py = dist / "py"
(py / "sarin_engine" / "data" / "kernels").mkdir(parents=True)
src = root / "src" / "sarin_engine"
for f in ["__init__.py", "core.py", "lunar.py", "ephem.py", "eph421.py", "search421.py", "report.py"]:
    shutil.copy(src / f, py / "sarin_engine" / f)
shutil.copy(src / "data" / "cycle.json", py / "sarin_engine" / "data" / "cycle.json")
shutil.copytree(here / "stubs" / "astropy", py / "astropy")

# 2. JPL DE442 SPICE kernel slice (2025-2051, 2.9 MB) and the pure-Python SPK reader from jplephem
for f in ["de442_2025_2051.bsp", "de442_provenance.json"]:
    shutil.copy(src / "data" / "kernels" / f, py / "sarin_engine" / "data" / "kernels" / f)
import jplephem
jp = Path(jplephem.__file__).parent
(py / "jplephem").mkdir()
(py / "jplephem" / "__init__.py").write_text('__version__ = "%s"\n' % jplephem.__version__)
for f in ["spk.py", "daf.py", "names.py", "exceptions.py", "descriptorlib.py", "calendar.py"]:
    shutil.copy(jp / f, py / "jplephem" / f)

files = sorted(str(p.relative_to(py)).replace(os.sep, "/") for p in py.rglob("*") if p.is_file())
(dist / "py-manifest.json").write_text(json.dumps(files))

# 3. page
ex = root / "web" / "explorer"
t = (ex / "template.html").read_text()
anchor = '<section class="band sec" id="rockets">'
assert anchor in t
t = t.replace(anchor, (here / "lab.html").read_text() + "\n" + anchor, 1)
anchor2 = '<section class="band sec" id="students">'
assert anchor2 in t
t = t.replace(anchor2, (here / "finder.html").read_text() + "\n" + anchor2, 1)
old = '<a class="btn primary" href="https://codespaces.new/AstroTaj91/sarin-engine">Open the lab in one click</a>'
assert old in t
t = t.replace(old, '<a class="btn primary" href="#lab">Run a discovery right here</a> <a class="btn" href="#finder">Find an asteroid to visit</a> <a class="btn" href="https://codespaces.new/AstroTaj91/sarin-engine">Open the full lab</a>', 1)
t = t.replace("<title>Sarin Window Explorer</title>", "<title>The Sarin Engine: discover Mars launch windows</title>", 1)
t = t.replace("__TRAJ__", (ex / "traj.json").read_text()).replace("__CYCLE__", (ex / "cycle.json").read_text())
(dist / "index.html").write_text(t)
shutil.copy(here / "worker.js", dist / "worker.js")
shutil.copy(root / "data" / "neo" / "finder.json", dist / "finder.json")
if (here / "vercel.json").exists():
    shutil.copy(here / "vercel.json", dist / "vercel.json")
print("built", dist, "| python files:", len(files), "| size MB:", round(sum(p.stat().st_size for p in dist.rglob('*') if p.is_file()) / 1e6, 1))
