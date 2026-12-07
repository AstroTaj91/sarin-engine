# Prior-art audit: phasing loops + lunar flyby to widen Mars launch periods (2035-2041)

Auditor stance: adversarial. Date: 2026-12-06. Only pages I actually opened are cited [n].

## 1. Dunham et al., IAC-13-A5.4-D2.8.8 (2013): what it computes for Mars

**I could not read the full paper.** The IAF archive lists the manuscript PDF as "authorized access only" [2]. What I could read:

- IAF record and Arizona record (abstract only) [1][2][3]: Mars trajectories "first to Phobos and/or Deimos" are promised in future tense. **No Mars numbers, no launch windows, no delta-v in the abstract.** The method: highly elliptical Earth orbits whose line of apsides is rotated by lunar swingbys, crew/module rendezvous in that orbit ("Phasing Orbit Rendezvous", PhOR), then a perigee burn much smaller than from LEO.
- Predecessor IAC-12-A5.4.2 (full text read) [4]: **nothing computed for Mars.** Numbers are for Earth-Moon L2 (C3 = -2.00 km2/s2, 336 m/s post-injection to halo), phasing orbits with ~12-day period and 50-90 Earth-radii apogees, double-lunar-swingby apogee ~240 Re, departure burns <50 m/s, asteroid 1999 AO10 (4.9 km/s from L2). No launch-window width.
- Successors (ISSFD 2014 abstract, AIAA 2014-4126 abstract) [5][6]: only hard number is 432 m/s total for a three-swingby flyby of 1994 XL1 from an EM-L2 halo; Mars again "will be outlined"; "launch windows and optimal PhOR strategies" said to be presented, not visible.

Conclusion: on the evidence available, this paper series is a concept/architecture source for PhOR, **not a Mars launch-period dataset.** Someone must get the full IAC-13 PDF (ask Dunham or IAF) before citing any Mars number from it.

## 2. Published prior art

Phasing loops + lunar swingby to **widen an interplanetary launch period** (your items 1+2) is published and flown:

- **BepiColombo LGA design, AAS 04-130** (Campagnola, Jehn, Corral) [7]: direct launch to the lunar encounter gives ~2 days/month; **3-5 phasing loops widen it to ~30 days/month**, ~140 days total; solar perturbation on perigee cuts some months to two 4-day slots, others reach 14 days. This is your idea, for Mercury, in 2004.
- **Casalino & Lantoine 2020, JAS 67** [8]: LGA escape; departure can shift up to 14 days to place the Moon; ARRM case **used phasing loops to cover a 21-day launch period**; solar-perturbed double-flyby sequences give escape C3 2.5-3.2 km2/s2 (your items 3+4).
- **Casalino & Filizola, ISSFD 2017** [9]: perigee burns over successive revolutions to time the lunar encounter and open the window.
- **McElrath et al. 2012 (JPL, GLEX)** [10]: lunar flybys as "gateway"; C3 ~2 in ~2 months, ~4.5 in 4-6 months with flybys alone; reviews ISEE-3, Nozomi, STEREO; cites a 2018 Mars case with ~8% payload gain; options assessed "within a compact launch period".
- **Nozomi (flown, 1998)** [11]: 6.5-revolution transfer, lunar swingbys 24 Sep and 18 Dec 1998, powered Earth swingby 20 Dec 1998 at 1,000 km, to Mars. Phasing loops + two lunar swingbys + Mars: flown 28 years ago.
- **Geotail launch-window study, IAF-90-309** (Dunham, Jen, Uesugi, Kawaguchi, Farquhar) [12]: explicit launch-window study using revolution count as the lever.
- **Single-LGA Earth-Mars studies**: Oliveira 2017 (7 missions 2001-2016, GMAT-refined; LGA feasible for 3 of 7; C3 8.94 -> 6.35 for MER-A; launch shifts of 6-15 days) [13]; Rosa 2020 (2020-2026 windows, **GMAT-checked**, C3 reductions 1.2-2.8, one case worse) [14]; Song et al. 2019 (Earth-Moon-Mars, launch windows analysed, 2031 and 2045 singled out as promising) [15].
- **Phasing loops for launch availability** (non-Mars): Benson et al. 2025, NRHO, minimum 20-day opportunity [16]; TESS 3.5 loops [17].
- **Decoupling launch date from the Mars window** by loitering near Earth: ESCAPADE (launched 13 Nov 2025, Sun-Earth L2 loiter, Earth flyby/TMI Nov 2026) [18].

Not found / not verified: Lidov-Teslenko (no accessible page), Belbruno/Topputo/Ross/Dei Tos/Pontani on solar-perturbed Earth escape (not opened; [8] covers the mechanism), LADEE, ARTEMIS, ISEE-3 primary papers. ADS and AIAA full texts were not queried directly. Treat this audit as a lower bound on prior art.

## 3. Benchmarks

**STEREO** (Dunham, Guzman, Sharer, APL Tech Digest 28-2) [19]:
- Launch 26 Oct 2006 00:52:00 UTC; daily window 15 min; monthly launch periods 14-16 days (e.g. 19 Oct-2 Nov, 16 days).
- Injection C3 -1.843 km2/s2 (target -1.835); window range about -1.65 to -2.55.
- Four phasing orbits before S1; first period ~11.3 d; P1 altitude 504 km. Apogee altitudes Ahead/Behind: A1 411,554/410,146; A2 408,870/407,578; A3 432,551/434,610; A4 435,833/437,965 km.
- Trims (Ahead/Behind, m/s): A1 30 Oct 11.709/11.851; A2+ 14 Nov 46.054/28.422; P2 17 Nov 2.735/4.950; engineering burns ~0.2. Deterministic total across the window ~10 m/s mid, ~20 start, ~40 end (table 8.7-36.1).
- Swingbys, **radius from Moon centre** (subtract 1,737 km for altitude): S1 Ahead 15 Dec 2006 21:28 UTC 7,358 km; S1 Behind 21:03 UTC 11,776 km; S2 Behind 21 Jan 2007 09:04 UTC 8,820 km. Drift +21.58 / -22.000 deg/yr.

**Geotail** [12]: 21-day launch window July-August 1992; main window 4.5 revolutions to S1, contingency window 2.5 revolutions; S1 on 8 Sep 1992.

**TESS** [17]: launch 18 Apr 2018; 3.5 loops; flyby 17 May 2018 06:34:36 UTC at 8,254 km altitude; A1M 3.915, P1M 32.265, P2M 0.430, P3M 1.862, PAM 53.409 m/s.

**Nozomi** [11]: dates above; TMI planned ~420 m/s.

## 4. Verdict (blunt)

- **The technique is not new.** Phasing loops to widen the launch period of a lunar-flyby interplanetary escape: published 2004 [7], reused 2017-2020 [8][9], flown by Nozomi [11]. Double swingbys and solar-perturbed loops: published [8][10]. Single-LGA Mars with GMAT check: two theses already [13][14].
- **"Launch period = days within X m/s of minimum" is routine agency practice.** Every mission publishes it (STEREO Table 3 [19], Geotail [12], BepiColombo [7]). It is a standard mission-design product, not a discovery.
- **What I did not find published:** (a) launch-period widths for the specific 2035-2041 Mars opportunities with phasing loops + lunar flyby; (b) a like-for-like table of direct vs LGA vs LGA+loops per opportunity at a fixed 50 m/s threshold; (c) an open, reproducible pipeline that produces it with an independent GMAT check. Absence of evidence only: JPL/APL/ESA almost certainly hold internal equivalents.
- **Honest label:** a reproducible open data product and tool applying known methods to unstudied dates. Do not call it a new manoeuvre or a discovery. A defensible claim needs a quantified, surprising result (e.g. "loops turn an N-day period into M days in 2037 at fixed C3") and must cite [7], [8], [10], [11], [13], [14].
- **Risk flag:** Song 2019 [15] singled out only 2031 and 2045 for Earth-Moon-Mars; Oliveira found LGA infeasible for 4 of 7 windows (asymptote out of the lunar plane, limit ~0.35 rad) [13]. Check the 2035-2041 claim against that geometry limit.

## References (opened)

1. https://iafastro.directory/iac/paper/id/18603/summary/
2. https://iafastro.directory/iac/archive/browse/IAC-13/A5/4-D2.8/18603/
3. https://experts.arizona.edu/en/publications/using-lunar-swingbys-and-libration-point-orbits-to-extend-human-e/
4. https://publications.hse.ru/pubs/share/folder/vppzowohgz/72323662.pdf (IAC-12-A5.4.2)
5. https://www.issfd.org/ISSFD_2014/ISSFD24_abstract_S15-3_Dunham.pdf
6. https://experts.arizona.edu/en/publications/interplanetary-human-exploration-enabled-by-lunar-swingbys-and-li/
7. https://www.missionanalysis.org/campagnola/publications/campagnola2004lunargaaas04130.pdf
8. https://link.springer.com/article/10.1007/s40295-020-00229-w
9. https://www.issfd.org/ISSFD_2017/paper/ISTS-2017-d-023__ISSFD-2017-023.pdf
10. https://ntrs.nasa.gov/citations/20140002056
11. https://www.issfd.org/ISSFD_1999/pdf/IFL_3.pdf
12. https://ntrs.nasa.gov/citations/19910029322
13. https://ubibliorum.ubi.pt/bitstreams/fb546604-d3cf-4b67-ae2a-f7a72e59a9bf/download
14. https://core.ac.uk/download/385856067.pdf
15. https://ideas.repec.org/a/hin/jnlmpe/1245213.html
16. https://ntrs.nasa.gov/api/citations/20250000718/downloads/Enhancing%20Fast%20Transfer%20Launch%20Availability.pdf
17. https://ntrs.nasa.gov/api/citations/20180007434/downloads/20180007434.pdf
18. https://www.space.com/space-exploration/launches-spacecraft/live-long-and-loiter-why-nasas-escapade-probes-will-wait-a-year-in-space-before-heading-to-mars
19. https://secwww.jhuapl.edu/techdigest/Content/techdigest/pdf/V28-N02/28-02-Dunham.pdf
