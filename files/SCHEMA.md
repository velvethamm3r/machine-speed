# `data.json` — schema

One JSON object. Every page, the RSS feed and the newsletter draft render from it.
A daily run rewrites this file and nothing else.

```jsonc
{
  "updatedISO":     "2026-07-27T15:45:00-04:00",   // required. ISO 8601 with offset. Drives all date maths.
  "updatedDisplay": "2026-07-27, 3:45 PM ET",      // required. Shown in the "Last updated" stamp.
  "judgmentNote":   "…",                           // required. Every call you made by hand, in prose.
  "internalNote":   "…",                           // required. One sentence: what changed since the last run.
  "coverageStart":  "2026-07-01",                  // optional. First day the board claims to cover.
  "coverageEnd":    "2026-08-05",                  // optional. Last day. Omit either and it is derived
                                                   //   from the oldest / newest item, so the printed
                                                   //   label can never overstate what is on the board.
  "items":     [ /* see below */ ],                // required.
  "watchlist": [ /* see below */ ],                // required.
  "briefs":    [ /* see below */ ],                // optional. Omit it and every brief page disappears.
  "archives":  [ /* see below */ ],                // required. Must contain an entry for today.
  "about":     [ "paragraph", "paragraph" ]        // paragraphs for the About page. Rarely changes.
}
```

## items[]

```jsonc
{
  "id":         "kimi-k3-joint-eval",   // required, unique, kebab-case. Stable across runs; used as the RSS guid and the #anchor.
  "lane":       "cap",                  // required. cap | pol | def | atk | mkt | ppl
  "date":       "2026-07-23",           // required. YYYY-MM-DD. Publication or event date, not the run date.
  "headline":   "…",                    // required. One line, bold on the card.
  "core":       "…",                    // required. 1–2 factual sentences. No opinion, no adjectives doing work.
  "confidence": "on-record",            // required. See tiers below.
  "outlet":     "UK AI Security Institute / CAISI",  // required. Who published it.
  "url":        "https://…",            // required. https only. A page you actually opened.
  "isNew":      true,                   // optional. Forces into / out of the 48h strip. Omit for the date rule.
  "topics":     ["evaluation-incidents"],  // optional. Topic ids from topics.json. See below.
  "stage":      "introduced",           // optional, pol items that are bills only. See below.
  "key":        true                    // optional. A turning point; see below.
}
```

`stage` marks how far a bill has got: `introduced`, `committee`, `passed-chamber` or `enacted`.
It is optional, nothing the board renders reads it, and `validate()` does not check it — it
exists for the Gap Map at `/gap-map/`, which sorts policy items into Binding, Bill, Proposed and
Statement and otherwise has to guess that from keywords in the headline. Set it on `pol` items
that are bills and update it as they move.

**Any value makes the item a Bill there, so do not set it on anything that is not one.** An
executive order, an agency directive or a Federal Register notice carrying a `stage` is counted
as a bill and drops out of the Gap Map's "Binding only" view — and so does a bill marked
`enacted`, which is why an enacted bill is better left without the field until that rule is
reconciled. `DAILY_RUN.md` → "The Gap Map" has the full account.

`topics` files an item under the questions readers follow, using the ids in `topics.json`
(six at present: lab evaluation incidents, frontier model capability, AI in real attacks,
attacks on AI systems, AI-found vulnerabilities, critical infrastructure). An unknown id is a
hard error. An item can sit in several topics or none — a policy, defense or markets item with
no topic is still on its lane page and in search. Topics drive the `/topic/<id>/` pages and the
Findings page's **response lag**: a topic's clock starts at its first `cap` or `atk` item and
stops, lane by lane, at its first `pol`, `def` and `mkt` item on or after that date, so tag a
response to the topic it answers. Topics replaced the thread tags (`threads`) on 2026-09-30;
the watchlist itself is unchanged.

Ordering within a lane is handled by the generator (newest first) — array order does not matter.
`date` also decides which week page an item lands on: items are bucketed by the Monday of
their week, and each non-empty bucket becomes `/week/YYYY-MM-DD/`. Nothing else declares the
site's structure — change a date and the item moves pages on the next build.
Once a lane holds six or more items the generator also splits them under Monday–Sunday week
headings, clamped to `coverageStart` / `coverageEnd` so the first and last heading never claim
days outside the stated period. `date` must fall inside that period: outside is a warning,
in the future is a hard error.

### Lanes

`cap` — capability: what frontier models can now do. `pol` — policy: bills, rules, agency
action. `def` — defense: tooling, guidance and mitigations. `atk` — attacks: incidents and
intrusions. `mkt` — markets: how the money prices the risk, meaning cyber insurance,
underwriting, liability and the capital response. `ppl` — people: where this lands at home and in
town, meaning scams on individuals, children's safety, household devices, consumer protection and
local decisions about AI. `ppl` items sit outside the Gap Map and Findings counts; see
`DAILY_RUN.md`, "The People lane".

The lane set lives in `LANES` in `build.py` and nothing else hardcodes its size — the stats
grid reflows, the lane bar generates itself, and prose that counts lanes derives the number.
Adding a sixth lane is a `LANES` entry, two CSS custom properties (`--x` and `--x-soft` in
both themes) and one `.lp-x` pill rule.

### Confidence tiers

The tier describes **the kind of claim, not the identity of the publisher**. The same company
on the same blog can land in two different tiers depending on what it is asserting, and reading
these as a list of publisher types is the mistake that produces a misfiled item.

`confirmed` — the organisation that was affected says it happened to them. `claimed` — the
attacker says they did it, and nobody else has stood behind it. `researchers` — security
researchers reported it and the victim has not confirmed. `press` — established press reported
it and no primary source is available.

`on-record` and `self-reported` are the pair that gets confused, and the line between them is
whether the announcement *constitutes* the fact or merely *asserts* one.

`on-record` is for statements the speaker has formally put in its own name, where it is the only
possible authority and the statement itself is the event: a bill is introduced, a rule takes
effect, an agency issues an alert, a lab discloses that its own model did something. Nobody else
could report these, and they generally cut against the speaker's interest — an organisation
saying something costly about itself is not a claim anyone needs to reproduce.

`self-reported` is for testable claims where the party doing the measuring is the party being
measured, and no independent party has checked. Benchmark scores, head-to-head comparisons,
capability assertions, launches written to read as findings. The label exists so these appear on
the board flagged rather than endorsed. It is not a demotion, it is not about having something to
sell, and it applies to a university lab or a government agency publishing numbers on its own
tooling exactly as it applies to a company.

So a lab saying "our evaluation model escaped its sandbox" is `on-record`. The same lab saying
"our model scores 92% on a cyber benchmark" is `self-reported`. Same speaker, same post,
different tier — because the first is a disclosure only they can make and the second is a
measurement anyone could check and nobody has.

When an item mixes the two — a first-party announcement that carries a competitive benchmark
inside it — the tier follows whatever the item's `core` actually leans on. If the sentence a
reader takes away is the score, it is `self-reported`.

These two were called `official` and `vendor` until 2026-08-06. Both names described who was
speaking rather than what was being claimed, which is the distinction the tiers exist to draw,
and both smuggled in a verdict: `official` conferred the authority of a public record on a lab's
own announcement, and `vendor` read as a judgement about commerce. Snapshots in `archive/`
predating the rename still carry the old values, and the retired `.c-official` / `.c-vendor`
rules are kept in `assets/style.css` so those pages keep rendering as written.

Each tier needs a label in `CONF`, a colour in `CONF_VAR` (both in `build.py`) and a
`.c-<tier>` rule in `assets/style.css`.

`key` marks the items that actually move a story — the disclosure, the bill, the first
confirmed case — as against the ones that add detail. Key items lead the week cards on the front
page and print in bold on topic pages. Use it sparingly: if most items are key, none are.

## weekly[]

Optional. The editor's picks. The current week's picks lead the front page as "This week";
until they exist, the front page shows the week's newest items instead. Past weeks' picks lead
their week cards.

```jsonc
{
  "week":  "2026-09-21",                  // required. The Monday that starts the week.
  "note":  "…",                           // optional. One or two sentences above the picks.
  "picks": [                              // required. Five is the design; more warns.
    { "item": "microsoft-storm-3168-azure-service-principals", "why": "One line on why it matters." }
  ]
}
```

Order does not matter; the build matches picks to weeks by `week`.

## corrections[]

Optional. The public corrections log at `/corrections/`.

```jsonc
{
  "date": "2026-08-24",                    // required. The day the item was corrected.
  "item": "google-mandiant-avdh-agentic-vuln-discovery",  // optional. The corrected item's id.
  "text": "Date corrected from Aug 19 to Aug 18, …"       // required. What changed, in a sentence or two.
}
```

Add an entry whenever a published item changes in a way a reader could have relied on: a wrong
date, a figure the primary did not support, a claim tied to the wrong event. A sourcing upgrade
that changes nothing a reader relied on (press → the primary, same facts) does not need one.
Entries are never deleted. An `item` that has since left the board prints without a link.

## entities.json

Not part of `data.json`: a separate file listing the organisations, model families, platforms
and actors the build tags items with, by matching each entity's `aliases` (case-sensitive,
whole word) in the item's `headline` and `core`. Tags are derived on every build and never
stored on items. `weights` (`open` / `closed`) is set on a model family only where the board's
own items establish it. Adding an alias retags the whole board on the next build.

## watchlist[]

```jsonc
{
  "thread":  "Tracked bills",   // required. Short, stable label — the same thread keeps the same name across runs.
  "status":  "…",               // required. Current state in one or two sentences.
  "changed": "2026-07-23",      // YYYY-MM-DD, or "" if it has never moved. Rendered as "—" when empty.
  "topic":   "evaluation-incidents",  // optional. A topic id from topics.json; see below.
  "items":   ["item-id", "…"]        // optional. Board items that belong to this thread.
}
```

`topic` lists the thread on that topic's page; a thread with no topic is listed under "Also
watching" on the Watchlist page. An unknown topic id is a hard error. `items` is what a reader
sees when they open a thread there: each item's headline, linking to its card, and its original
source. A thread with no `items` shows its `status` instead. An item id no longer on the board is
a warning.

Watchlist threads persist. When nothing moved, carry the entry forward with its old `changed`
date rather than deleting it — the point of the panel is that it survives quiet days.

The word "thread" here means a running storyline the board keeps an eye on, and it is
unrelated to `briefs[]` below. The two were easy to confuse while the brief pages were also
called threads, which is part of why they are not any more.

## briefs[]

A lane card answers "what happened today". A brief answers "how did this thing unfold" —
one incident laid out in dated stages, each stage carrying its own sources and its own
confidence label, so a reader can tell what the affected organisation confirmed on day one
from what the press reconstructed a week later.

```jsonc
{
  "slug":    "openai-hugging-face-eval-breach",  // required, unique, kebab-case. Becomes /brief/<slug>/.
  "title":   "…",                                // required. One line.
  "summary": "…",                                // required. 1–2 sentences; also the page description and the card blurb.
  "lane":    "atk",                              // optional. Colours the card and the timeline rail. Same values as items[].
  "status":  "Active",                           // optional. Free text — "Active", "Resolved", "Dormant".
  "opened":  "2026-07-09",                       // optional. First stage date, stated rather than derived.
  "updated": "2026-08-05",                       // optional. Sorts the index, newest first.
  "acts":    [ /* see below */ ],                // optional. The panel layout. Omit for a plain timeline.
  "stages":  [ /* see below */ ]                 // required. At least one.
}
```

This key was called `dossiers` until 2026-08-06, and the pages it produced were called
threads. Nothing inside an entry changed in the rename. `validate()` hard-errors if the old
key is still present rather than building a site with every brief silently missing.

### stages[]

```jsonc
{
  "date":       "2026-07-16",           // required. YYYY-MM-DD. Cannot be later than updatedISO.
  "act":        "containment",          // required *if* the brief has acts[]; forbidden-in-practice otherwise (ignored).
  "label":      "Hugging Face discloses",  // required. Short title for the stage.
  "what":       "…",                    // required. What happened, factually.
  "confidence": "confirmed",            // optional. Same tiers as items[]. Per stage, not per brief.
  "sources":    [ {"url": "https://…", "outlet": "…"} ],  // required. At least one, https only, opened.
  "disputed":   "…",                    // optional. Prints as "Contested:" — a figure the sources disagree about.
  "note":       "…"                     // optional. Prints as "Note:" — a scope limit; what the source does not say.
}
```

Stages render in date order. `disputed` and `note` are deliberately separate: `disputed`
is for a number two sources give differently, where picking one quietly is the failure the
sourcing rules exist to prevent; `note` is for what a source does *not* claim, which matters
most where a stage sits next to another one it is easily read as explaining.

`validate()` holds briefs to the same standard as items — every stage needs at least one
`https://` source with an outlet, no stage may be dated in the future, slugs must be unique
and kebab-case, and an unknown lane or confidence value is a hard error. Omit the whole key
and the build is byte-identical to one from before the feature existed: no Briefs nav link,
no index page, no board rail, no sitemap entries.

### acts[]

Optional. Without it a brief renders as one timeline, twelve stages deep, which is accurate
and hard to read: everything looks equally important and the reader has to hold the shape in
their head. `acts[]` groups the same stages into numbered panels — what happened, how it was
contained, how the market reacted, what each company said — and lets two panels sit side by
side when they are two answers to one question rather than two consecutive beats.

```jsonc
{
  "id":       "containment",            // required, unique within the brief, kebab-case.
  "kind":     "Containment & disclosure",  // optional. Small label above the headline. Defaults to the lane name.
  "lane":     "atk",                    // optional. Colours the panel. Defaults to the brief's lane.
  "when":     "Jul 16 – 29",            // optional. Free text, right-aligned in the panel header. Not parsed.
  "row":      3,                        // optional. Acts sharing a row sit side by side. Max 2 (ACT_ROW_MAX).
  "headline": "…",                      // required. One sentence naming what this stretch of time amounts to.
  "note":     "…",                      // optional. Prints as "Note:" above the bullets — a scope limit on the panel.
  "items":    ["ai-kill-switch-act"]    // optional. Board item ids folded in as extra bullets.
}
```

**An act carries no facts of its own.** Every bullet in a panel is either one of the brief's
own stages or an existing `items[]` entry folded in by id, rendered with its own wording, its
own confidence label and its own source link. That is the property that makes the layout safe
to rearrange: you can add an act, merge two, or delete `acts[]` entirely and no sourced claim
moves. The one thing an act does assert is its `headline`, which is a summary of the bullets
underneath it — so a headline must not introduce a fact that no bullet supports. If you want
to say something the sources do not, the answer is a new stage with a source, not a headline.

Numbering is derived, never written down: panels are numbered by row in the order they appear,
and two acts sharing a row become 3A and 3B. Stages and folded items interleave by date inside
a panel rather than sitting in two blocks, and a folded item is marked with a hollow bullet
and a link back to the lane page it was filed on.

`validate()` refuses the silent failures specifically: an act id that repeats, a stage
pointing at an act that does not exist, a stage with no `act` at all in a brief that has
`acts[]` (it would vanish from the page), more than two acts on one row, and a folded item id
that is not in `items[]`. An act with neither stages nor items is a warning, not an error —
its headline would be standing on nothing.

`row` is a grouping key, not a position: the value itself is arbitrary, only sameness matters,
and rows render in the order their first act appears in `acts[]`.

## archives[]

```jsonc
{
  "date":  "2026-07-27",                              // required. Newest first.
  "file":  "archive/machine-speed-2026-07-27.html",   // required. Path relative to the repo root.
  "items": 16,                                        // item count in that snapshot.
  "note":  "…"                                        // one-line description of the day.
}
```

`build.py` fails the build if there is no entry for today, and also fails if an entry points at
a file that isn't in the repo — that combination is the cheapest guard against both a run that
forgets to snapshot itself and an archive page full of 404s.

## How the pieces connect

`data.json` is read by `build.py`, which pre-renders every page into `dist/` — all content is
in the HTML itself, so search engines, RSS readers, link previews, screen readers and no-JS
browsers see the full board. The client-side JavaScript is the theme toggle in
`assets/theme.js`, the Explore board in `assets/board.js`, and the Cloudflare Web Analytics
beacon set by `WEB_ANALYTICS_TOKEN`. `archive/` and `newsletter/` are written back into the
repo (not `dist/`) so history and drafts survive every rebuild. The only requests leaving the
page are the Google Fonts display face and the analytics beacon; empty `DISPLAY_FONT_URL` and
`WEB_ANALYTICS_TOKEN` and the site fetches nothing from a CDN at all.

## The weekly layer: editorial/trackers.json, editorial/alerts.json, editorial/editions/

Three small files outside `data.json`, read by `weekly.py`. All three are optional; with none
of them the Archive page still lists every edition and each edition is built from the week's
key items.

### editorial/trackers.json

One tracker per topic. A tracker follows *cases* (a flaw, an incident, a model, an operation)
across the items that mention them, each case drawn as a line with three stops.

```jsonc
{
  "topic":  "ai-found-vulnerabilities",   // required. A topic id from topics.json.
  "title":  "Named flaws and how far each has gone",
  "tone":   "harm",                        // colour of the third stop: harm, policy or access.
  "stages": ["Found with AI", "Fix available", "Exploited in the wild"],   // exactly three.
  "noun": "…", "say2": "…", "say3": "…", "note": "…",   // the summary sentence above the cases.
  "chipOn": "Exploited", "chipOff": "No exploitation reported",   // filter labels for stop three.
  "open":   "php2shell",                   // optional. The case whose thread starts open.
  "figures": [ { "big": "14", "of": "of 1,061", "text": "…", "source": "VulnCheck · Jul 28" } ],  // optional tiles.
  "cases": [ {
    "id":   "php2shell",                   // required, unique across the file.
    "name": "PHP2Shell",
    "sub":  "CVE-2026-109618, CVE-2026-109619",
    "reviewed": false,                     // false keeps the case off the site until a person approves it.
    "changed":  "2026-11-18",              // optional. Set by a run when it edits a live case.
    "stops": [                             // exactly three, in stage order.
      { "on": true,  "date": "2026-10-21", "text": "Wiz, with Gemini 4 Argon …" },
      { "on": true,  "date": "2026-10-21", "text": "Oct 21 · patched PHP releases" },
      { "on": false, "text": "None reported" }
    ],
    "items": ["wiz-php2shell-ai-assisted-php-core-rce", "…"]   // the thread: board item ids.
  } ]
}
```

`date` is the day a stop was reached. It decides which cases appear under "Stories that moved
this week" in an edition, and how a case is drawn in an older edition (a stop reached later
shows as "Not yet"). A reached stop with no date counts as reached but never as "moved".

### editorial/alerts.json

```jsonc
{ "item": "european-commission-artex-attack-sysper-mypmo",   // a board item id.
  "type": "impact",                                           // impact or novel.
  "why":  "Staff pay and medical-reimbursement systems taken offline" }
```

The newest six show on the Archive page; a pick that is also an alert wears the tag in its edition.

### editorial/editions/<monday>.json

The same shape as a `weekly[]` entry, in a file small enough to edit by hand, plus `lanes`:

```jsonc
{ "week": "2026-10-12", "ready": true,
  "note": "…", "picks": [ { "item": "…", "why": "…" } ],
  "lanes": { "atk": "item-id", "cap": "item-id" } }   // "One more from each lane". Optional per lane.
```

A file wins over the `weekly[]` entry for the same week. `"ready": false` makes the build ignore
the file, so a half-written edition never breaks a deploy. Keys beginning with `_` are notes for
the editor and are ignored. `python3 tools/new_edition.py` writes a pre-filled one.

## The policy layer: editorial/policy.json

Two lists. `requests` are requests for public comment; `measures` are bills, orders and rules.
Both link to the board through `items`, as tracker cases do. The build (`policy.py`) renders
`open-for-comment/`, `policy-tracker/`, `policy-watch.xml`, `policy-watch.ics` and
`policy-watch.json` from this file. An empty or missing file removes all five and the nav link.

Fields shared by both lists:

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Lowercase letters, digits and hyphens. Unique across both lists. Never reused. |
| `title` | yes | Plain-language name of the request or measure. |
| `jurisdiction` | yes | One of `us`, `us-state`, `uk`, `eu`, `ca`, `au`, `jp`, `kr`, `in`, `sg`, `intl`, `other`. |
| `summary` | yes | One or two sentences. Rewritten, not appended to, when the record changes. |
| `url` | yes | The official page. Absolute http(s) link. |
| `identifier` | no | Docket, bill or document number, e.g. `H.R. 8800`, `CP17/26`, `EO 14409`. |
| `items` | no | Board item ids that report on this record. Each must exist in `data.json`. |
| `added` | yes | `YYYY-MM-DD` the record was first logged. Never changed. |
| `changed` | measures: yes | `YYYY-MM-DD` of the last real change: for a measure, the day it reached its current stage; for a request, the day a date, status or outcome was last changed or re-checked. |

`requests[]` only:

| Field | Required | Meaning |
|---|---|---|
| `body` | yes | Who is asking: the agency, regulator or body. |
| `opened` | no | `YYYY-MM-DD` the request opened. |
| `closes` | no | `YYYY-MM-DD` responses are due, copied from the official page. Leave out when not confirmed. |
| `status` | no | Only `upcoming` (announced, not open) or `closed` (closed, with no exact date known). Leave out otherwise: open and closed-by-date are worked out from `closes`. |
| `who` | no | Who may respond. |
| `how` | no | How to respond. |
| `respond_email` | no | List of addresses that take responses. Shown as one-tap buttons while the request is open. Copy them from the official document, never from a news report. |
| `outcome` | no | One sentence on the result, once there is one. |
| `outcome_url` | no | Link to the result. |

`measures[]` only:

| Field | Required | Meaning |
|---|---|---|
| `kind` | yes | One of `bill`, `law`, `order`, `plan`, `regulator`, `guidance`. |
| `stage` | yes | One of `proposed`, `moving`, `in-force`, `dropped`. |
| `stage_text` | yes | Where it stands, in under eight words, date first where there is one. |

What the build derives and never stores: a request's state (`open`, `nodate`, `upcoming`,
`closed`), its days left, and the feed's one-time "closing soon" entry, sent when a request
comes within seven days of its deadline. `policy-watch.json` carries the derived `state` and
`days_left` alongside the stored fields.

This `stage` is separate from the optional `stage` on `items[]` (which the Gap Map reads).

### Dates, nominations and court cases (added 2026-12-14)

`editorial/policy.json` has a third list, `dates`, and two more values for a measure's `kind`.

| `dates[]` field | Required | Meaning |
|---|---|---|
| `id` | yes | Lowercase letters, digits and hyphens; unique in the file |
| `type` | yes | `hearing`, `vote`, `effective`, `expiry` or `other` |
| `date` | yes | `YYYY-MM-DD`, from the official calendar |
| `title`, `body`, `jurisdiction`, `url`, `summary`, `added` | yes | As for a request. `body` is who holds the event |
| `time` | no | The hour and place, as the official page gives them |
| `watch` | no | How to watch, attend or submit a statement |
| `outcome`, `outcome_url` | no | What happened, once it has. A date with an outcome is shown under "Just happened" |
| `measure` | no | The `id` of a measure in this file that the date belongs to |
| `items` | no | Board item ids that report on it |

The build shows dates on or after the run date under "Dates to watch", and those of the last 21
days under "Just happened". Every date is an all-day event in `policy-watch.ics` and an entry in
`policy-watch.xml`, with a second entry when an outcome is recorded.

A measure's `kind` may now also be `nomination` or `case`. The stages keep their names; for a
nomination `in-force` means confirmed, and for a case it means decided or settled.

## The weekly digest: the `digest` block in `editorial/editions/<monday>.json`

A run drafts this block (`DAILY_RUN.md`, "The weekly edition") and `digest.py` renders it to
`newsletter/digest-<monday>.md`. It is ignored by the site. An edition file without it behaves
exactly as before.

```jsonc
{
  "week": "2026-11-30",
  "ready": false,                 // only Daria sets this to true
  "note": "",                     // Daria's opening. A run never writes it.
  "picks": [                      // as before, plus _why_draft so an edit can be detected
    {"item": "<item id>", "why": "…", "_why_draft": "…"}
  ],
  "digest": {
    "drafted_on": "2026-12-04",
    "angle": "One sentence on what the week adds up to. A prompt for the opening; not published.",
    "stories": [
      {
        "slot": "lead",           // exactly one lead, 2 to 4 quick, at most one personal
        "title": "…",
        "items": ["<item id>", "…"],   // the first is the item the story rests on
        "what": "…",              // 75 words at most
        "why": "…",               // printed as "Why you care"
        "who": "…",               // optional, "Whose move"; use it on the lead
        "sure": "…",              // optional sentence after the How-sure word
        "heading": "…",           // personal slot only: replaces "Did this one reach you?"
        "score": {"impact": 3, "novelty": 2, "realness": 3},
        "exception": "…"          // required if the score is under 6 or realness under 2
      }
    ],
    "salt": [{"claim": "…", "because": "…", "item": "<item id>"}],
    "ahead": "…", "behind": "…", "not_counted": "…",
    "left_out": [{"item": "<item id>", "reason": "…"}],
    "check": ["A line the editor should look at twice, and why."]
  }
}
```

The build works out, and a run must not write: the "How sure are we?" word (from the cited
items' `confidence`), the labeled source links, the deadlines (open requests in
`editorial/policy.json` closing within 21 days; a request's optional `plain` field is the
one-line description used here), and the week's counts.

A story citing an item that is not on the board, a missing lead, or a score under the bar with no
`exception` is a hard error. A `what` over 75 words or an issue over 800 words is a warning.

