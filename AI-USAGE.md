# AI usage

## Tools
- **Claude** (claude.ai chat, with its code sandbox) for the whole build.
- GitHub, VS Code, Render were used by me directly, not AI tools.


## What I had it do
- **Profile the data.** I uploaded the four CSVs and had Claude check the date formats, town spellings, status and credit inconsistencies, how concentrated billing is, and which logged visits look implausible.
- **Propose the design.** It suggested deriving outlet→BDM from the town (the master has no BDM column), ranking outlets by what a visit is worth, and verifying visits with GPS plus the owner's last 4 phone digits where GPS alone can't decide.
- **Write the code.** `server.py` (Python standard library only), `static/index.html`, and the first drafts of the README and this file.
- **Test it.** It ran the server in its sandbox and called the API.
- **Walk me through deployment.** Git commands and the Render settings.

## What I did myself
- Set up the repo and deployed the live demo on Render. I first uploaded the zip file by mistake, then fixed the repo from VS Code with git, and later resolved a rejected push with a pull and rebase.
- Merged and edited the README so it has one run section, the live link, and assumptions I reviewed.
- Tested the app by hand on my local copy, with three cases: a visit made from the wrong place (unverified, about 144 km from the outlet), wrong owner digits (unverified), and correct digits on an outlet with no map pin (verified after the fix below).
- Applied the fix to `server.py` myself, restarted the server, pushed it, and checked the result.

## Where the AI was wrong, and how it was caught
The first version of `server.py` held billing data in a Python `defaultdict`. The beat and audit code read `BILL[outlet]` for outlets with no billing, and a `defaultdict` silently **creates** an empty entry when you read a missing key. That quietly changed the data the code was reading.

It showed up as two numbers that should have agreed and didn't. The manager summary reported **0 outlets that had never billed**, but the earlier data profile had counted **328**. The mismatch exposed the bug during the AI's own test run.

The fix was to convert billing to a plain dictionary after loading and read it with `.get(code, {})` everywhere. After the fix the summary reported 328 again, matching the independent profile.

## A second mistake, caught by my own testing
The AI said that for an outlet with no map pin, entering the correct owner digits would make the visit "verified". When I tested it in the app, I entered the correct digits (3393) for Sri Balaji Traders, and it still said "unverified: outlet has no coordinates on file". The code treated a missing pin as a failure, so a no-pin outlet could never be verified. I changed that line in `server.py` so a missing pin is skipped and the owner digits are the proof, restarted, and tested again. It then saved as verified.

## What I would not trust without checking
- The ranking weights (the 30% drop threshold, the visit-age multiplier) are starting values, not tuned against results.
- The old-log flags are heuristics. A Sunday visit may be real.
- GPS accuracy from a laptop is poor (my test showed ±100 km), so distance checks need a phone to be meaningful.
