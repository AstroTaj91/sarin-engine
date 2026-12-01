# Lunar-rideshare flyby survey of new near-Earth asteroids (OPERATION ZEUS mission 1)

Question: which near-Earth asteroids discovered since 1 Dec 2025 could a small satellite, released on a
host rocket's trans-lunar trajectory (C3 = -1.9 km^2/s^2), fly past after one lunar flyby, on each launch
day from 2027 to 2031, and for how much of its own speed change?

- `new_neos.json`: JPL Small-Body Database query (first observed from 2025-12-01), 2,915 objects; 290 kept
  (orbit condition code 0-5, prograde).
- `run_rideshare.py` -> `ride_*.jsonl.gz` (trust T1: two-body asteroid orbits).
- `run_t2.py` -> `t2_*.jsonl.gz` (trust T2: asteroid paths integrated with Sun, Earth, Moon, Venus, Mars,
  Jupiter, Saturn), for the 100 asteroids within 300 m/s on any day. Adds `dv_typical`: the median cost over
  host approach directions (a host you don't choose).
- `make_finder.py` -> `finder.json`, used by the web app's Asteroid Finder.
Model: `src/sarin_engine/neo.py` (`rideshare`, `NBodyAsteroid`). Not yet reproduced in GMAT (that would be T3).
