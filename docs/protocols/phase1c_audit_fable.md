# Phase 1c audit (Fable 5.2, adversarial)

- **Auditor:** Claude Fable 5.2. **Date:** 7 December 2026.
- **Scope:** `loops.py` (`inc_max`), `compare.launch_window`, `tools/phase1c_chain.py`, `tools/phase1c_analyse.py`, `phase1c-batch.yml`, the new test, and `data/phase1c/*.json`.
- **State of the data:** `data/phase1c/actions/` did not exist at audit time, so no Actions chain was audited. `phase1c_analyse.py` reproduces `phase1c_summary.json` byte for byte; 11 tests pass. No solve was run and no source, data or test was changed.

## Findings

**1. BLOCKER — Direct gets 1 to 3 loops, the flyby gets 1 to 6.**
Evidence: `phase1c-batch.yml:22-25` runs F3half, F4, F5, F6; `:27-35` runs direct anchors with n ≤ 3 only. Three loops at 26 to 36 days need 350,000 to 436,000 km apogees, the regime where the flyby's 3 loops broke (extra 8.4, 16.0, 27.6 m/s, then failure at 05-30). Any "the flyby reaches earlier than direct with loops" result past 25 days early would come from the loop allowance, not from the Moon.
Fix: run n = 4, 5, 6 chains on the direct anchors for leads ≥ 24 days, or compare the families at ≤ 3 loops and report 4 to 6 loops separately.

**2. BLOCKER (for B3+25 and B3+50) — Both families are censored at the higher budgets.**
- The direct no-loop curve stops at 06-04 (`phase1c_analyse.py:49-52`; the family grid ends at −20 days). Its cost there is 3751.54 m/s, below B3+50 (3776.91). The "39 days, 06-04..07-12" is a data edge; extrapolation puts the true edge near 06-01. The loops' "+2 days" at B3+50 is therefore not shown.
- `FLAG = 60` (`:17, :25-27`) and `STOP_EXTRA_MS = 80` (`phase1c_chain.py:24`) drop extras that B3+25 and B3+50 allow (up to 75 and 100 m/s on the optimum anchor; 106 and 156 m/s for the flyby at B2 and B3).
- The flyby window is 24 days at all five budgets. That is the cap and the coverage, not physics.
Fix: extend the direct scan until it exceeds the largest budget on both sides, and assert that in the analysis. State every window as "with loop extra ≤ 60 m/s"; mark censored edges.

**3. MAJOR — Bridging counts days that failed, were flagged, or cannot exist.**
- Failed and flagged rows are dropped before `launch_window`, so they look unsampled and are bridged (`compare.py:245`). At B3+25 and B3+50 the bridged day is 06-03, where the only solve failed (`loops_2035_direct.json`: infeasible, 36.2°).
- Each anchor's day −1 is bridged (06-27 in the "25-day" best anchor), although a 1-day lead needs a loop shorter than the declared minimum (1.83 days).
- On 2-day anchors about half the span is unsampled: 06-14 has 6 sampled of 11, 06-18 has 8 of 15. The 06-28 anchor is on a 1-day grid, so the ranking compares unlike counts.
- The flyby uses `max_unsampled_gap_days=0`, direct uses 1 (`phase1c_analyse.py:97-99`).
- Only the widest run is returned. The isolated in-budget date 05-25 (06-14 anchor, 3708.6 m/s ≤ B3), counted in Phase 1b, disappears.
Fix: pass failed and flagged rows as sampled and over budget. Never bridge a lead below n × 1.83 days. Use one gap rule for both families. Headline the sampled days; give the span as "on a 2-day grid". Return every run.

**4. MAJOR — The optimum sits on the wrong date; the anchor fix is right but incomplete.**
- The 06-28 fix is correct: 3678.04 equals the 06-28T00:10 scan row and the Phase 1b loop source; the assert at `:81` guards the chains.
- `:53` appends the optimum (3676.91, epoch 06-27T12:10) to **06-28**, overwriting that date's 3678.02. The true date 06-27 fails B2 by rounding (3676.914 > 3676.9136), so B2 reports "06-28".
- `per_anchor_B3` splits one protocol anchor in two: "06-28" holds the Phase 1b 1 to 2 loops, "06-27" will hold D28n2 and D28n3. Neither can win fairly.
- The protocol still says "06-28 is the refined optimum"; the change log does not record the fifth anchor.
Fix: delete `:53` and compare with a 0.01 m/s tolerance. Re-run 1 to 2 loops from 06-27T12:10, or merge the two under one label, each with its own total. Log the change.

**5. MAJOR — The tilt conclusion is only partly supported.**
- Supported: extras fall monotonically with the cap in all 8 cases; no cap above base wins; base is within 1.64 m/s of the best tested cap. The lowest tested cap wins 7 of 8 (flyby, 13 days: base wins by 0.68 m/s).
- Not supported for direct: the best cap is the edge of the tested range (30.75°). Tightening costs about 1 m/s per degree (lead 24: 34.30 vs 33.86) while the penalty returns about 4.3 m/s per degree. The optimum probably lies below the source inclination, toward 28.5°, and was not tested.
- Model: 465.1 × cos i is correct in sign and for any site at or below latitude i. The 1.05 factor is unreferenced, adds at most 0.5 m/s and flips nothing. The conclusion needs ascent m/s to be worth at least about 0.7 in-space m/s; at 0.5, caps of 29.5° and 31.0° win (flyby, 13 and 25 days).
- Inclination is measured to the J2000 equator, about 0.2° (0.8 m/s) from the 2035 equator. It cancels across caps but not in the 28.5° floor.
- Deviations: direct cases ran from the 06-27T12:10 source and the Kepler seed, not "06-28, warm-started from base". The flyby 25-day case used 2 loops (the counted solution has 3). "Would any Phase 1b count change" is not reported.
Fix: add caps of 28.5°, 29.5° and 30.2° for direct. Report the 0.7 to 1.05 range. Restate as "no cap above base pays".

**6. MAJOR — Chain stop rules and silent truncation.**
- The chain stops on one extra above 80 m/s (`phase1c_chain.py:86`); the protocol says two consecutive dates above B3+25.
- No end reason is stored. A 345-minute timeout (`yml:15`; F4 has 18 leads at over 20 minutes each) looks like a physical edge.
- After a failure, the "half-step" is the midpoint of L and L−2s, the lead that just failed, from the same seed (`:68`). The first lead has no half-step.
- The violated constraint is not recorded, though protocol section 2 requires it.
Fix: store `ended_reason` and per-row violations; step from the last feasible lead; label timeout edges as censored.

**7. MAJOR — 4 to 6 loop solutions are fragile; GMAT targets.**
- Intermediate perigees sit on the 180 km floor in most flyby rows and move 180 to 690 km per loop.
- Extras rise once the Moon comes within about 230,000 km (27.6 m/s at 178,920 km; 35 and 59 m/s at 125,000 km). The 66,000 km limit never binds, so it is not the safeguard.
- Four loops pass 330,000 km apogee beyond about 32 days; only 5 and 6 loops stay lower at 37 days.
- J2 (about 0.2° of perigee drift per loop), drag, burn errors and statistical ΔV are not modelled. Closure error (1 to 3 km) exceeds the 0.1 km tolerance.
GMAT should fly: (i) the earliest counted 4, 5 and 6 loop dates; (ii) the counted row with the smallest Moon distance; (iii) a row with two or more perigees at 180 km, with 4×4 gravity and drag, then again at a 300 km floor; (iv) the feasible but unconverged 06-04 4-loop row; (v) a 1% trim-error case, reporting the miss at the lunar flyby.

**8. MINOR — Solver and bookkeeping.**
- The budget fallback takes the lowest-J cached point whatever its constraints (`loops.py:276-277`), which causes false failures. Feasible but unconverged rows are counted unmarked.
- `_moon_min` skips 0.05 day after each apsis (`:161, :229`), up to about 4,000 km. Re-check any row under 75,000 km.
- The cap rounds to +0.46° to +0.53° over the source (`:144`). An explicit `inc_max` is not validated.
- Feasible negative extras are not flagged.
- Workflow: no concurrency guard, so runs overwrite files; no commit, run id or package versions in the JSON; dependencies unpinned; the push loop exits 0 on failure (`yml:71`). T24's seed row is infeasible, and the analysis reads an untracked local file instead.
- Test: one case only. Add a failed date, gap 0, an impossible lead and a censored edge.

**9. NOTE — Carried over from Phase 1b.**
Totals omit about 9.4 m/s of ascent penalty for direct (30.74°) against 0 to 2 m/s for the flyby. The saving is about 106 m/s in orbit and about 115 m/s ascent-equivalent, which is conservative for the flyby. The direct curve steps 2.65 m/s between 06-26T12 and 06-27T00 (two branches), so B2 and B3 carry about ±3 m/s. The flyby uses one stored departure against five direct anchors. With loops, the spacecraft must make the 450 to 735 m/s departure burn itself.

## Verdict

May be stated now, as T2 and before GMAT:

- "At the direct optimum plus 50 m/s, direct launches cover 30 consecutive days (06-08..07-07). Loops of 1 to 3 revolutions on the anchors solved so far add 06-04..06-07."
- "The Moon route with 1 to 5 loops and loop extra ≤ 60 m/s covers 24 consecutive sampled days (05-31..06-23), plus 06-25, within 50 m/s of its own minimum. Lower bound: one flyby."
- "No inclination cap above the base caps lowers the ascent-inclusive cost in 8 sampled cases. Lower caps for direct are untested."

May be stated once the chains land, and only after findings 1 to 4 and 6 are fixed: the best direct anchor at B3, as sampled days; direct against flyby reach at equal loop counts; 4 to 6 loop flyby dates as "T2, pending GMAT", with the earliest date called censored if a chain timed out.

Not to be stated: any B3+25 or B3+50 window; "base caps within 1.6 m/s of best" for direct; any day counted through a bridge.
