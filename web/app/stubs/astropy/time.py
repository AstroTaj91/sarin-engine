import math


def _jd_from_iso(s):
    s = s.strip().replace("T", " ")
    d, _, t = s.partition(" ")
    y, m, dd = (int(x) for x in d.split("-"))
    h = mi = 0
    sec = 0.0
    if t:
        parts = t.split(":")
        h = int(parts[0]); mi = int(parts[1]) if len(parts) > 1 else 0
        sec = float(parts[2]) if len(parts) > 2 else 0.0
    a = (14 - m) // 12
    yy = y + 4800 - a
    mm = m + 12 * a - 3
    jdn = dd + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045
    return jdn - 0.5 + (h + mi / 60 + sec / 3600) / 24


def _iso_from_jd(jd):
    z = math.floor(jd + 0.5)
    f = jd + 0.5 - z
    a = z + 32044
    b = (4 * a + 3) // 146097
    c = a - 146097 * b // 4
    d = (4 * c + 3) // 1461
    e = c - 1461 * d // 4
    m = (5 * e + 2) // 153
    day = e - (153 * m + 2) // 5 + 1
    month = m + 3 - 12 * (m // 10)
    year = 100 * b + d - 4800 + m // 10
    secs = round(f * 86400, 3)
    if secs >= 86400:
        return _iso_from_jd(z + 0.5 + 1e-9)
    h = int(secs // 3600); mi = int((secs % 3600) // 60); s = secs - h * 3600 - mi * 60
    return f"{int(year):04d}-{int(month):02d}-{int(day):02d} {h:02d}:{mi:02d}:{s:06.3f}"


class _Delta:
    def __init__(self, days):
        self.jd = days


class Time:
    def __init__(self, val, format=None, scale="tdb"):
        self.jd = float(val) if format == "jd" else _jd_from_iso(val)

    def __sub__(self, other):
        return _Delta(self.jd - other.jd)

    def __add__(self, days):
        return Time(self.jd + float(days), format="jd")

    @property
    def iso(self):
        return _iso_from_jd(self.jd)
