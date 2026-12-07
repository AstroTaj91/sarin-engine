# Protocol: re-optimise the 2041 Moon flyby with an upper inclination limit (Phase 1e)

Committed on 7 December 2026, before the run.

**Why.** The published 2041 Sarin-window solution leaves from a 91.6° parking orbit. The optimiser (`sarin-window/src/fb_opt.py`) had only a lower limit, i ≥ 28.5°. The Phase 1d checks withdrew the 2041 Moon-route result.

**Question.** Is there a 2041 lunar-flyby departure from a parking orbit reachable from a 28.5° launch site that beats the best direct launch (3655.02 m/s, 28.86°, Phase 1d), once ascent cost is counted?

**Method.** Same model and optimiser as the published solution (`fb_opt.Prob`, SLSQP, flyby at least 100 km, parking-orbit radius fixed), with one constraint added: i ≤ i_max.

- **Upper limits:** i_max = 29.0°, 35°, 45° and 60°.
- **Starting points:**
    - the published optimum (91.6°)
    - the Nelder-Mead seed (69.2°)
    - the solution at the next higher limit (continuation down the list)
- **Result per limit:** the lowest converged J that meets every constraint.
- **Net cost:** J + ascent(i) − ascent(28.86°), where ascent(i) = 1.05 × 465.1 m/s × (cos 28.5° − cos i).
- **Net saving:** 3655.02 m/s − net cost.

**Reporting.** Every limit's in-orbit J, inclination, flyby altitude, correction and net saving. If the best net saving is positive, GMAT checks that solution under the existing gates before any claim. If none is positive, 2041 is reported as "no Moon-flyby saving from a Florida-reachable parking orbit in this model", and the published 2041 saving is withdrawn.
