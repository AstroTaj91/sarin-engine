"""Provenance: every run records exactly what produced its numbers, so any result can be rerun."""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import platform
import subprocess
import sys
from importlib import metadata
from pathlib import Path

from . import __version__, ephem

_PKGS = ["numpy", "scipy", "astropy", "jplephem", "de421", "spiceypy", "gmat-run"]


def _git_commit() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return None


def sha256(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def manifest(command: str, args: dict, outputs: list[str | Path] | None = None, extra: dict | None = None) -> dict:
    vers = {}
    for p in _PKGS:
        try:
            vers[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            pass
    return {
        "engine": "sarin-engine",
        "engine_version": __version__,
        "git_commit": _git_commit(),
        "command": command,
        "args": args,
        "utc": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "packages": vers,
        **ephem.describe(),
        "outputs": {str(o): sha256(o) for o in (outputs or []) if Path(o).is_file()},
        **(extra or {}),
    }


def write_manifest(path: str | Path, **kw) -> Path:
    path = Path(path)
    path.write_text(json.dumps(manifest(**kw), indent=2))
    return path
