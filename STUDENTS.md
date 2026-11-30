# Welcome to the Sarin Engine lab

You can discover something new about how to get to Mars, check it properly, and publish it with your name on it.

## 1. Check the lab works
Type this in the terminal below and press Enter:

    sarin doctor

## 2. Make the engine prove itself
Before trusting anything, the engine must match NASA's Mars mission handbook:

    sarin baseline

## 3. Ask a question nobody has confirmed yet
Pick one:

    sarin survey 2043    # Does a Moon flyby help in 2043? A quick look hints yes.
    sarin survey 2046    # Nobody has run this one at all.
    sarin survey 2031    # Does the Moon help in the easy windows too?

You get a plain-English answer: the best direct launch, the best with a Moon flyby, and how much the Moon saves.

## What is C3?
C3 is how hard the rocket throws your spacecraft. To leave Earth you need about 11.2 km/s; C3 measures the speed left over on top of that (squared). C3 10 means about 3.2 km/s left over. A window that needs more C3 than your rocket can give is closed, unless the Moon can make up the difference.

## 4. A quick survey is a lead, not a result
The survey is trust level T1. To make it a result:
1. Share it as a pull request on GitHub. The automatic checks run on it.
2. Run the full simulation and the GMAT check (a maintainer will help while the GMAT check for new windows is being automated).
3. Ask a teacher, mentor, or the community to try to break it.

## 5. Publish with your name
Write up what you found, including a "no" (that's a result too). Upload it to https://zenodo.org to get a permanent DOI. Credit earlier work (Nozomi 1998, Oliveira 2017, Rosa 2020, the Sarin window preprint) and say how AI helped.
