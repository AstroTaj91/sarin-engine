# Why the Moon-route loop cases missed GMAT's flyby-altitude gate, and the fix

7 December 2026. These are diagnostics, not gates; the gates were not changed.

## Symptom

Every Moon-route loop case except one passed every GMAT gate except the 1 km flyby-altitude gate, which they missed by 1.5 to 9.2 km. The Mars correction stayed at 3.0 to 5.1 m/s. Direct launches with loops passed every gate.

## What GMAT and the engine disagree on

GMAT now reports its full state just before the departure burn (`loops-gmat` run 47768127068). Against the engine, in the engine's local frame:

| Case | Time at last perigee | Along-track position | Out-of-plane position | Flight-path velocity component | Rotation of the perigee |
|---|---|---|---|---|---|
| 1 loop, 16 Jun | −0.08 s | −2.0 km | 0.00 km | +1.7 m/s | 0.018° |
| 2 loops, 12 Jun | −0.03 s | −2.1 km | 0.00 km | +1.7 m/s | 0.018° |
| 2 loops, 31 May | −0.86 s | −13.1 km | −0.01 km | +11.0 m/s | 0.114° |
| 3 loops, 30 May | −0.14 s | −6.4 km | 0.00 km | +5.4 m/s | 0.056° |
| 4 loops, 31 May | −0.18 s | −4.9 km | 0.00 km | +4.1 m/s | 0.043° |
| 5 loops, 1 Jun | −0.05 s | −4.5 km | 0.00 km | +3.8 m/s | 0.039° |

Radius and speed agree to metres and mm/s. So both programs reach the same orbit at the same time, but GMAT's line of apsides has turned by 0.02° to 0.11° over the weeks of loops. The engine and GMAT model the Earth-orbit loops with the same bodies (Sun, Earth, Moon point masses), so the small difference comes from model details such as constants or ephemeris handling. Which detail it is has not been isolated.

## Why that misses the gate

The engine's departure burn is a fixed vector in the EME2000 frame. Applied at a perigee that has turned slightly, it sends the spacecraft to the Moon by a slightly different path. The engine re-flew its own model from GMAT's departure state with the same burn. It reproduced GMAT's flyby altitude to within 0.07 km in every case, which is 100% to 105% of the miss. So the flyby leg agrees between the two programs, and the miss is entirely the turned perigee. Pointing the same burn along GMAT's local velocity makes the miss larger (`data/phase1c/gmat_miss_vnb_prediction.json`).

## The fix, as operations would do it

In operations, the departure burn is re-targeted from the tracked state. From GMAT's departure state, the engine found the change to the burn that restores its flyby altitude and time exactly (`data/phase1c/gmat_miss_retarget.json`): 0.07 to 0.43 m/s, almost all in the in-plane direction perpendicular to the velocity.

GMAT then flew these re-aimed burns (`loops-gmat` run 47769389490; `data/phase1c/gmat_retargeted_results.txt`). **All 6 cases pass every gate:** flyby altitude 123.62 against 123.69 km (the same agreement as the no-loop check), flyby time within 0.006 s and Mars correction 2.50 to 2.60 m/s.

## What this means for the claims

The Moon-route-with-loops cases are reproduced in GMAT once the departure burn is re-targeted from GMAT's own state. The re-target costs 0.07 to 0.43 m/s, which is negligible next to the 10 m/s correction allowance and the 50 m/s budget margins. The flyby is sensitive in exactly the way Martin Ozimek warned. A flight would re-target the departure burn after the loops, as STEREO and TESS did.
