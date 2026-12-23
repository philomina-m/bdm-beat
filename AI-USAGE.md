# AI usage

## Tools
- **Claude** (claude.ai chat, with its code sandbox) for the whole build.
- GitHub, VS Code and Render were used by me directly, not AI tools.

## What I had it do
- **Profile the data.** I uploaded the four CSVs and had Claude check the date formats, town spellings, status and credit inconsistencies, how concentrated billing is, and which logged visits look implausible.
- **Propose the design.** It suggested deriving outlet→BDM from the town (the master has no BDM column), ranking outlets by what a visit is worth, and verifying shared-wall visits with the owner's last 4 phone digits.
- **Write the code.** `server.py` (Python standard library only), `static/index.html`, and the first drafts of the README and this file.
- **Test it.** It ran the server in its sandbox and called the API.
- **Walk me through deployment.** Git commands and the Render settings.

## What I did myself
- Set up the repo and deployed the live demo on Render. I first uploaded the zip file by mistake, then fixed the repo from VS Code with git.
- Merged and edited the README, and reviewed the assumptions. [Name anything you changed, or delete this sentence.]
- Checked the July figure myself: filtering `billing-monthly.csv` to 2026-07 with a value above 0 gives 279 rows, matching the Manager tab. [Delete this line if you haven't done it.]

## Where the AI was wrong, and how it was caught
The first version of `server.py` held billing data in a Python `defaultdict`. The beat and audit code read `BILL[outlet]` for outlets with no billing, and a `defaultdict` silently **creates** an empty entry when you read a missing key. That quietly changed the data the code was reading.

It showed up as two numbers that should have agreed and didn't. The manager summary reported **0 outlets that had never billed**, but the earlier data profile had counted **328**. The mismatch exposed the bug during the AI's own test run.

The fix was to convert billing to a plain dictionary after loading and read it with `.get(code, {})` everywhere. After the fix the summary reported 328 again, matching the independent profile.

## What I would not trust without checking
- The ranking weights (the 30% drop threshold, the visit-age multiplier) are starting values, not tuned against results.
- The old-log flags are heuristics. A Sunday visit may be real.
