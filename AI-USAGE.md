# AI usage

**Tools:** Claude (chat, with a code sandbox) for the whole build.

**What I had it do**
- Profile the four CSVs: date formats, town aliases, status/credit inconsistencies, billing concentration, implausible visits.
- Propose the design (derive outlet→BDM from town, verification via GPS plus owner-phone digits for shared walls).
- Write `server.py`, `static/index.html`, the README, and run smoke tests against the API.

**Where the AI was wrong, and how it was caught**
The first version of `server.py` held billing in a `defaultdict`. The beat and audit code then read `BILL[outlet]` for outlets with no billing, which silently *created* empty entries. The manager summary came back reporting **0 outlets that had never billed**, when the profiling step had already shown 328. The mismatch between two numbers that should agree is what exposed it. Fix: convert to a plain dict and use `.get()` everywhere, then re-run and confirm 328.

**What I checked myself**
Headline numbers (132 outlets = 80% of value, 41% of visits to zero-billers, 279 billing in July) are produced by the code and match the independent pandas profile.
