# Phase 1c final check (Fable 5.2)

- **Auditor:** Claude Fable 5.2. **Date:** 7 December 2026.
- **Scope:** the eight draft claims against the saved Phase 1c files, including all 20 Actions chains.
- **State:** `phase1c_analyse.py` reproduces the summary byte for byte. No chain was cut off. Nothing was solved or changed. The checkout has no git history, so run ids and the GMAT queue were not inspected.

## Claims

**1. NEEDS REWORDING.** Numbers are right.
- At B2 the direct optimum itself flies on 27 June, by definition.
- 30 May comes only from the half-day step (25.5 days early, launch 20:01, 34.98 m/s). The 26-day solve that day failed with 3, 4 and 5 loops. On the daily grid it is 24 days.
- Wording: "At B1 no direct option flies; at B2 only the direct optimum on 27 June. The Moon route with loops covers at least 25 dates in a row, 30 May to 23 June (30 May from a half-day step)."

**2. NEEDS REWORDING.** 30, 36, 25 and 40 days reproduce, as do 25, 27, 29 and 31 May.
- 1 June has three solves, all from the 27.5 June departure: two stopped at 900 evaluations close to feasible (30.4 and 43.8 m/s, 0.5 to 0.7 deg over the cap), one converged at 323 m/s.
- The 14, 18 and 22 June departures were never tried on 1 June.
- 29 May is in budget only with 4 loops; 3 loops miss by 0.15 m/s.
- Wording: "at least 36 days; 1 June unresolved, not shown infeasible" and "either route 40 days, 39 with up to 3 loops".

**3. NOT SUPPORTED as written.** The two family windows are unchanged, but other results change:
- Either route: 39 days with up to 3 loops, 40 with 4.
- 22 June departure: 17 days (4 to 20 June) with up to 3 loops, 23 with 4 and 5. 18 June: 15 against 21.
- The cost example mixes dates. At 20 to 23 days early: 4 loops 5.2 to 7.8 m/s, 3 loops 6.2 to 8.4, 2 loops 14.9 to 16.3. The 30.8 m/s is 2 loops at 25 days early (4 loops 25.8, 3 loops 27.6).
- Wording: "4 and 5 loops widen neither family's combined window, but add 29 May to the either-route window and 6 days to the 22 June departure's window. Against 3 loops they save under 2 m/s."

**4. NEEDS REWORDING.** The cost rise is fair; the convergence part is not.
- Fair: in converged rows the extra is 13 to 34 m/s at 219,000 to 240,000 km from the Moon and 13 to 49 m/s (median 35) at 128,000 to 187,000 km. Every departure and loop count meets it on the same launch dates, 31 May to 3 June. That is a calendar date, not a lead time.
- Not a wall: three chains cross it. The 18 June departure with 3 loops fails on 31 May, then converges on 29 and 27 May (41.5 and 30.3 m/s).
- Likely artefact: 13 failed rows are close to feasible (extras 8 to 44 m/s) and stopped at 900 evaluations, one of them 310,000 km from the Moon (finding 8).
- Wording: "For launches around 31 May to 3 June the loops pass within about 240,000 km of the Moon and the extra burn climbs to 25 to 50 m/s. Many solves there stop at the evaluation limit, so early edges are lower bounds."

**5. NEEDS REWORDING.** Figures are right. Add: 5 loops at 25 days early stopped at 900 evaluations close to feasible, so that limit is the solver's; 4 loops at 26 days "converged" at 9,700 m/s (spurious); 6 loops had only two cold starts (28 and 29 days).

**6. NEEDS REWORDING.** The rule gives 22 June, but bookkeeping decides it.
- The 27.5 and 28 June anchors are 12 hours and 1.1 m/s apart. Merged, they cover 3 to 26 June daily: 24 days against 23.
- By solved dates, the protocol's original rule, 28 June wins 23 to 12.
- 22 June needs 5 loops on 2 June and 4 loops on 29 and 31 May.
- Wording: "No single best departure. 22 June and 27.5/28 June each give 23 to 24 days; 22 June reaches 29 May with 4 and 5 loops, 28 June needs only 1 or 2."

**7. NEEDS REWORDING.** The Moon-route sentence is supported (largest gain 0.84 m/s). Direct caps and gains reproduce.
- At 24 days early three of five lower caps failed; 29.5 deg is the edge of what converged.
- "Overstated" holds only with ascent counted. The in-space extra is higher at the lower cap (35.9 against 33.9 m/s), and budgets are in-space.
- "No launch-day count would change" was not tested. Lower caps fail more at the edge, and 29 May with 3 loops would flip in.
- At half the exchange rate the gain shrinks to 0.1 to 1.6 m/s.

**8. NEEDS REWORDING.** The six cases exist and match counted rows. Queue state could not be verified, and `loops-gmat.yml` does not trigger on `data/phase1c/**`. Say "prepared" unless a run id is recorded.

## Remaining objections (earlier findings)

- **Finding 1.** The flyby had half-day steps; direct did not.
- **Finding 3.** Per-anchor spans bridge unsolved days (11 of 23 for 22 June). No-loop days interpolated from the 2-day grid are reported as sampled.
- **Finding 7.** Not queued: the counted row closest to the Moon (128,000 km), a feasible but unconverged row (6 are counted), the 300 km floor, the trim-error case, and the isolated 25 May date.
- **Finding 8.** Unchanged; it now sets most early edges.
- **Findings 2, 5, 6.** Answered. **Finding 4:** see claim 6.
