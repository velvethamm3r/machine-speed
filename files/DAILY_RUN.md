# Machine Speed — DAILY_RUN

**This file is the authoritative instruction for a daily run.** Read it end to end
before touching anything. It sits on top of four references and does not replace them:

- `RUNBOOK.md` — how the build works, what it validates, every config knob.
- `SCHEMA.md` — the exact shape of every field in `data.json`.
- `dashboard-memory.md` — what has already been shown, and the running watchlist.
- `SOURCES.md` — the scan list: the labs, big-tech security arms, cyber vendors, open-weight
  developers, research institutions and government/advisory channels each run sweeps.

A run reads those three, edits **one data file**, rebuilds, and hands the changed
files back to a human. It never publishes and never pushes. Live board:
**https://machinespeed.techpointe.ai**.

---

## The three guarantees this run must keep

Everything below expands on these. If a step ever seems to conflict with one of them,
stop and keep the guarantee.

1. **Do not break the layout, formatting or presentation.** The only file a run edits
   for content is `data.json` (plus an append to `dashboard-memory.md`). The look of the
   site is generated from that data by `build.py` and the shared files in `assets/`. Leave
   the generator and the assets alone and the presentation cannot drift.
2. **Preserve the archive.** Every past dated snapshot in `archive/` is a frozen record of
   what the board said on that day. A run only ever **adds** to `archive/`; it never edits
   or deletes a file that is already there.
3. **Build on the run before, and do not roll anything off.** The board is not rebuilt from
   scratch each day. It carries every previous item forward and adds what is genuinely new.
   **The board has been in grow mode since 2026-08-05:** `coverageStart` is pinned at
   `2026-07-01` and nothing ages off the live board. Guarantee 3 below has the detail and
   the alternative; the one thing a run must not do is quietly start rolling.

---

## Guarantee 1 — do not break the layout

The site is fully generated. `build.py` reads `data.json` and pre-renders every page,
the RSS feed and the newsletter draft. The design lives in `assets/style.css`,
`assets/theme.js`, `assets/icon.svg`, `assets/board.css` and `assets/board.js`, and the
HTML structure lives in `build.py`. **A daily run touches none of these.** Correct data
in, correct layout out.

Since the 2026-09 redesign the bare domain answers with the **Explore** view — an interactive,
filterable, searchable board rendered in the browser from data inlined into the page
(`LANDING = "explore"`). This changes nothing about what a run does: a run still edits
`data.json` and lets `build.py` render. It does mean the run's prose is now read in two places
rather than one, which is what the next section is for.

Concretely:

- **Edit `data.json` only** (and append to `dashboard-memory.md`). Do not edit `build.py`,
  anything under `assets/` — including `board.css` and `board.js`, which render the
     landing page — `README.md`, `RUNBOOK.md`, `SCHEMA.md`, or any file in `dist/`.
  **`gap-map/` is off-limits on the same terms**, with one narrow exception: `body.html`
  and `support.js` are the Gap Map page and its runtime, `README.md` there is its handoff
  doc, and `data/topic-tag-suggestions.csv` is a review aid a run never applies. The
  exception is `gap-map/data/items-snapshot.json`, which a run refreshes when it has
  drifted — see "The Gap Map" below.
  **The one exception, since 2026-09-09: a run may add an entry to `SOURCES.md`** when a source
  proves worth keeping — that file is documentation the build never reads, and step 3 now asks a
  run to close a coverage gap in the same run that finds it. Adding a source is in scope; a
  restructure of the file is a deliberate task like any other.
- **`entered.json` is written by the build, not by you.** It is the ledger behind `new.xml`
  and the landing page's new-additions carousel: item id → the run date that id first
  appeared on the board. The build appends to it and prints a line when it grows
  (`entered.json: 3 id(s) entered the board on …`). Never hand-edit it and never delete it —
  a deleted ledger re-seeds from item dates, which re-sends every current item to the feed
  and refills the carousel with old news. It sits at the repo root and **must be committed
  together with `data.json`**, or tomorrow's run records today's items as entering again.
- **Do not hand-edit anything in `dist/`.** It is generated and git-ignored; edits there are
  overwritten on the next build and never committed.
- **Let the build be the gate.** `python3 build.py` validates first and, on any error, writes
  nothing and exits non-zero — the live site keeps serving the last good deploy. A run is only
  finished when the build exits 0. Read the one-line summary it prints (`N items … in the 48h
  strip … watchlist threads`) and confirm the counts match what you intended.
- **Respect the fields that drive presentation.** Confidence must be one of the known tiers
  (`on-record`, `self-reported`, `confirmed`, `claimed`, `researchers`, `press`); lane must be
  one of `cap | pol | def | atk | mkt | ppl`. An unknown value is a hard error, not a silent
  mis-render. New tiers or lanes are a design change, not a daily run (see RUNBOOK →
  "Changing the design"), so do not introduce one to fit an awkward item — pick the closest
  existing tier and note the call.
- **Do not restyle by smuggling markup into text.** Headlines and `core` are plain text. Do
  not add HTML, emoji, or ASCII decoration to make something stand out; the card styling is the
  generator's job.
- **Preview if in doubt.** `python3 -m http.server -d dist 8000` → http://localhost:8000 shows
  the built board before anything leaves the workspace.

If the presentation genuinely needs to change, that is a separate, deliberate task against
`build.py`/`assets/` with its own review — never a side effect of a daily run.

### What Explore renders

`explore_payload()` in `build.py` inlines a **projection** of `data.json` into the landing page.
Per item it carries exactly nine fields — `id`, `lane`, `date`, `headline`, `core`, `confidence`,
`outlet`, `url`, and the lane page the row links back to. It also carries every watchlist entry's
`thread`, `status` and `changed`. Nothing else reaches the interactive view: `isNew`, `briefs`,
`archives`, `about`, `judgmentNote` and `internalNote` are not in the payload.

What follows for a run:

- **You do not need to sanitise or escape anything.** The payload serialiser already escapes
  every `<`, so no headline, `core` or watchlist `status` can close the script element early no
  matter what characters it contains. Write plain text as always and do not invent workarounds.
- **The lane path is generated, never authored.** Each row carries the lane page it links back
  to, taken from `LANES` in `build.py`. Those paths became directories (`capability/`, not
  `capability.html`) in the 2026-09 clean-URL change, with the flat paths kept permanently as
  redirect stubs. A run writes `lane` and nothing else; it never writes a URL for a lane page.
- **`core` is read while scanning and filtering, not only on a card.** Keep each one
  self-contained and legible out of context — no "as above", no reliance on a neighbouring item.
- **The strip is a pre-rendered concept, not an Explore one.** `isNew` is not in the payload, so
  the "New to the board" strip exists on the pre-rendered pages and in the newsletter, not in the
  interactive view. Keep setting it per Guarantee 3 — it still drives the newsletter and the
  snapshot — but do not expect it to change what Explore shows.
- **Dated snapshots are unaffected.** `BOARD_PAGE` is empty, so the full pre-rendered board is not
  published as a page, but the renderer still runs and each `archive/machine-speed-YYYY-MM-DD.html`
  is still a complete frozen copy of that markup. Guarantee 2 is intact.

### Watchlist length — rewrite, do not append

Watchlist `status` strings are inlined into the landing page and rendered in an Explore panel.
Runs had been **appending** a clause per development rather than rewriting the thread, which by
2026-09-03 had produced 46,235 characters across twenty threads — about a fifth of the whole
inlined payload. They were compressed to 20,794 characters that day.

When a thread moves: **rewrite the status so the newest development leads**, then compress what is
behind it. A status answers "where does this stand today"; it is not a changelog. The changelog is
`dashboard-memory.md`, where the full history belongs and costs nothing. Retire rather than
accumulate — a storyline that stopped moving gets an honest closing status ("Resolved", "Dormant"),
not another appended clause.

**Keep each status under about 1,200 characters and the twenty together under about 25 KB.** Those
numbers come from doing the compression rather than guessing: the threads carrying the most
material land at 1,150–1,200 without losing a load-bearing figure, and squeezing below about 900
starts costing real facts. Past 1,500 a thread needs a hard trim or a split. When material
genuinely will not compress, move the enumeration to `dashboard-memory.md` and say so in the status
("Full route-by-route list in dashboard-memory.md").

Trimming prose is **not** a thread moving: leave `changed` at the date the storyline last actually
moved, and do not restamp it because you rewrote the wording.

### Where the board stands

A dated snapshot of state, so a run knows what it is inheriting. **Live numbers always come from
`data.json`** — these are the values as of the last run and will be stale the moment one lands.

| | As of 2026-09-03 |
|---|---|
| Coverage | `2026-07-01` → `2026-09-03`, **grow mode**, `coverageStart` pinned |
| Items | 213 — cap 54 · pol 33 · def 58 · atk 54 · mkt 14 |
| Watchlist | 20 threads, 20,794 characters total |
| Briefs | 2 — `openai-hugging-face-eval-breach` (27 stages, 9 acts), `ai-assisted-water-ot-intrusions` (6 stages, no acts) |
| Archives | 22 entries, newest `2026-09-03` |
| Landing page | Explore, 272 KB, of which ~215 KB is the inlined payload |
| Social card | `assets/og.png`, 1200×630, emitted on every page as `summary_large_image` |
| Newsletter | `newsletter.techpointe.ai` (Substack, custom domain, live 2026-09-03). Sits in the nav between Briefs and Archive and opens in a **new tab** (`SUBSTACK_NEW_TAB`). |
| Analytics | Cloudflare Web Analytics beacon on all 22 live pages; a floor, not a count |

Standing context worth carrying into a run: Markets is the thinnest lane and moved for the first
time in three runs on 2026-09-03. The open-weight question — whether GLM-5.3's weights shipped and
whether its safety review concluded — has been unresolved for four runs because no Z.ai primary can
be opened. cisa.gov, nvd.nist.gov and cve.org are unreachable to automated fetchers, so CVEs are
carried as their primaries state them. Check Point post bodies and the Google Cloud/Mandiant blog
could not be opened on 2026-09-03 and are unverified rather than quiet for that window.

### Standing note — landing-page weight (decide later, not on a daily run)

Because the payload is inlined, every item a run adds also adds to the landing page's download.
Measured 2026-09-03 at 213 items: 272 KB page, ~215 KB payload, about 1.0 KB per item — of which
`core` is the largest term. In grow mode at twenty to thirty items a day this grows by roughly
25–35 KB a day without limit.

Two levers exist and **both are design tasks, not daily-run decisions**: tighten the projection
further (dropping or truncating `core`, letting the lane pages carry the full text), or cap the
window so items age off. The watchlist discipline above is the one part a run controls directly.
Record the numbers in `dashboard-memory.md` if they move sharply; otherwise leave this alone.

---

## Guarantee 2 — preserve the archive

Two different things both get called "archive"; keep them straight.

- **Frozen dated snapshots** — `archive/machine-speed-YYYY-MM-DD.html`. One per run day, a copy
  of the board exactly as it read that day. **These are permanent and never change.** A run adds
  today's snapshot (the build writes it) and never rewrites or removes an existing one.
- **Live week pages** — `/week/YYYY-MM-DD/`. Regenerated from `data.json` on every build, so they
  always reflect the current items. These track the rolling window and will shrink as items roll
  off; that is expected. The permanent record of a rolled-off item is its dated snapshot, not its
  week page.

The run's obligations, which the build enforces:

- Add exactly one new entry at the **top** of `archives[]` for today: `date` (today), `file`
  (`archive/machine-speed-YYYY-MM-DD.html`), `items` (the new total), and a one-line `note`.
- `build.py` **fails the build** if there is no `archives[]` entry for today, and also fails if any
  entry points at a file that is not in the repo (today's is exempt because the build itself
  writes it). So a run cannot forget to snapshot itself and cannot leave a dangling link.
- Never delete or edit older `archive/*.html`, and never remove their `archives[]` entries.
- When you deliver the run, the new `archive/machine-speed-YYYY-MM-DD.html` is one of the files
  Daria uploads. It must go into `archive/` alongside the others — never replacing one.

`SHOW_RUN_SNAPSHOTS` is `False`, so the snapshots are not linked from the site's navigation. They
are still built, still committed, still reachable by URL, and still validated — deliberately kept
as a provenance trail rather than a second front door. Leave that setting as it is.

---

## Guarantee 3 — carry everything forward, built on the last run

The board states the exact span of days it covers (`coverageStart` … `coverageEnd` in
`data.json`) and covers every item inside that span — in Explore through filtering and search,
and on the lane and week pages as pre-rendered cards.

> ### ⚠ The board is in GROW mode. Do not roll items off.
>
> `coverageStart` has been pinned at **`2026-07-01`** since 2026-08-05 and every run since has
> operated this way — twelve archive entries say "grow mode" in their own note. **A run advances
> `coverageEnd` only.** It never advances `coverageStart` and never deletes an item for being old.
>
> This matters because the original design was a rolling five-week window, and the instructions
> below used to lead with it. If a run applied that rule on 2026-09-04 it would set
> `coverageStart` to 2026-07-27 and **delete 47 of the board's 213 items** — 22% of it, across
> all five lanes, with only 6 protected by brief folding. That is a silent, hard-to-notice
> amputation, which is why grow mode is now stated first and in a box.

Each run does four things, in this order of care:

1. **Build on the previous run.** Start from the existing `data.json`. Read `dashboard-memory.md`
   first: anything already listed there is *not* "new today." Carry every in-window item forward
   unchanged unless you have a sourced correction. Do not re-add or re-describe something already
   on the board.

2. **Extend the window at the near end only.**
   - Set `coverageEnd` to **today**.
   - **Leave `coverageStart` at `2026-07-01`.** Do not compute a new one.

3. **Nothing rolls off.** Every item stays in `items[]`. Do not remove an item because it is old;
   the only reasons to remove one are a sourced correction or a de-duplication, and both get
   written down in `dashboard-memory.md`.

   *If the board is ever switched back to a rolling window* — Daria's call, not a run's — the
   rule was: advance `coverageStart` to the Monday on or before `today − 35 days`, then remove
   items dated before it, with two exemptions. **Never drop an item a brief folds in by id**
   (`acts[].items` or a stage referencing it); `validate()` hard-errors on a folded id missing
   from `items[]`. And **briefs sit outside the window entirely** — a brief's whole purpose is to
   reach back past the coverage period, so never trim one to fit.

4. **Refresh and carry the alert layer.**
   - **The "New to the board" strip** is the top-of-board alert. (It was headed "New in the last
     48 hours" until 2026-08-10; the label was changed because the strip is really "what this run
     added," and forcing days-old-but-new items under a "48 hours" banner was inaccurate.) Items
     dated within `NEW_WINDOW_DAYS` (2) of today land in it automatically; **set `isNew: true` on
     everything this run adds** so the run's additions all surface here, and set `isNew: false` to
     hold an item out. The strip is capped at `STRIP_MAX` (6) — if more than six qualify, only the
     newest six show and the build warns, so on a heavy run keep `isNew` to the six that matter
     most. On a genuinely quiet day nothing qualifies, and an empty strip ("Nothing new to report")
     is the correct, honest outcome — do not manufacture one. **Clear the previous run's `isNew`
     flags** so the strip reflects *this* run only.
   - **The watchlist** (`watchlist[]`, "Still watching") is the slower alert layer and it persists.
     Carry every thread forward. When a thread moved, update its `status` and set `changed` to the
     date it moved; when it did not move, leave it and its old `changed` date exactly as they are —
     the panel's value is that it survives quiet days. Open a new thread when a genuinely new
     running storyline appears, and give it a `topic` from `topics.json` when one fits (see `SCHEMA.md`). **Append each new
     item's id to the `items` of every thread it belongs to** — that list is what readers open on
     the Watchlist and topic pages; retire one by setting an honest `status` ("Resolved", "Dormant"),
     never by deleting it.

**Switching back to a rolling window is a deliberate decision, not a run's.** The only knob is
`coverageStart`: pin it and the board grows, advance it and items roll off. The layout and archive
guarantees hold either way, and the frozen snapshots in `archive/` keep every rolled-off item
forever. But it changes what a reader sees on the live board, so confirm with Daria before
changing it mid-stream — and if it is ever changed, update this section in the same edit so the
instruction and the behaviour cannot drift apart again.

> **Legacy note — resolved 2026-09-03.** The board has had three retention rules: a rolling
> **7-day** window at launch, then a rolling **~5-week** window, and since 2026-08-05 **grow mode**.
> `RUNBOOK.md` carried the seven-day line until 2026-09-03, when it was corrected to point here;
> its "The coverage period" section already described grow mode, so that file had been
> contradicting itself. All three documents now say the same thing. If retention ever changes
> again, change it in `DAILY_RUN.md` Guarantee 3 and `RUNBOOK.md` in the same edit.

---

## The procedure, step by step

1. **Clock.** `date "+%Y-%m-%d"` and `TZ=America/New_York date "+%Y-%m-%d %H:%M"`. Never trust a
   cached or context-supplied date — a wrong run date fails the build's own checks.
2. **Read** `dashboard-memory.md`, then `RUNBOOK.md` and `SCHEMA.md`. Note the current
   `coverageStart` / `coverageEnd` and what is already shown.
3. **Research the six lanes** — `cap`, `pol`, `def`, `atk`, `mkt`, `ppl` — for everything since the last
   `coverageEnd`, plus anything new-to-the-board that still falls inside the new window. Work from
   `SOURCES.md`, the canonical scan list, as the **floor, not the ceiling** — sweep every source on
   it and follow any lead it hands you past its edge. Open and read every source; see "Sourcing" below.
   Do it in two passes, in this order:

   **3a. The press pass — do this first, and do not skip it.** Sweep the press tier in `SOURCES.md`
   §12 for the window, to establish *what actually happened* since the last `coverageEnd`. This pass
   is for discovery only: it tells you which events exist, and nothing it surfaces is cited from
   press while a primary can be opened. It is mandatory because the alternative has a measured
   failure mode — with no defined starting point, a run's sense of the day depends on whichever
   roundup it happens to open, and on 2026-09-06 that produced a run with eight items and **none**
   from the fresh window.

   **3b. The primary pass.** Take everything 3a surfaced back to the party that produced it, and
   sweep §1–§11 directly for anything the press did not carry. This is where items are actually
   sourced. **If a lab, big-tech or vendor primary is provenance-blocked (a common
   `PROVENANCE_REQUIRED` result in an unattended run), run the site-scoped search fallback in
   "Sourcing" before treating that source's lane as quiet — a blocked primary is not an empty one.**

   **A note on lag, which is the thing these two passes exist to control.** The board's median lag
   from event date to board is one day, which is fine; the tail is not. Measured on 2026-09-09
   across the 55 items that entered between Sep 1 and Sep 9, six landed four or more days late, and
   **five of those six came from sources that were not on the scan list at all** — DOE, GreyNoise,
   JetBrains, a venture round, and a reinsurer listed only as "when cited". A late item is almost
   never a slow run; it is a missing source. When you find one, add it to `SOURCES.md` in the same
   run and say so in `dashboard-memory.md`, rather than treating the catch as a lucky save.
   **3c. The policy sweep — requests for comment and measures.** After the primary pass, sweep
   `SOURCES.md` §13 for requests for public comment that have opened, changed or closed, and
   for bills, orders and rules that have moved a stage. This pass edits
   `editorial/policy.json`, not `data.json`; "The policy sweep" below has the rules. A day on
   which nothing opened, closed or moved changes nothing in that file, and that is normal.
4. **Edit `data.json`:**
   - `updatedISO` and `updatedDisplay` → now (ISO 8601 with the ET offset; display in `YYYY-MM-DD,
     h:MM AM/PM ET`).
   - `coverageEnd` → today. **Leave `coverageStart` at `2026-07-01`** — the board is in grow
     mode (Guarantee 3).
   - Add new items to `items[]`; set/clear `isNew`. **Remove nothing for being old.**
   - **Tag each new item's `topics`** with the ids from `topics.json` it belongs to (see
     `SCHEMA.md`). Most capability and attacks items fit one; many policy, defense and markets
     items fit none, and that is fine. A response filed under the topic it answers is what closes
     that topic's lag on the Findings page **and what lets the Gap Map count it as an answer at
     all** — an untagged Defense or Policy item closes nothing there, however plainly it answers
     the case. When unsure, leave it untagged and say so in the
     closing note rather than guess. **A run never adds, renames or removes a topic** — that is
     Daria's call.
   - **Set `stage` on an item that is a bill** — `introduced`, `committee`, `passed-chamber`
     or `enacted` (see `SCHEMA.md`). It is optional, it changes no page the board renders,
     and it exists so the Gap Map stops guessing. Read the trap in "The Gap Map" below
     before setting it on anything that is not a bill.
   - **Mark `key: true`** on an item that moves a story — a first confirmed case, a bill
     introduced, a lab's own disclosure — not on items that add detail. Usually zero to two per
     run. Key items lead the week cards on the front page.
   - **Log corrections.** If this run changed a published item in a way a reader could have relied
     on — a date, a figure, a claim tied to the wrong event — append a `corrections[]` entry. A
     plain sourcing upgrade with the same facts does not need one.
   - Update `watchlist[]` statuses and `changed` dates; carry quiet threads unchanged, and
     **rewrite rather than append** on a thread that moved (see "Watchlist length" above).
   - Rewrite `judgmentNote` (every call you made by hand — corrections, unverifiable details
     dropped, thin or empty lanes, why an item was omitted) and `internalNote` (one sentence: what
     changed since the last run).
   - Prepend today's `archives[]` entry.
   - Touch `about` only if it is actually wrong; it rarely changes.
5. **Build.** `python3 build.py`. It must exit 0. Read the summary line and the warnings. Expected,
   harmless warnings: "nothing qualifies for the strip" on a quiet day. Investigate any item-age or
   coverage warning — with the window advanced correctly there should be none.
6. **Append to `dashboard-memory.md`:** a dated run section listing what was added, what was
   deduped or omitted and why, what rolled off, and every hand call; then re-sync the watchlist
   section to match `data.json`. Prune shown-item log entries older than ~5–6 weeks.
7. **Deliver** (below). Do not commit, push, open a PR, post, email or schedule anything.

---

## Sourcing — the rules no script can enforce

**Spelling: American English.** Write every headline, `core`, watchlist status, brief and policy
record in American English: organization, defense, center, program, analyze, behavior, catalog,
judgment, canceled, toward. Three things keep their original spelling: a direct quote, which is
reproduced exactly as published; a proper name, such as the UK's National Cyber Security Centre or
Ministry of Defence; and the official title of a non-US document. `tools/americanize.py` checks a
file and lists what it would change (it changes nothing unless run with `--write`).

These matter more than volume. **Fewer real items beats more shaky ones. Never pad a lane; an empty
lane is a fine outcome.**

`SOURCES.md` is the scan list these rules apply to — the frontier labs, big-tech security arms,
cyber and AI-security vendors, open-weight developers, universities and think tanks, and the
government and joint-advisory channels. It is a research checklist, not something the build reads;
treat it as the floor and add to it whenever a new source proves worth keeping.

- Every item needs a real source URL **you actually opened and read**. If you could not open it,
  either find one you can or omit the item.
- **Emphasise primary sources.** Cite the party that produced the finding — the lab's own report,
  the agency's own page, the vendor's own advisory — not an outlet reporting on it, whenever the
  primary can be opened. Press is a fallback for when the primary genuinely cannot be reached, not
  the default. If a run had to carry an item on press because a primary was unreachable (it happens
  in unattended runs, where a fetch can't be approved), note it, and **on a later run re-open the
  primary and upgrade the item** — swap the URL to the primary, set the outlet to the originator,
  and set confidence from the claim's shape. When you upgrade, re-check the primary's own date and
  figures against the press ones; they sometimes differ, and the primary wins.
- **A provenance-blocked primary is not a quiet lane — run the search fallback before concluding a
  source published nothing.** In an unattended run the lab, big-tech and vendor primaries (openai.com,
  anthropic.com and the other §1–§3 sources in `SOURCES.md`) frequently return `PROVENANCE_REQUIRED`,
  because opening them needs a fetch approval no one is there to give. That block tells you nothing about
  whether the source published — so never treat "couldn't open the primary" as "the source was quiet."
  Before declaring a blocked lab or vendor's lane empty, run a **site-scoped search for its last ~48
  hours of posts** — e.g. `site:openai.com <window + lane keyword>`, or the lab's name plus the date
  window and a cyber keyword — and open whatever it surfaces (a syndicating outlet if the primary itself
  still won't open). Carry anything real on `press` with a "(via <outlet>)" attribution and flag it for a
  primary-source upgrade on a later attended run. Broad topical queries are not a substitute for this
  per-source pass: they surface aggregators and older look-alike stories and bury the day's actual post.
  (Cautionary case, 2026-08-28: OpenAI's Aug 27 collective-cyber-defense open letter sat on openai.com
  behind a provenance block; the morning pass's topical searches surfaced the older July "pace" letter
  instead and the item was missed until a tighter `site:`-scoped query found it. The letter was reachable
  the whole time — the run just never ran the per-source fallback.)
- **Never invent or guess a CVE number, statistic, date, quote or attribution.** If a detail cannot
  be verified, drop the detail — not the caveat. (Example from 2026-08-10: a CVE the primary claimed
  was omitted because it was not yet in CVE.org/NVD; only the fact of the flaw was stated.)
- When a figure appears in press but not in the primary, use the primary and note the discrepancy in
  `judgmentNote`.
- If only press could be opened for a first-party claim, carry it at `press` confidence with a
  "… (via <outlet>)" attribution rather than asserting it as on-record. This is the established
  convention on this board.
- **Confidence is about the shape of the claim, not the publisher.** A testable claim measured by the
  party being measured is `self-reported`; a disclosure only the speaker could make, that costs them
  something, is `on-record`. Read the exact tier definitions in `SCHEMA.md`/`RUNBOOK.md` and apply the
  Markets-lane rule (carrier/broker marketing is `self-reported` unless a regulator, court or loss
  report says otherwise).
- **Research and display only.** Report what happened. Do not recommend, advocate or forecast, on the
  board or in the notes.
- De-duplicate hard: the same event arriving from three lanes is one item, filed once. Record the call
  in the notes and in `dashboard-memory.md`.

---

## The People lane — `ppl`

Added 2026-12-10. The other five lanes are written for people whose job is security or policy.
This one is for the people who end up responsible at home and in town: a parent, the relative who
does everyone's tech support, the adult child of someone who was scammed, a neighbor at a zoning
meeting. It feeds the consumer newsletter, so an item here has to make sense to a reader who has
never seen the rest of the board.

**What belongs.** An item is `ppl` when the person affected is an individual, a household or a
town, and AI is part of what happened:

- scams and impersonation aimed at individuals: cloned voices, deepfake video, AI-written fraud,
  and what agencies, banks and carriers did about them;
- children and teenagers: AI-generated abuse imagery, deepfakes in schools, companion chatbots,
  and the rules, enforcement and research that follow;
- household devices and accounts: products that listen, watch or share, and breaches written up
  for the people whose data was taken rather than for the company;
- consumer protection aimed at AI: FTC, CFPB, FCC and state attorney-general actions, and their
  equivalents abroad;
- local decisions: a data center's zoning, water, power and tax terms; a town, school district or
  library choosing AI tools, including locally hosted or open-weight ones.

**What stays where it is.** A breach of a company is `atk` even when customers are affected; file
it `ppl` only if the source is addressed to those customers. A federal bill is `pol`. If an event
fits two lanes, it is still one item: file it where the primary source's audience is, and say so
in the notes.

**The same sourcing rules, and four more.**

1. **Say what was counted.** Complaint and report totals are not confirmed cases. A tipline
   report with an "AI" box ticked is not proof the material was AI-generated; a "reported loss"
   is self-reported by the victim. Write the unit the source used, and name who counted.
2. **Do not name private people.** A victim, a child, a parent at a meeting: describe them as the
   source does ("a woman in her seventies in Ohio") and leave the name out even when the press
   printed it. Officials and companies are named as usual.
3. **Describe, never instruct.** No detail that would help someone run the scam, defeat a
   safeguard or produce abusive material. For anything involving the sexual abuse of children,
   report what an agency, court or researcher found and stop there.
4. **Guidance belongs to its source.** The board still does not recommend. When an agency or a
   named organization publishes steps for the public, say that it did and link to it
   ("The FTC's alert tells families to agree on a code word"); do not write steps of your own.

**Labels.** The tiers mean what they mean everywhere else. An agency alert or enforcement action
in its own name is `on-record`. An organization's own survey or dataset is `researchers`. A
company describing its own safety feature is `self-reported`. A local news report with no
document opened is `press`; for a zoning or utility decision, open the agenda, minutes or filing
and cite that instead.

**What it does not touch.** `ppl` items do not count as a problem or an answer on the Gap Map or
in Findings, and they never carry `stage`. Tag `topics` only where one of the six existing topics
truly fits; otherwise leave it empty and list the item in the closing note, because a pattern of
untagged `ppl` items is how Daria decides whether a new topic is needed. Sources are in
`SOURCES.md` section 14. **An empty People lane on a given day is an honest outcome.**

---

## Findings, entities and drafts — nothing extra to hand back

The Findings, Entities, Data, Methodology and Corrections pages are all generated from
`data.json`, `entered.json`, `entities.json` and `topics.json`; a run changes them only through
`topics`, `key` and `corrections[]` above. **A run does not edit `entities.json`** — if a new item names something
the registry misses, say so in the closing note for Daria. The weekly and quarterly drafts the
build writes into `newsletter/` are rewritten and committed by the GitHub Action on every deploy,
so a run does not hand them back. The Gap Map at `/gap-map/` is likewise generated — the build
wraps the shared nav and footer around it and copies its runtime — and reads the board's data at
load time, so a normal run hands nothing back for it either. See "The Gap Map" below for the
three fields that now reach it and the one file that is occasionally refreshed.
---

## The Gap Map — what a run owes it

`/gap-map/` measures whether Defense and Policy keep pace with Attacks and Capability. It reads
`/data/items.json` on every page load, so **a normal run does nothing for it**: add the day's
items, and the page's numbers move on the next deploy. No rebuild step, nothing extra to write,
no file to hand back. What follows is the short list of places where a run's ordinary choices
now land on a second surface, plus the one file a run occasionally refreshes.

The page itself is off-limits (Guarantee 1). Do not edit `gap-map/body.html` or
`gap-map/support.js`, and **never apply `gap-map/data/topic-tag-suggestions.csv`** — it is a
review aid listing Defense and Policy items with no topic tag, and applying it is Daria's call
after review, not a run's.

### Three ordinary fields now carry a second consequence

- **`topics` decides what the page can count.** A *case* is an `atk` or `cap` item tagged with
  one of the six topics. An *answer* is a `def` or `pol` item in the same topic, dated on or
  after the case. An untagged Defense or Policy item is invisible to the page — it closes
  nothing, and the topic goes on looking unanswered. Step 4 already asks for topic tags for the
  Findings page's response lag; this is the second reason, and the more visible one.
- **`confidence` sets the weight behind the rates and the backlog**: `confirmed` and `on-record`
  1.0, `researchers` 0.8, `press` 0.6, `claimed` 0.5, `self-reported` 0.4. Choosing the tier by
  the shape of the claim was always the rule. It now also moves a published figure, which is an
  argument for the rule rather than against it.
- **`entities` drives the page's "Same actor" rule**, which joins a case to an answer only when
  they share an entity tag. Tags are derived on every build from `entities.json`, which **a run
  still never edits** — but it is why the closing note's list of names the registry misses
  matters more than it used to.

### Policy items: set `stage` on bills, and only on bills

The Gap Map sorts every `pol` item into Binding, Bill, Proposed or Statement, and the
"Answers that count → Binding only" setting counts **only** the Binding ones. Without a `stage`
field it sorts by keywords in the headline — which means **the wording a run chooses silently
decides whether an item counts as an answer.** That is not hypothetical: on the 2026-10-27
board, 36 of 77 policy items classed as Statement, among them seven whose headlines name a bill
or an act outright. The Harrigan bill of October 22 classed as a Statement because its headline
contains the word "voluntary".

Setting `stage` fixes that for bills: any value makes the item a Bill, regardless of headline.
So:

- **Set it on bills**, at whatever point they have reached: `introduced`, `committee`,
  `passed-chamber`, `enacted`. Update it when a bill moves.
- **Do not set it on anything that is not a bill.** An executive order, an agency directive, a
  Federal Register notice, a court order: any `stage` value at all turns these into "Bill" and
  takes them *out* of the Binding count. Leave them without the field and let the headline rule
  classify them, which it does well for the plainly binding ones.
- **An enacted bill is the sharp edge.** `stage: "enacted"` still classes as Bill, not Binding,
  so a law that passed would stop counting under "Binding only" the moment a run marks it
  enacted. Until that is resolved (open question below), **leave `stage` off a bill that has
  become law** and let the headline rule reach Binding on its own.

**Open for Daria, not for a run:** `gap-map/README.md` recommends `stage` with `enacted` among
its values, while the implemented rule reads any stage as "Bill". Either the rule should map
`enacted` to Binding, or the README should say that an enacted bill drops the field. The page's
classification rule is not a run's to change.

### The fallback snapshot

If `/data/items.json` fails to load, the page falls back to `gap-map/data/items-snapshot.json`
and the source pill reads **Snapshot** instead of **Live**. That file is a frozen copy, so it
goes stale on its own.

**On every run, check it; refresh it when it is more than about 30 days behind.** Read the
`updated` stamp at the top of `gap-map/data/items-snapshot.json`; if today is more than ~30 days
later, refresh it after the build exits 0:

```sh
cp dist/data/items.json gap-map/data/items-snapshot.json
```

Then hand the file back with the rest and say so in the closing note. This lands on about one
run a month. Refresh it out of turn if the board's item schema changes — a new field the page
reads, or a change to `topics.json` — since the fallback should not describe a shape the live
file no longer has.


---

## The weekly edition — a run drafts, Daria approves

Changed 2026-12-11. Until then picks were Daria's alone and this section said "not a run's job".
The build handed her a list of candidates each week and she ran out of time to choose from it, so
the first cut is now the run's. **The final say is still hers: nothing a run drafts is published
until she sets `"ready": true`, and a run never sets it.**

**When.** On the first run on or after **Thursday**, draft the edition for the current week
(Monday to Sunday). On the first run of the following week, redraft it once with the full seven
days. Do not draft at any other time unless Daria asks.

**Hands off once she has started.** Before writing, open `editorial/editions/<monday>.json`. Leave
the whole file alone, and say so in the closing note, if any of these is true: `ready` is `true`;
`note` is not empty; any pick's `why` differs from its `_why_draft`; or the file has
`"hands_off": true`. List what has arrived since instead.

**How to choose.**

1. Take every item dated in the week. Group items about the same event into one story; a story
   rests on its first item.
2. Score each story 1 to 3 on **impact** (who is affected, and how badly), **novelty** (a first, or
   more of the same) and **realness** (3: confirmed by the organization or on the record; 2: an
   independent researcher's own measurement; 1: a company's account of itself, or press with no
   primary opened).
3. A story needs **6 of 9 and realness of at least 2**. One story a week may run below the bar if
   it is the thing readers will have heard about; give it an `exception` line saying why.
4. Choose one **lead**, two to four **quick** stories, and one **personal** story if there is one:
   the item most likely to touch the reader's own life, from the People lane where possible.
   Spread the picks; do not run two stories about the same tool or company.
5. Choose up to three claims for **Take these with salt**: things that made headlines but rest on
   an unconfirmed attribution, an unnamed source, or a count no victim has confirmed.

**What to write.** Add a `digest` block to the edition file (fields in `SCHEMA.md`, "The weekly
digest"), and fill `picks` with each story's first item, its `why`, and the same text in
`_why_draft`. Write in the voice set out in `VOICE.md`. For every story: `title`, `what` (75 words
at most), `why` (why a reader with no technical background should care) and, for the lead, `who`
(whose move it is). Also write `angle`, one sentence on what the week adds up to, as a prompt for
Daria's opening. **Do not write the opening itself**; `note` is hers.

**The rules that do not bend for a friendlier voice.**

- Every sentence must be supported by the `core` of an item the story cites. No fact from memory.
- A hook is allowed only if the body states its limits (a simulation, one firm's count, a company's
  own figures). Say what was counted.
- No "first ever", "unprecedented" or "at any price" unless an item says exactly that.
- Describe; do not advise. "A site that tracks breaches has loaded the addresses" is description.
  "Check whether yours is there" is advice.
- A named company or person is never the punchline.
- List in `check` every line you would want an editor to look at twice, and in `left_out` up to
  three stories that scored well and did not run, with the reason.

The build turns the block into `newsletter/digest-<monday>.md` and works out the "How sure are
we?" word, the source labels, the deadlines and the counts from the board, so do not write those.
Hand the edition file back (see "Deliver").

---

## Forecasts — not a run's job

`forecasts.json` is Daria's, written by hand; the "do not forecast" rule above still binds
every run. A run never adds, edits or resolves a forecast, and never hands back
`forecasts.json` or `forecasts.lock.json` — the GitHub Action alone writes the lock. The
build validates forecasts on every run; if it fails on one, stop and report the error
rather than editing either file. Resolution warnings ("passed its resolveBy date") are for
Daria and go in the closing note, not in `judgmentNote`. See `FORECASTS.md`.

---

## Deliver — never publish, never push

The newsletter and the site are both **draft-only from a run's point of view.** A human reviews and
publishes; automation does not.

- **Do not** `git commit`, `git push`, open a pull request, post to Substack, send email, or create a
  scheduled task. The `newsletter/machine-speed-YYYY-MM-DD.md` the build writes is an **unpublished
  draft**; everything below its `CUT HERE` line is working notes to be rewritten or deleted by the
  human before any post — never published as-is.
- **Hand back five files** and say plainly where each goes:
  1. `data.json` → repo **root** (replaces the existing one).
  2. `dashboard-memory.md` → repo **root** (replaces the existing one).
  3. `entered.json` → repo **root** (replaces the existing one). **The build rewrites this and it
     must go up in the same upload as `data.json`** — see Guarantee 1. This list said "four files"
     and omitted it until 2026-09-09, which contradicted Guarantee 1; a run that followed the list
     literally would have re-sent every one of the day's items to `new.xml` on the next run.
  4. `archive/machine-speed-YYYY-MM-DD.html` → **`archive/`** (new file, added alongside the others —
     never replacing one).
  5. `newsletter/machine-speed-YYYY-MM-DD.md` → **`newsletter/`** (new file; unpublished draft).
     On a day the run drafted the weekly edition, also `editorial/editions/<monday>.json` →
     **`editorial/editions/`** and `newsletter/digest-<monday>.md` → **`newsletter/`** (both drafts;
     nothing is published until Daria sets `ready`).
  6. **`SOURCES.md`** → repo **root**, *only on a run that added a source* (see step 3). Most runs
     do not change it and do not hand it back.
  7. **`gap-map/data/items-snapshot.json`** → **`gap-map/data/`**, *only on a run that refreshed
     it* (see "The Gap Map"). About one run a month.
  8. **`editorial/policy.json`** → **`editorial/`**, *only on a run that changed it* (see "The
     policy sweep"). The pages, the feed and the calendar rebuild from it on upload.
- Close with **one sentence on what changed since the previous run**, and name anything notable you
  omitted or held.
- If the research turned up nothing worth adding, **say so and deliver nothing** rather than
  manufacturing a thin day. On such a day it is still fine to advance the window and re-snapshot if a
  human asks; absent that, silence is the honest result.

Uploading those files to `main` is what triggers GitHub Actions to rebuild and deploy (about a
minute). That upload is a human step, on purpose.

---

## Quick reference — the values a run relies on (all set in `build.py`; do not change in a run)

| Constant | Value | Meaning for a run |
|---|---|---|
| `NEW_WINDOW_DAYS` | `2` | Items this recent auto-enter the "New to the board" strip; `isNew` overrides. |
| `STRIP_MAX` | `6` | The "New to the board" strip is capped at six; excess warns. |
| `COVERAGE_SLACK_DAYS` | `0` | The stated period must contain every item exactly, or the build warns. |
| `FRONT_WEEKS` | `2` | The two most recent weeks show as full cards on the pre-rendered board; older in-window weeks index one line each. Does not affect Explore, which filters the whole period. |
| `LANDING` | `"home"` | The bare domain answers with the front page ("The Board": This week banner, topics, week cards). "Watchlist" is `/watchlist/`; search is `/search/`. A run never changes this. |
| `EXPLORE_PAGE` | `""` | Explore is retired; `/explore.html` redirects. A run never changes this. |
| `SHOW_FINDINGS` / `SHOW_FORECASTS` | `False` | Findings and Forecasts are held back from the live site while Daria reviews them. A run never changes these. |
| `EXPLORE_PAGE` | `"explore.html"` | Where Explore lives when it is *not* the landing page. Empty removes the feature entirely, including `board.css` / `board.js`. |
| `BOARD_PAGE` | `""` (empty) | The full pre-rendered board is not published as a page — the lane and week pages carry every item, and each dated snapshot in `archive/` is still a complete copy of that markup. |
| `GROUP_BY_WEEK` | `True` | A lane with six or more items splits under Monday–Sunday week headings. |
| `OG_IMAGE` | `"og.png"` | Social preview image, read from `assets/`. Present, and every page emits `og:image` / `twitter:image` and the card becomes `summary_large_image`; missing, and the tags are simply not emitted. A run never touches it. |
| `OG_IMAGE_W` / `OG_IMAGE_H` | `1200` / `630` | Declared dimensions. They must match the real file — platforms trust the tag, and a mismatch crops the card wrong. |
| `OG_IMAGE_ALT` | text | Alt text on the card. Describes the image, not the site. |
| `WEB_ANALYTICS_TOKEN` | set | Cloudflare Web Analytics beacon, injected before `</body>` on every generated page. The token is a public site identifier, not a secret. Empty it and the beacon and its request vanish. Redirect stubs are excluded (they would double-count their destination) and frozen snapshots already in `archive/` are never rewritten, so each keeps whatever the site carried on its own day. A run never touches this. |
| `SUBSTACK_URL` | `https://newsletter.techpointe.ai` | The newsletter moved to its own subdomain on 2026-09-03. It sits in the nav's destinations group, between Briefs and Archive. |
| `SUBSTACK_NEW_TAB` | `True` | Forces the newsletter link and subscribe button to open in a new tab even though the URL is now same-site. Without it `same_site()` would keep them in the same tab, which is right for a page of this site but wrong for a subscription flow — a reader part-way down the board should not lose their place. Set `False` to let `same_site()` decide again. |
| `GAP_MAP_URL` | `"gap-map/"` | Where the Gap Map is published. The build wraps `gap-map/body.html` in the site's head, nav and footer, and copies `support.js` and the fallback snapshot next to it. Empty removes the page, its nav link, its sitemap entry and the copied files. A run never changes this. |
| `SHOW_RUN_SNAPSHOTS` | `False` | Snapshots are built and validated but not linked in nav. |
| `SHOW_INTERNAL_NOTE` | `False` | `internalNote` stays in the data, off the page. |
| `NOTE_PLACEMENT` | `"none"` | `judgmentNote` is kept in the data and newsletter, off the board face. |
| `SITE_MARK` | `"™"` | Common-law mark; leave as-is (`®` is only lawful once registered). |

Validation lines that most often catch a run (build stops on all of these): an item missing a
required field; a duplicate `id`; an unknown lane or confidence; a non-`https://` URL; a
future-dated item; a watchlist entry with no status; an `archives[]` entry pointing at a missing
file; **no `archives[]` entry for today**; or a lingering `dossiers` key (renamed to `briefs` on
2026-08-06). Required item fields: `id, lane, date, headline, core, confidence, outlet, url`.

---

## The policy sweep — requests for comment and measures

`editorial/policy.json` holds two lists (SCHEMA.md, "The policy layer"). The build turns them
into **Open for comment** (`open-for-comment/`), the **Policy tracker** (`policy-tracker/`),
a feed (`policy-watch.xml`), a calendar of deadlines (`policy-watch.ics`) and the records as
data (`policy-watch.json`). A run keeps the file current in step 3c.

**What belongs.** A record is in scope when it is about AI and cybersecurity together, or
about cybersecurity rules that the board's items already bear on. A general AI consultation
with no security element is out; so is a general privacy one.

**Requests for comment** (`requests`): an RFI, a consultation, a call for evidence, a draft
standard open for comment, from a government, a regulator, a standards body or an industry
body, in any country.

- **Open the official page before you write a date.** `closes` is copied from the page that
  takes the responses, never from press or a law-firm note. If the official page cannot be
  opened or states no date, leave `closes` out; the record then shows under "no confirmed
  deadline", which is the honest place for it. Say in `summary` that the date is not confirmed.
- **Never edit a record because time passed.** The build works out open, closed and days
  left from `closes` and the run date. A request that closed yesterday needs no change.
- **Do set `changed` to today** when you re-check a record with no date and it still has
  none, so the build's staleness warning stays quiet for the right reason.
- **A deadline that moved:** change `closes`, set `changed`, and say so in `summary`
  ("Extended from December 18").
- **An announced consultation that is not open yet:** `"status": "upcoming"`. When it opens,
  remove `status` and add `opened` and `closes`.
- **An outcome** (a response published, a final version issued): add `outcome` in one
  sentence and `outcome_url`, and set `changed`. Do not delete closed records; the page drops
  them from view on its own after about four months.
- `who` and `how` say who may respond and how, in the official page's own terms, in under
  twenty words each.

**Measures** (`measures`): a bill, a law, an executive order, a government plan, a regulator's
action or guidance that the board follows across more than one item, or that is binding.

- `stage` is one of `proposed`, `moving`, `in-force`, `dropped`. `stage_text` says where it
  is in under eight words, date first where there is one ("Passed the House July 22").
- **When a measure moves:** change `stage` and `stage_text`, rewrite `summary` (rewrite, do
  not append), and set `changed` to **the day it moved**, not the run date. The feed sends
  one entry per stage reached, keyed on `stage` and `changed`.
- **This is not the item-level `stage` field.** "Policy items: set `stage` on bills" above is
  about `items[]` and the Gap Map; nothing in `editorial/policy.json` feeds the Gap Map, and
  the trap described there does not apply here. Set both where both apply.

**Link the board.** `items` lists the ids of the board items that report on the record. When
a run adds an item about a request or a measure, append its id here in the same run. A record
with no `items` shows as "Not yet on the board": that is a prompt to ask whether the board
should carry it, not an error.

**A new record** needs `id` (lowercase, hyphens), `added` (today) and an official `url`. A
stop says only what the official page or a board item says. If the stage of a measure cannot
be confirmed from an official source, say so in `summary` rather than guess.

**Hand back** `editorial/policy.json` on any run that changed it (see "Deliver"), and note
in the closing sentence what opened, what closes within fourteen days, and what moved.

---

#**An open request must be actionable (added 2026-12-21).** A reader should be able to respond
from the record alone. For every request that is open: `url` points at the consultation document
itself, on the issuing body's own site, not at a news release, a landing page or a law firm's
summary; `how` says in one sentence what to send and where; `respond_email` lists the address or
addresses from that document. If there is no public route (an invitation-only round table, an
"engagement" with industry), it is not a request for comment: record it as a measure or a date, or
mark it `closed` and say so in `how`. Set `changed` to the run date whenever a record is re-checked.

## Hearings, nominations and court cases (added 2026-12-14)

The sweep also keeps three things a reader cannot get from a list of bills.

**Dates to watch — the `dates` list.** A scheduled event a reader could watch, attend or plan
around: a hearing, a floor or committee vote, the day a rule takes effect, the day a law lapses.
Add one **as soon as it is scheduled**, from the committee's or body's own calendar, not after the
press has covered it. Each needs `type` (`hearing`, `vote`, `effective`, `expiry` or `other`), the
`date`, the `body` holding it, and the official `url`. Put the hour and room in `time` and how to
watch or submit a statement in `watch`, when the page gives them. When the event has happened,
add `outcome` in one or two sentences and bump `changed`; never delete the record. If it is
postponed, change `date` and say so in `summary`. Link it to a measure with `measure` when it
belongs to one.

Sweep, at least: the House and Senate committee schedules; Homeland Security, Commerce, Armed
Services, Intelligence, Judiciary and Oversight in both chambers, and House Energy and Commerce
and Science; and the equivalent committees abroad when a board item names one. Take a hearing
when its stated subject is AI and cybersecurity together, or cybersecurity the board already
covers. A general AI hearing is `pol` news if it produces any, not a date to track.

**Nominations — a measure with `kind: "nomination"`.** A post the board covers: the National
Cyber Director, the director of CISA, the heads of NSA and Cyber Command, the equivalent posts
abroad. Stages: `proposed` when announced or sent to the Senate, `moving` once a committee has
held a hearing or voted, `in-force` when confirmed, `dropped` when withdrawn, returned or voted
down. Put holds, vote counts and what is next in `stage_text` and `summary`. Report what the
nominee said and what senators did; do not characterize the nominee.

**Court cases and investigations — a measure with `kind: "case"`.** A government suing or
investigating over AI and cybersecurity, or a case that will decide who is liable. Stages:
`proposed` when filed or announced, `moving` once a court has ruled on anything or set a date,
`in-force` when decided or settled, `dropped` when dismissed or withdrawn. **Allegations are
allegations**: say who alleges what, that no court has ruled when none has, and what the other
side says. If the only source is a press report of an official's remarks, say so in `summary`.

The same rule as everywhere in this file: a date, a vote count or a stage is copied from the
official page. Where only press has it, write that in `summary` and replace it when the official
record appears.

## Trackers — a run proposes, Daria approves

`editorial/trackers.json` follows cases across items (SCHEMA.md, "The weekly layer"). A run keeps it
current so that nobody has to re-read the board to do it:

- **An item about an existing case:** append its id to that case's `items`. Nothing else.
- **An item that moves a case to a new stop** (a fix ships, exploitation is confirmed, a
  government responds): set that stop's `on`, `date` (the day it happened) and `text`
  (date first, then who, in under fifteen words), and set the case's `changed` to today.
  Leave `reviewed` as it is.
- **A new case** (a named flaw, incident, model or operation likely to recur): add it with all
  three stops and `"reviewed": false`. It stays off the site until Daria approves it.

A stop says only what an item on the board says. If no item states it, the stop stays off with
"None reported" or "Not stated". Never mark a case `reviewed` and never edit `editorial/alerts.json`: those are Daria's. The one
thing a run writes in `editorial/editions/` is the weekly draft, under the rules in "The weekly
edition"; it never sets `ready`.
