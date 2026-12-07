# Protocol: best direct launch window with loops, 3-loop launches, tilt limit (Phase 1c)

Committed on 7 December 2026, before any Phase 1c run. It closes three open items from Phase 1b.

## 1. Best direct launch window with loops

**Question.** If loops are placed in front of any direct departure (not only the best one), how far back does the direct family's launch period reach at each rocket budget, and which departure date gives the best window?

**Method (T2, same model and limits as Phase 1b).**

- **Anchors:** direct departures on 2035-06-14, 06-18, 06-22 and 06-28. Each anchor is the direct problem solved with its epoch fixed (`direct_scan`), and 06-28 is the refined optimum. The 06-14 and 06-28 runs already exist and are reused. Anchors are new direct departures, so each keeps its own inclination cap (its inclination + 0.5°).
- **Launch dates:** every 2 days, from 2 to 36 days before each anchor.
- **Loop counts:** at each date, every count from 1 to 3 whose equal-loop apogee fits 120,000 to 450,000 km. The cheapest feasible solution is kept (Phase 1b kept the fewest loops). On the 06-14 anchor, only the dates that Phase 1b left unconverged or that need more loops are re-solved.
- **Total per launch date:** the anchor's own direct total plus the loop extra.
- **Envelope:** for each launch date, the lowest total over direct with no loops and all anchors with loops.
- **Stopping rule:** going back in time, stop an anchor once two consecutive dates are above B3 + 25 m/s or do not converge.

**Measure.**

- The envelope's launch period (calendar days, earliest and latest) at B1, B2 and B3, and at B3 + 25 m/s and B3 + 50 m/s, to show how the window grows with rocket size.
- **"Best direct launch window"** is defined now: the anchor whose loops give the most launch days at B3. Ties are broken by the lower median total.
- The same counts for the Moon flyby with loops, for comparison.

## 2. 3-loop Moon-flyby launches, 26 to 37 days early

**Question.** Can the Moon route's launch period be pushed past 25 days early?

**Method.**

- Every day from 26 to 37 days before the 2035-06-25 flyby departure.
- 3 loops from the Kepler seed, then warm-started from the previous date's solution.
- If 3 loops fail, 4 loops from the Kepler seed (apogee about 290,000 to 330,000 km, further from the Moon's orbit).
- The cheapest feasible count is kept. Every failure is reported with its reason (which constraint is violated).

**Expected difficulty, stated before the run.** Three loops in 26 to 37 days need apogees of about 350,000 to 445,000 km. That is near the Moon's distance, so the 66,000 km Moon-distance limit and lunar perturbations may make some dates infeasible. A failure there is a result, not a bug.

## 3. Tilt limit (inclination cap) sensitivity

**Question.** How much do loop costs and the launch period depend on the cap on launch inclination? What cap is best once the lost Earth-rotation help is counted?

**Method.** Re-solve sample dates, warm-started from the base solution, with the cap set as follows.

- **Moon flyby** (source 28.50°): dates 2, 9, 13, 18 and 25 days early. Caps 28.51°, 29.0° (base), 29.5°, 30.0° and 31.0°.
- **Direct, 06-28 anchor** (source 30.74°): dates 5, 12 and 24 days early. Caps 30.75°, 31.2° (base), 31.7°, 32.2° and 33.2°.
- **Net cost** = loop extra + ascent penalty(actual launch inclination) − ascent penalty(source inclination), where ascent penalty(i) = 1.05 × 465.1 m/s × (cos 28.5° − cos i). This is the same estimate as Phase 1b change 7.
- **Measure:** the extra and the net cost against the cap, and the cap that minimises the net cost at each date. Report whether any Phase 1b launch-period count would change under the best cap.

## Pass marks and checks

- Phase 1's feasibility tolerances. Extras above 60 m/s are flagged, not counted.
- **Before any public claim:** a GMAT check of the new edge cases: the earliest direct-with-loops date at B3, and the earliest 3- or 4-loop flyby date, if any.
- A Fable 5.2 audit of the code changes and results before merging.

## Changes after the first run

All dated 7 December 2026, before any Phase 1c result was read beyond the lines quoted here.

1. **3 loops from the Kepler seed diverge.** The first 3-loop solve 26 days early ran 874 s and ended at 85° inclination with apogees above 470,000 km. The Phase 1b continuation had already shown the trend: the extra climbs from 8.4 m/s (23 days early) to 16.0 (24 days) and 27.6 (25 days) as the apogee nears 340,000 km and the closest Moon distance falls to 179,000 km. So 3 loops are now continued in half-day steps from the 25-day solution (to 30 days early). **4, 5 and 6 loops** are each continued day by day from a lead where the Kepler seed converges: 20, 24 and 28 days early. More loops keep the apogee lower, about 240,000 to 330,000 km.
2. **Direct anchors are run as one chain per loop count**, continued in launch lead. On failure, a chain retries from half a step back, then from the Kepler seed. The cheapest feasible count per date is taken afterwards. Anchor 06-28 (the optimum) gains 2 loops past 24 days early and 3 loops from 12 days early. Phase 1b ran it with 1 and 2 loops only.
3. **Compute moved to GitHub Actions** (`.github/workflows/phase1c-batch.yml`, one runner per chain, `tools/phase1c_chain.py`). On this workspace's 2 cores, solves near the Moon took over 20 minutes each. Results are committed to `data/phase1c/actions/` with the run id.
4. **Local results kept:**
    - The 06-18 anchor, 2 to 14 days early, all counts (`data/phase1c/direct_loops_anchor_0618_local.json`).
    - The tilt sweep's seven finished cases (`data/phase1c/tilt_sensitivity_2035.json`). The eighth case (direct, 24 days early) runs on Actions as chain T24.
