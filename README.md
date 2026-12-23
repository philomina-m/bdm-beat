# BDM Beat

A mobile-first visit tool for the 12 BDMs, with a manager view that shows what the old visit log cannot.

**Live demo:** https://bdm-beat.onrender.com/
(Free hosting: the first load can take about a minute to wake up, and saved visits reset when it restarts.)


## Run it locally (under 2 minutes, needs only Python 3, no installs)
1. Download or clone this repo
2. In the folder, run: `python server.py` (Mac/Linux: `python3 server.py`)
3. Open http://localhost:8000

GPS check-in needs HTTPS or localhost in most browsers, which is why the live demo is the best way to try it on a phone.

## What it does
**My beat (BDM view).** Pick your name. You get your outlets ranked by what a visit is worth, each with a one-line reason ("Down 74% on last month", "Used to bill ~₹9L/month, nothing in July", "Billing ₹28L, not visited for 31 days"). Tap *Start visit*:
1. **Check in** on the spot (GPS). For outlets that share a wall with another outlet, or have no map pin, the BDM also types the last 4 digits of the owner's phone. That is a question only someone sitting at that counter can answer, and it settles "which of the three shops".
2. **Five-item checklist**, different per outlet type (General Trade, Premium Reseller, Mobile Specialist, Multi-Yard): review last month vs this month, what is holding them back, what we agreed to do, what is owed, next order. Plus a barrier dropdown, agreed action, amount collected, next order date.
3. Saved as **verified** or **unverified**, with the reason shown to the BDM immediately.

**Manager view.** Audit of the old log and a by-BDM table, plus live counts from visits captured in the tool.

## What the data said (drives the ranking)
- `outlets.csv` has 820 outlets, no BDM column. Each territory is one town, so I derived outlet→BDM from town (after merging "CBE"/"Coimbatore", "Nellai"/"Tirunelveli", "MDU"/"Madurai", "Tanjore", "Madras", "Tiruppur" etc.).
- 279 outlets billed in July 2026 (brief said ~290; close enough).
- 132 outlets make 80% of six-month value. They got 15% of logged visits.
- 328 outlets have zero billing in six months and got 41% of logged visits.
- 31 outlets still billing in July had not been visited in 30+ days.
- ~15% of old-log visits fail a sanity check: Sunday (212), outside the BDM's own territory (~5%), same outlet logged twice the same day, check-in before 08:00 or after 20:00, "shop closed" yet 15+ minutes logged.
- 42 outlets are within 60 m of another outlet; 108 have no coordinates at all. GPS alone cannot work for them.

## Assumptions
- "As of" is the latest data date (31 Jul 2026), not today, so rankings are meaningful on this dataset.
- Billing, not the master `Status` column, decides whether an outlet is live (Status is inconsistent: Active/ACTIVE/active, blanks, and "Active" outlets with no billing).
- Outlets that have never billed are shown last and labelled, not hidden: the BDM may know one is worth reviving.
- Priority = average monthly value × time-since-last-visit factor, boosted for month-on-month drops (>30%) and for lapsed accounts. Deliberately simple so a BDM can understand why an outlet is on top.
- Dates arrive as both `YYYY-MM-DD` and `DD/MM/YYYY`; both parsed. Credit "0" = COD.
- BDM "login" is a dropdown. No auth.
- The old log's flags are heuristics, not proof. A Sunday visit may be real.

## Left out (on purpose)
- **"Collect what is owed"**: there is no receivables data, so the tool records what was collected but cannot say what is outstanding. Biggest gap.
- Offline mode. BDMs on the road will lose signal; visits should queue locally and sync.
- Real auth, persistent hosting, multi-user concurrency (visits append to `data/new_visits.jsonl`).
- Beat planning across days (routing, a 5-day plan). Today it is a ranked list.
- No order capture or CRM write-back.

## What I would do next
1. Offline queue + installable web app.
2. Receivables feed, so the "collect" item shows the actual amount.
3. Fix the outlet master: add BDM assignment, backfill the 108 missing pins by having BDMs pin them on a first verified visit.
4. Owner-side confirmation (WhatsApp one-tap or OTP) for shared-wall outlets, replacing the digits question.
5. Close the loop: did billing rise in the month after a visit where a barrier was logged? That tells you which checklist items matter.
6. Weekly beat plan that groups nearby high-priority outlets to save travel time.
