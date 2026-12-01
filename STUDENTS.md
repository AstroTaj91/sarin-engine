# Welcome to the Sarin Engine lab

You can find out something new about how to get to Mars, check it properly, and publish it with your name on it.

You need no money, no account and no API keys for any of this.

## 1. Check the lab works
Type this in the terminal below and press Enter:

    sarin doctor

## 2. Make the engine prove itself
Before trusting anything, the engine must match NASA's Mars mission handbook:

    sarin baseline

Both lines must say PASS.

## 3. Pick a question nobody has answered here yet

    sarin windows

Windows marked "open" have no published Moon-flyby result from this project. Pick one, for example 2043 or 2046.

## 4. Fast survey (trust level T1, about 20 seconds)

    sarin survey 2043

You get a plain-English answer: the best direct launch, the best with a Moon flyby, and how much the Moon saves. This is a **lead**, not a result yet.

## 5. Full model (trust level T2, about 15 minutes)

    sarin optimize 2043

The engine now flies both trajectories in a much more accurate simulation (the Sun, Earth, Moon and Mars all pulling at once, with NASA's planet positions) and finds the best of each. It runs seven checks. If they all pass, you have a T2 result.

## 6. Independent check in NASA's GMAT (trust level T3)

GMAT is NASA's free, open source mission design software. It checks your trajectory completely independently of the engine.

- **Easiest:** on GitHub, fork this repository, open **Actions → full-pipeline → Run workflow**, type your window year, and wait. GitHub runs everything, including GMAT, and gives you a zip with your results.
- **If you have GMAT installed:** `sarin verify --from runs/optimize_2043.json`

If every gate says PASS, you have a T3 result: independently checked.

## 7. See your result

    sarin card 2043

## What is C3?
C3 is how hard the rocket throws your spacecraft. To leave Earth you need about 11.2 km/s; C3 measures the speed left over on top of that (squared). C3 10 means about 3.2 km/s left over. A window that needs more C3 than your rocket can give is closed, unless the Moon can make up the difference.

## 8. Publish with your name

    sarin publish-kit 2043 --author "Your Name" --affiliation "Your School"

This makes a folder with a write-up (RESULT.md), your data files, checksums, and the details Zenodo asks for. Open `HOW_TO_PUBLISH.md` inside it and follow the steps. Zenodo gives you a permanent DOI: a link anyone can cite forever.

Rules that keep your result trustworthy:
- Every number comes from the engine's saved files. Never type numbers in by hand.
- Say which trust level you reached. A T1 lead is fine to share, but call it a lead.
- "The Moon does not help in this window" is a result too. Publish it.
- Credit earlier work (Nozomi 1998, Oliveira 2017, Rosa 2020, the Sarin window preprint) and say how AI helped you.
- Before you publish, ask a teacher, mentor or the community to try to break it (open an issue on GitHub).
