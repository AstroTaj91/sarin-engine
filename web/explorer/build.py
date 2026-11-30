"""Build the Sarin Window Explorer: inlines trajectory and cycle data into template.html -> index.html.
Host index.html anywhere static (GitHub Pages, Vercel, Netlify). No keys, no server."""
from pathlib import Path
d = Path(__file__).parent
t = (d / "template.html").read_text()
t = t.replace("__TRAJ__", (d / "traj.json").read_text()).replace("__CYCLE__", (d / "cycle.json").read_text())
(d / "index.html").write_text(t)
print("wrote", d / "index.html")
