# Phase 1d final check (Fable 5.2)

- **Auditor:** Claude Fable 5.2. **Date:** 7 December 2026.
- **Scope:** the four draft claims against the saved files on `feat/phase1d-windows-2037-2041` (f110dc4).
- **State:** `phase1d_analyse.py` reproduces every draft number. Nothing was changed and no solve was run. One short replay of the saved 2039 GMAT state supports claim 3. The 2037 GMAT results are not in the repo.

## Claims

**1. NEEDS REWORDING.** The numbers reproduce. Five corrections:

- **2037 direct, no loops.** "28" bridges two failed dates: 25 August crashed and 4 September hit the iteration limit (3878.0 m/s, in budget). The script drops failed direct dates and interpolates across them; the protocol says failed dates break windows. On solved dates it is 25 days (27 August to 20 September) if 4 September is accepted, and 15 days (6 to 20 September) under the rule as written. Direct with loops (30) and either route (45) stand: loop rows cover both dates.
- **2039.** 11 October is interpolated, 0.12 m/s inside the budget. On solved dates: 27, 39 and 39.
- **Loop counts.** 2039's 40 needs 4 loops; with up to 3 it is 36. Its four earliest dates (2 to 5 September) stopped at 900 evaluations. 2037 and 2041 have no direct 4-loop chain, so 2041 is "at least 28" too. Compare windows at up to 3 loops: at least 30, 36, at least 28.
- **Savings.** The flyby total leaves out the flyby's own correction burn (1.55 m/s in 2037, 0.35 in 2039); direct totals include theirs. Like for like: 67.8 and 81.5 m/s. 67.8 matches the paper's "68".
- **2041.** 441.6 and 339 m/s are right. Drop "either 44": it joins a 91.6° orbit and a 28.9° orbit in one launch period. The 25 is the grid limit (16.5 m/s extra at 26 days early).

Wording for 2037: "At B3: direct 25 solved days (28 interpolated; two dates inside failed), direct with 1 or 3 loops at least 30, Moon route with loops 24, either route 45. Saving 67.8 m/s."

**2. NEEDS REWORDING.** The pattern holds in the numbers, with these limits:

- B1 is 19 m/s (2037) and 32 m/s (2039) below the direct optimum, so direct is excluded by construction.
- The 24th Moon-route day at B2 and B3 rests on one row just under the 60 m/s flag (59.4 in 2037, 57.7 in 2039).
- Direct late dates are uncapped in inclination: 31.4° on 20 September 2037 and 33.5° on 10 October 2039, worth 12 and 22 m/s of uncounted ascent penalty. The Moon route is capped at 29.0°.

Wording: "As in 2035, B1 lies below the direct optimum and admits only the Moon route with loops: 23 days in a row. At B3, direct with loops gives at least 30 days (2037) and 36 to 40 days (2039), against 24."

**3. NOT SUPPORTED as written.** The figures are right; the mechanism is wrong.

- **GMAT's apsides did not turn.** The "rotation of the perigee" is the engine's own burn point. In the saved cases the departure burn sits 0.018° to 0.114° past the last loop's perigee (2.0 to 13.1 km; 2039: 0.0935°, 10.73 km). The loop still has 1.7 to 11.2 m/s of radial velocity there, which the burn removes. These angles match the doc's table to three figures and come from the case files alone.
- **The check script burns early.** It stops at `Sat.Earth.Periapsis` and applies the fixed burn there.
- **2039, from the saved GMAT state.** GMAT's pre-burn orbit matches the engine's (semi-major axis to 11 m, apsides to 10⁻⁶ degrees). Coasted 0.98 s to the engine's burn point, GMAT's state differs by 1.9 m and 1.7 mm/s. The unmodified burn there gives 142.41 km against 142.09 km: 0.33 km, inside the gate. GMAT's loops run 0.33 s late; burning at the engine's epoch instead gives 151.1 km.
- **Remove** "model details such as constants or ephemeris handling" and "sensitive in exactly the way Martin Ozimek warned".
- **The re-aim is partly circular.** GMAT's state goes to the engine, the engine solves the fix in its own flyby model, and GMAT flies it. That shows the flyby and Mars legs close in GMAT with a small correction. It does not show the engine's burn reproduced unchanged. The 0.07 to 0.43 m/s is the cost of the script's early burn, not a navigation cost.
- **Independent check, not yet run.** GMAT applies the unmodified burn at the engine's burn point (stop on true anomaly), for all seven cases, before v3. Prediction: the queued 2037 case (0.087°, 10.0 km) fails the altitude gate as it stands.

Wording: "The first GMAT check applied the departure burn at the last loop's perigee; the engine burns 0.02° to 0.11° later (2 to 13 km). That moved the flyby by 1.5 to 9.2 km (2035) and 26 km (2039). With the burn re-aimed by 0.07 to 0.43 m/s, all 7 cases pass every gate."

**4. SUPPORTED, with one wording change.** Both cases pass and both are the earliest direct-with-loops dates at B3. A direct case has no flyby gate, so say "every gate that applies". The same misplaced burn (9.7 and 2.7 km) is absorbed by the 2.2 to 2.4 m/s Mars correction. 2037 is pending.

## Other objections

- **Missing chains.** D2037n2, D2037n4 and D2041n4 have no data; F2037n4 and F2039n4 were cut off. Early edges are lower bounds.
- **GMAT dates.** The Moon-route cases are the earliest B1 dates (8 August 2037, 13 September 2039). The protocol names the earliest B3 dates (7 August, 12 September), which are the weakest rows.
- **Unconverged rows.** 12 counted rows stopped at 900 evaluations.
- **2037 stored flyby.** Its correction burn (1.55 m/s) is above the paper's own 1 m/s check.

## The Zenodo preprint and 2041

The published 2041 result is affected. The paper's check is "inclination at least 28.5°", so 91.6° passed, and "compares like with like" is untrue for 2041. Text to add:

"The 2041 solution leaves a 91.6° parking orbit. Its saving (102.8 m/s here) counts in-orbit burns only. From a 28.5° site that orbit costs about 440 m/s more to reach than the direct launch's 28.9° orbit, so the 2041 flyby is about 340 m/s worse than direct. Whether a 2041 saving exists near 28.5° is not known."

Withdraw 2041 from the list of windows until it is re-optimised with an upper inclination limit. The 2041 GMAT pass confirms the trajectory, not the comparison. Check the parking inclination of every other published solution.
