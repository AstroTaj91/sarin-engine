# The Moon-route GMAT flyby-altitude misses: cause and fix

7 December 2026. This replaces an earlier version of this note, which gave the wrong cause.

## Symptom

Moon-route loop cases passed every GMAT gate except the 1 km flyby-altitude gate, which they missed by:

- 1.5 to 9.2 km in 2035 (Phases 1 and 1c)
- 26 km in 2039
- 26 km in 2037, where the Mars correction also came out above 10 m/s

Direct launches with loops passed.

## Cause: the GMAT check script burned too early

The engine's departure burn is applied at the stored departure state of the Sarin-window solution. On the loop orbit, that state sits slightly past perigee:

- 0.018° to 0.114° of true anomaly (2 to 13 km)
- 0.0935° in 2039 and 0.0872° in 2037

There the spacecraft still has a little radial velocity. `write_loop_script` stopped the last loop at `Sat.Earth.Periapsis` and applied the fixed EME2000 burn there, a few seconds early.

Claude Fable 5.2 found this in its Phase 1d check (`phase1d_final_check_fable.md`). Its replay from GMAT's saved 2039 state showed:

- GMAT's loop orbit matches the engine's: semi-major axis to 11 m, apsides to 10⁻⁶ degrees.
- Applying the unmodified burn at the engine's burn point lands within the gate.

## What was wrong in the earlier note

The earlier version said GMAT's line of apsides had turned over the loops because of model details, and fixed the miss by re-aiming the burn from GMAT's state using the engine. Both parts were wrong:

- The "turn" was the engine's own burn point.
- The re-aim compensated for the script's early burn, which makes that check partly circular: the engine computed the fix and GMAT then flew it.

The re-aimed case files are kept for the record (`data/phase1c/gmat_cases_flyby_retargeted.json`, `data/phase1d/gmat_cases_flyby_2039_retargeted.json`) but no longer count as checks. `tools/gmat_retarget.py` has been removed.

## Fix and result

`write_loop_script` now coasts from the last perigee to the true anomaly of the engine's burn point (`Sat.Earth.TA`), and only then applies the burn (`_burn_true_anomaly_deg`).

`loops-gmat` run 47818814035 (`data/gmat_loops_all_cases_results.txt`) flies every loop case, with the engine's departure burns unchanged. **All 18 cases pass every applicable gate:**

| Case | Result |
|---|---|
| 2035 Moon route, 1 to 5 loops (8 cases) | flyby altitude within 0.33 km of the engine's; Mars correction 2.5 to 2.6 m/s |
| 2037 Moon route, 4 loops (8 Aug) | 190.17 km against 189.98 km; Mars correction 0.94 m/s |
| 2039 Moon route, 2 loops (13 Sep) | 142.35 km against 142.07 km; Mars correction 1.37 m/s |
| Direct with loops (2035 ×5, 2037, 2039, 2041) | Mars correction 1.2 to 3.3 m/s |

The diagnostic that reports GMAT's full pre-burn state and replays the engine's flyby from it (`explain_flyby_miss`) stays in the check, as a diagnostic only.
