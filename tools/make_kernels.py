"""Rebuild the SPICE kernels bundled with the Sarin Engine, from NAIF's own file.

Usage:
    1. Download https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de442.bsp (114 MB).
    2. python tools/make_kernels.py path/to/de442.bsp

What it does, and refuses to do otherwise:
    - checks the file's MD5 against the value NAIF publishes in aa_checksums.txt (pinned below);
    - cuts the 2025-01-01 to 2051-01-01 TDB slice of all 14 segments (src/sarin_engine/data/kernels/
      de442_2025_2051.bsp) with jplephem's excerpt tool, which copies JPL's Chebyshev coefficients;
    - checks the slice against the full file read by NAIF's own CSPICE toolkit (spiceypy);
    - writes planet_centers_2025_2051.bsp, which places the centres of Mars, Jupiter, Saturn, Uranus,
      Neptune and Pluto (NAIF 499...999) at their system barycentres. DE ephemerides only contain the
      barycentres, and GMAT's SPICE mode models planet centres. For Mars the true offset is under
      0.3 m (Phobos and Deimos), far below anything the engine resolves;
    - writes de442_provenance.json with every hash and check result.

Needs: pip install jplephem spiceypy numpy
"""
import datetime
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import spiceypy as sp
from jplephem.excerpter import write_excerpt
from jplephem.spk import SPK
from jplephem.daf import DAF

NAIF_MD5 = {"de442.bsp": "446656322267e7b819a26cb08a0d8718"}  # aa_checksums.txt, 2025-02-06
NAIF_URL = "https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de442.bsp"
START, END = "2025-01-01", "2051-01-01"
JD_START, JD_END = 2460676.5, 2470172.5
OUT = Path(__file__).resolve().parent.parent / "src" / "sarin_engine" / "data" / "kernels"


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(full):
    full = Path(full)
    got = md5(full)
    want = NAIF_MD5[full.name]
    if got != want:
        sys.exit(f"MD5 {got} does not match NAIF's published {want}; refusing to build.")
    print(f"MD5 matches NAIF's published value: {got}")

    OUT.mkdir(parents=True, exist_ok=True)
    cut = OUT / "de442_2025_2051.bsp"
    with open(full, "rb") as fin, open(cut, "w+b") as fout:
        spk = SPK(DAF(fin))
        summaries = spk.daf.summaries()
        write_excerpt(spk, fout, JD_START, JD_END, summaries)
    # DAF files are made of 1024-byte records. jplephem's excerpt tool can leave the last record short,
    # which NAIF's CSPICE (and so GMAT) refuses to read (SPICE(DAFBEGGTEND)). Pad it to a whole record.
    size = cut.stat().st_size
    if size % 1024:
        with open(cut, "ab") as f:
            f.write(b"\0" * (1024 - size % 1024))
    print(f"wrote {cut.name} ({cut.stat().st_size:,} bytes)")

    # Every segment of the slice, read by NAIF's CSPICE and by jplephem, against the full file read by CSPICE.
    jd = np.linspace(JD_START + 1, JD_END - 1, 6000)
    et = (jd - 2451545.0) * DAY
    pairs = [(0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (0, 6), (0, 7), (0, 8), (0, 9),
             (0, 10), (3, 301), (3, 399), (1, 199), (2, 299)]

    def cspice(kernel):
        sp.kclear()
        sp.furnsh(str(kernel))
        out = {(c, t): np.array([sp.spkgeo(t, e, "J2000", c)[0] for e in et]) for c, t in pairs}
        sp.kclear()
        return out

    ref, cut_cs = cspice(full), cspice(cut)
    ex = SPK.open(str(cut))
    worst_cs = max(float(np.abs(cut_cs[k][:, :3] - ref[k][:, :3]).max()) for k in pairs)
    worst_jp = max(float(np.abs(ex[k].compute(jd).T - ref[k][:, :3]).max()) for k in pairs)
    worst = max(worst_cs, worst_jp)
    print(f"slice read by CSPICE vs full file: {worst_cs * 1e6:.3f} mm; slice read by jplephem: {worst_jp * 1e6:.3f} mm")
    if worst > 1e-3:
        sys.exit("slice disagrees with the full kernel by more than 1 m; refusing to continue.")

    # Planet centres at system barycentres, for GMAT's SPICE mode.
    centers = OUT / "planet_centers_2025_2051.bsp"
    if centers.exists():
        centers.unlink()
    et0 = (JD_START - 2451545.0) * DAY
    et1 = (JD_END - 2451545.0) * DAY
    h = sp.spkopn(str(centers), "SARIN PLANET CENTRES", 4096)
    names = {499: "MARS", 599: "JUPITER", 699: "SATURN", 799: "URANUS", 899: "NEPTUNE", 999: "PLUTO"}
    for body, name in names.items():
        states = np.zeros((2, 6))
        sp.spkw08(h, body, body // 100, "J2000", et0, et1, f"{name} CENTRE AT BARYCENTRE", 1, 2, states,
                  et0, et1 - et0)
    sp.spkcls(h)
    print(f"wrote {centers.name} ({centers.stat().st_size:,} bytes)")

    prov = {
        "source_file": full.name,
        "source_url": NAIF_URL,
        "source_md5": got,
        "source_md5_matches_naif_aa_checksums": True,
        "ephemeris": "JPL DE442 (integrated 13 May 2024; NAIF generic kernel dated 2025-02-06)",
        "slice_file": cut.name,
        "slice_span_tdb": [START, END],
        "slice_segments": "all 14 DE442 segments",
        "slice_sha256": sha256(cut),
        "slice_vs_full_worst_km": {"read_by_cspice": worst_cs, "read_by_jplephem": worst_jp},
        "planet_centers_file": centers.name,
        "planet_centers_sha256": sha256(centers),
        "planet_centers_note": "NAIF 499, 599, 699, 799, 899, 999 placed at their system barycentres "
                               "(zero offset), for GMAT's SPICE mode. Mars offset in reality < 0.3 m.",
        "cspice_version": sp.tkvrsn("TOOLKIT"),
        "built_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
    }
    (OUT / "de442_provenance.json").write_text(json.dumps(prov, indent=2) + "\n")
    print(json.dumps(prov, indent=2))


DAY = 86400.0

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
