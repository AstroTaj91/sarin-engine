# Phase 1d novelty check: claims A to D for the v3 preprint

Auditor: Claude Fable 5.2. Date: 7 December 2026. Stance: adversarial (assume it is already published).
Builds on `phase1_prior_art_audit_fable.md`; sources already covered there are named, not re-described. Only pages opened in this pass are numbered below.

## 1. Dunham IAC-13: verified record

> Dunham, D. W., Farquhar, R. W., Eismont, N., Chumachenko, E., Aksenov, S., Genova, A., Horsewood, J., Furfaro, R., Kidd, J. N. Jr. [and Fedorenko, Y.], "Using Lunar Swingbys and Libration-Point Orbits to Extend Human Exploration to Interplanetary Destinations," Paper IAC-13,A5,4-D2.8,8,x18603, 64th International Astronautical Congress, Beijing, China, 23-27 September 2013. Proceedings of the International Astronautical Congress, Vol. 3, pp. 1932-1941, IAF. ISBN 978-1-62993-909-4, ISSN 0074-1795.

What each source confirms:

| Item | Source |
|---|---|
| Paper code `IAC-13,A5,4-D2.8,8,x18603`, title, ten authors in the order above (Fedorenko tenth) | IAF archive [1] |
| Symposium A5 (Human Exploration of the Solar System), joint session 4-D2.8, order 8 | IAF paper record [2] |
| Congress name, Beijing, 23-27 September 2013, Vol. 3, pp. 1932-1941, ISBN, ISSN, Scopus id 84904605721 | University of Arizona record [3] |

Open points:

- **Author count differs.** IAF lists ten authors; the Arizona/Scopus record lists nine (no Fedorenko). Check the title page of Taj's copy and cite what it prints.
- **No DOI** on either record. Manuscript is "authorized access only" at IAF [1].
- "IAC-13 A5.4-D2.8.8" is the same paper in the older dotted style.
- **I still have not read the full text.** The abstract promises Mars trajectories in the future tense and never mentions launch windows [1][3]. Taj's copy decides whether it holds Mars launch-period numbers; I cannot.

## 2. Verdicts

### A. Four-option launch-period comparison, 2035: PARTLY

Already published:

- Loops in front of a lunar flyby to widen an interplanetary launch period: AAS 04-130 and its companion launch-window paper by Corral, Jehn and Campagnola, where a no-loop launch gets about two days a month [4]. Also Casalino & Lantoine 2020 (earlier audit).
- **Closest new find: Landau, AIAA 2012-5134** [5]. It treats the **2033 and 2035** Mars opportunities, slides departure 28 days either side of the optimum, and compares departure windows, backups and delta-v for LEO, high Earth orbit, high lunar orbit and Earth-Moon L2, with lunar gravity assists reshaping the high orbit. It also notes the 2035 escape direction lies near the Moon's orbit plane, which agrees with the engine's 3.4 to 7.2 degrees.
- Direct launch with loops: flown by Mars Orbiter Mission, 2013 (six perigee burns before injection, chosen because the rocket was small) [6]; Loucks, Goff, Carrico and Hardy, AAS 18-447, use 1 to 4 loops of about 10 days before a Mars injection [7].
- Dunham 2014 (ISSFD) and Dunham 2018 (IAC-18,A5,2,2) describe phasing-orbit rendezvous but give no Mars launch-period numbers [8][9].

Not found: one table that puts direct, direct with loops, flyby, and flyby with loops on the same budget, in one ephemeris model, for a single unpowered flyby from a 200 km orbit in 2035. Landau is the nearest and differs (crewed staging nodes, 180-day transfer, backup-opportunity metric).

### B. 106 m/s saving; advantage is budget, not width: PARTLY

- That a lunar flyby lowers Mars departure energy is published many times (Oliveira 2017, Rosa 2020, Song 2019 [10], McElrath 2012). The 106 m/s is a new datum, not a new effect.
- The "budget, not width" reading is not stated in those words anywhere I found. It is implicit in the BepiColombo design (flyby for mass, loops to buy back the window) and in the MOM case (loops because of rocket size) [4][6]. An expert will call it a corollary.

### C. GMAT R2026a reproduction, open code and data: PARTLY

GMAT refinement of lunar-assisted Mars transfers exists in two theses (Oliveira, Rosa; earlier audit). Open, rerunnable loop cases with stated gates were not found. Note that most Moon-route cases miss the 1 km flyby gate; "reproduced" must say so.

### D. 2037, 2039, 2041: NOT FOUND

Song 2019 scans Earth-Moon-Mars windows but singles out 2031 and 2045 [10]; Landau stops at 2035 [5]. No launch-period study with loops for these three years turned up. Runs are not finished, so there is no result to judge yet.

### Searches run (all returned nothing closer)

Dunham IAC-13 title and code; Dunham/Farquhar/Eismont 2018-2020 lunar assist Mars; Ozimek lunar gravity assist, phasing loops, launch period; Landau/McElrath/Strange lunar-assisted Mars launch period; "phasing loops" + "launch period" + Mars; lunar flyby Mars 2035/2037/2039/2041; Mars Orbiter Mission phasing orbits.

Limits: no "2019-2020 Dunham lunar gravity assist to Mars" paper was located under that description. No Ozimek paper on this topic was opened (only the title of AAS 15-249 surfaced). Kidd, Furfaro and Dunham, AAS 2014 (Adv. Astronaut. Sci. 152, pp. 605-622) [11] could not be opened and is the most likely place for Mars numbers. AIAA, ADS and Scopus full texts were not queried. Agency-internal studies are invisible. This is a lower bound.

## 3. The new part, in one sentence

For the 2035 window, an open and rerunnable four-way table (direct, direct with loops, single unpowered lunar flyby, flyby with loops) at equal departure budgets in one Sun-Earth-Moon ephemeris model, showing that the flyby lowers the smallest usable rocket by about 106 m/s while loops, not the Moon, supply the launch days.

## 4. Recommended framing

**Title:** "Launch periods for 2035 Mars departures: direct and single-lunar-flyby routes, with and without phasing loops (an open, GMAT-checked data set)". Add "2035 to 2041" only when D is done.

**Claim:**

- A corrected saving of about 106 m/s (state that 108.3 m/s was revised and why).
- The four-way table, with "at least" on every lower bound.
- The budget-not-width reading, as a finding for this window, not a general law.

**Do not claim:** a new manoeuvre, a discovery, or that the comparison is the first of its kind. Say "we found no published equivalent" and list the searches.

**Credit:**

- Ozimek for the pointer.
- Dunham et al. 2013 [1] and Farquhar for phasing orbits with lunar swingbys.
- Campagnola, Jehn and Corral 2004 [4] for loops that widen a lunar-flyby launch period.
- Landau 2012 [5] for the 2035 departure-strategy comparison.
- Casalino & Lantoine 2020; McElrath 2012; Oliveira 2017; Rosa 2020; Song 2019 [10].
- Loucks et al. 2018 [7] and Mars Orbiter Mission [6] for direct launches with loops.

**Impact score: 3 out of 10** (useful data note, not a research advance). Assumptions:

- Taj's reading of IAC-13 and AAS 2014 finds no Mars launch-period table. If one exists, 2.
- D shows the same pattern in all four windows, or a clear exception: 4.
- A flight-dynamics group reuses the open cases, or Ozimek or Dunham endorses the table: 5.
- Ceiling stays low because impulsive burns, one stored flyby, solver-limited edges and the missed flyby gate keep this at survey level.

## Sources opened in this pass

1. https://iafastro.directory/iac/archive/browse/IAC-13/A5/4-D2.8/18603/
2. https://iafastro.directory/iac/paper/id/18603/summary/
3. https://experts.arizona.edu/en/publications/using-lunar-swingbys-and-libration-point-orbits-to-extend-human-e/
4. https://www.missionanalysis.org/campagnola/publications/Corral2004BepiLaunchWindow.pdf
5. https://www.researchgate.net/publication/268569692_Comparison_of_Earth_Departure_Strategies_for_Human_Missions_to_Mars (doi 10.2514/6.2012-5134)
6. https://www.planetary.org/articles/11220947-maven-mom-trajectory-explainer
7. https://selenianboondocks.com/wp-content/uploads/2018/09/RAAN-Agnostic_3-BurnPaperV2_AAS-18-447-1.pdf
8. https://www.issfd.org/ISSFD_2014/ISSFD24_Paper_S15-3_Dunham.pdf
9. https://iafastro.directory/iac/archive/browse/IAC-18/A5/2/45040/
10. https://ideas.repec.org/a/hin/jnlmpe/1245213.html (doi 10.1155/2019/1245213)
11. https://experts.arizona.edu/en/publications/using-lunar-swingbys-and-libration-point-orbits-to-extend-human-e-2/ (record only)
