# Protocol: launch periods with loops for the 2037, 2039 and 2041 windows (Phase 1d)

Committed on 7 December 2026, before any Phase 1d run. Same model, limits and counting as Phase 1c (`phase1c_direct_window_3loops_tilt.md`, change log included), applied to the three other weak windows of the Sarin window paper.

## Question

For each window, how many unbroken launch days does each option give at three rocket budgets: direct, direct with loops, and the Moon flyby with loops? Does the 2035 pattern hold? In 2035 only the Moon route flies on a rocket sized for it, and loops narrow the gap once the rocket has 50 m/s to spare over the best direct launch.

## Method (T2)

1. **Direct optimum.** Solve the direct problem (`compare.direct_family`): the optimum, then fixed launch dates every 2 days for ±24 days. Then a 0.5-day fixed-epoch scan for ±2 days around the best date (`compare.refine_direct_optimum`). The best of these is the direct optimum and the one direct anchor.
2. **Moon route with loops.** Start from the stored Sarin-window solution for the window (`sarin_windows.json`). Run continuation chains (`tools/loop_chain.py`, the Phase 1c chain runner with a window option; same retry and stop rules as Phase 1c) with:
    - 1 loop: 2 to 11 days early
    - 2 loops: 4 to 26 days early
    - 3 loops: 6 to 26 days early
    - 4 loops: 8 to 26 days early
    - all on a 1-day grid
3. **Direct with loops.** The same four chains, from the direct optimum.
4. **Inclination caps** as in Phase 1c: the larger of 29.0° and the source inclination + 0.5°.
5. **Budgets:**
    - B1 = flyby total + 50 m/s
    - B2 = direct optimum
    - B3 = direct optimum + 50 m/s
    - Larger budgets are not reported.
6. **Counting:** `compare.launch_window`. Failed or flagged dates (extra > 60 m/s) break windows. One unsampled day may be bridged for direct with no loops (its grid is 2 days); the loop chains are daily.

## Declared before running: the 2041 inclination

The stored 2041 flyby solution leaves from a 91.6° parking orbit; the other windows use 28.5°. The flyby optimiser had a lower inclination limit only. From a 28.5° launch site, a near-polar orbit forgoes about 440 m/s of Earth-rotation help (1.05 × 465.1 m/s × (cos 28.5° − cos i)). The direct optimum is expected near 28.5° to 31°. For 2041, therefore, the following are reported beside the in-space burns:

- the ascent-penalty-adjusted comparison
- a statement that the published 2041 saving assumes a near-polar parking orbit

No 2041 claim is made without this caveat.

## Pass marks and checks

- Phase 1c feasibility tolerances apply. Each chain stores its end reason.
- GMAT (`loops-gmat`): for each window, the earliest counted Moon-route-with-loops date and the earliest counted direct-with-loops date at B3, before any public claim.
- A Fable 5.2 check of the final numbers.
