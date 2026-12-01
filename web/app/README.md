# The Sarin Engine web app

A static site. The fast survey runs in the visitor's browser (Pyodide); nothing is sent to a server.

Build:

    pip install -e ../..            # engine + its DE442 SPICE kernel + jplephem
    ./fetch_pyodide.sh              # Pyodide into dist/pyodide
    python build.py                 # everything else into dist/

Host `dist/` anywhere static (Vercel, GitHub Pages, Netlify). No keys, no backend.
