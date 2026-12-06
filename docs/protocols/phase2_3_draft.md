# Draft protocol: double lunar swingbys (Phase 2) and solar-gravity loops (Phase 3)

Status: draft, written on 6 December 2026, before any code or runs. It becomes binding only after it is reviewed and committed with "Draft" removed from the title.

## Why these come next

Phase 1 (`sarin loops`) showed that phasing loops let the 2035 single-flyby trajectory launch weeks earlier for a few m/s. Loops do not change two things:

- where the spacecraft leaves the Earth-Moon system
- how much the Moon can turn its path

Those two things decide which flyby dates, and so which escape directions, are reachable at all. Two flybys (Phase 2), or a long solar-perturbed loop (Phase 3), change both. Martin Ozimek pointed to these in December 2026, citing Dunham's work.

## Prior art to read first

The Fable 5.2 audit (`phase1_prior_art_audit_fable.md`) lists:

- Casalino & Lantoine 2020, J. Astronaut. Sci.: solar-perturbed double flybys reaching escape C3 of 2.5 to 3.2 km²/s²
- McElrath et al. 2012 (JPL): lunar flybys as an escape gateway, including a 2018 Mars case
- Nozomi (1998): 6.5 phasing revolutions, two lunar swingbys, a powered Earth swingby
- Farquhar & Dunham's double-lunar-swingby papers (ISEE-3, ISTP)

Before any Phase 2 or 3 claim, the novelty check runs again on the exact question.

## Phase 2: double lunar swingby (S1, loop, S2, escape)

- **T1 (patched conics).** At each flyby the Moon-relative v∞ keeps its size and only turns. List S1 to S2 pairs on a lunar v∞ graph (pump and crank angles), with flyby periapsis ≥ 100 km and the S1 to S2 transfer a whole or half number of revolutions (resonant or non-resonant). S2 must leave on a direction that reaches Mars, from a 0- or 1-revolution Lambert leg. Report flyby dates that two flybys reach and one cannot.
- **T2.** Multiple shooting with patch points at launch perigee, S1, the apogee between flybys, S2 and Earth-region exit. Sun, Earth and Moon point masses on DE442. Gradients from the state transition matrix.
- **Pass marks.**
    - Patch mismatch under 1 km and 1 mm/s.
    - Reproduce one published double-swingby cycle (ISEE-3 or Geotail) in DE421 mode: swingby dates within 1 day and radii within 10%.
    - Then the 2035 to 2041 launch periods, compared with Phase 0 and 1 at the same budgets.

## Phase 3: solar-gravity loops

- **Filter.** In the Sun-Earth rotating frame, a loop whose apogee lies in quadrants II or IV gains or loses energy from the solar tide, depending on its direction of motion. Keep only loops whose tide works in the needed direction. Apogee 0.8 to 1.5 million km.
- **T2.** The same multiple-shooting set-up, with arcs of 60 to 120 days, until the spacecraft leaves Earth's Hill sphere.
- **Robustness.** Monte Carlo over launch and burn errors (1σ: 1 m/s per burn and 0.5% of the launch C3). Pass if the 99% correction budget is under 30 m/s.
- **Method check.** A published low-energy lunar transfer (GRAIL, 2011), reversed, in DE421 mode.

## Phase 4 extension (both)

GMAT scripts for two flybys and long arcs. Gates: each flyby within 1 s and 1 km, each deterministic burn within 1 m/s, correction to Mars under 10 m/s.
