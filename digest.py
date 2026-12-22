"""The weekly digest: a paste-ready newsletter draft, rendered from an edition file.

A daily run drafts the `digest` block inside `editorial/editions/<monday>.json`
(see DAILY_RUN.md, "The weekly edition"). This module checks that block and turns
it into `newsletter/digest-<monday>.md`, in the plain-talk format described in
VOICE.md. Nothing here is sent or posted: the file is a draft for Daria to edit,
and it is rewritten on every build until the edition is marked ready.

The run writes the words. This module adds only what can be worked out from the
board itself, so that it cannot drift from the record:

  * the "How sure are we?" word and the labeled source links, from each item's
    confidence;
  * the deadlines, from editorial/policy.json;
  * the week's counts.
"""
import json
from datetime import date, timedelta
from pathlib import Path

EDITIONS = "editorial/editions"
RENDER_WEEKS = 3          # editions this recent are (re)drafted on each build
DEADLINE_DAYS = 21        # how far ahead "Have your say" looks
DEADLINES_MAX = 3
SLOTS = ("lead", "quick", "personal")
QUICK_MIN, QUICK_MAX = 2, 4
WHAT_WORDS_MAX = 75       # per story; a warning, not an error
BODY_WORDS_MAX = 800      # the whole issue above the cut; a warning
SCORE_MIN, REALNESS_MIN = 6, 2
ESTABLISHED = ("confirmed", "on-record")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def _d(iso: str) -> date:
    return date.fromisoformat(iso[:10])


def _long(iso: str) -> str:
    d = _d(iso)
    return f"{MONTHS[d.month - 1]} {d.day}"


def load(root: Path) -> dict:
    """Every edition file that carries a digest, keyed by its Monday, ready or not."""
    out = {}
    folder = root / EDITIONS
    if folder.is_dir():
        for p in sorted(folder.glob("*.json")):
            try:
                e = json.loads(p.read_text(encoding="utf-8"))
            except ValueError:
                continue          # weekly.py reports a broken edition file
            if e.get("week") and isinstance(e.get("digest"), dict):
                out[e["week"]] = e
    return out


def validate(editions: dict, data: dict):
    """(errors, warnings). An error stops the build; a warning prints and carries on."""
    errors, warnings = [], []
    by_id = {i["id"]: i for i in data["items"]}
    for mon, e in editions.items():
        where = f"{EDITIONS}/{mon}.json digest"
        dg = e["digest"]
        try:
            start = _d(mon)
        except ValueError:
            errors.append(f"{where}: week '{mon}' is not YYYY-MM-DD")
            continue
        stories = dg.get("stories", [])
        slots = [s.get("slot") for s in stories]
        if slots.count("lead") != 1:
            errors.append(f"{where}: needs exactly one story with slot 'lead'")
        if not QUICK_MIN <= slots.count("quick") <= QUICK_MAX:
            errors.append(f"{where}: needs {QUICK_MIN} to {QUICK_MAX} 'quick' stories")
        if slots.count("personal") > 1:
            errors.append(f"{where}: at most one 'personal' story")
        used = set()
        for n, s in enumerate(stories):
            sw = f"{where} story {n + 1}"
            if s.get("slot") not in SLOTS:
                errors.append(f"{sw}: slot must be one of {', '.join(SLOTS)}")
            for f in ("title", "what", "why"):
                if not str(s.get(f, "")).strip():
                    errors.append(f"{sw}: missing '{f}'")
            if not s.get("items"):
                errors.append(f"{sw}: cites no items")
            for iid in s.get("items", []):
                it = by_id.get(iid)
                if not it:
                    errors.append(f"{sw}: item '{iid}' is not on the board")
                    continue
                if iid in used:
                    warnings.append(f"{sw}: item '{iid}' is used in two stories")
                used.add(iid)
                if not start <= _d(it["date"]) <= start + timedelta(days=6):
                    warnings.append(f"{sw}: item '{iid}' is dated {it['date']}, outside the week")
            sc = s.get("score") or {}
            if not all(isinstance(sc.get(k), int) and 1 <= sc[k] <= 3
                       for k in ("impact", "novelty", "realness")):
                errors.append(f"{sw}: score needs impact, novelty and realness, each 1 to 3")
            elif (sum(sc[k] for k in ("impact", "novelty", "realness")) < SCORE_MIN
                  or sc["realness"] < REALNESS_MIN) and not s.get("exception"):
                errors.append(f"{sw}: scores below the bar ({SCORE_MIN} of 9, realness "
                              f"{REALNESS_MIN}+); add an 'exception' line saying why it runs")
            if len(str(s.get("what", "")).split()) > WHAT_WORDS_MAX:
                warnings.append(f"{sw}: 'what' runs over {WHAT_WORDS_MAX} words")
        for n, s in enumerate(dg.get("salt", [])):
            if not s.get("claim") or not s.get("because"):
                errors.append(f"{where} salt {n + 1}: needs 'claim' and 'because'")
            if s.get("item") not in by_id:
                errors.append(f"{where} salt {n + 1}: item '{s.get('item')}' is not on the board")
        for n, s in enumerate(dg.get("left_out", [])):
            if s.get("item") not in by_id:
                warnings.append(f"{where} left_out {n + 1}: item '{s.get('item')}' is not on the board")
    return errors, warnings


def how_sure(items: list) -> str:
    """One plain word for how far a story can be trusted, from its items' labels.

    The first item is the one the story rests on.
    """
    conf = [i["confidence"] for i in items]
    first = conf[0]
    if first == "press":
        return "Not yet."
    if all(c in ESTABLISHED for c in conf):
        return "Very."
    if all(c == "self-reported" for c in conf):
        return "Somewhat."
    if first == "researchers":
        return "Pretty sure."
    if "self-reported" in conf or "press" in conf:
        return "Fairly."
    return "Pretty sure."


def _link(it, lanes, site_url, text=None) -> str:
    return f'[{text or it["outlet"]}]({site_url}/{lanes[it["lane"]]["page"]}#{it["id"]})'


def _sure_line(s, by_id, lanes, conf, site_url) -> str:
    items = [by_id[i] for i in s["items"] if i in by_id]
    if not items:
        return ""
    srcs = "; ".join(f'{_link(i, lanes, site_url)} ({conf.get(i["confidence"], i["confidence"])})'
                     for i in items)
    note = (" " + s["sure"].strip()) if s.get("sure") else ""
    return f"*How sure are we? {how_sure(items)}{note}*  \n*Sources: {srcs}*"


def _story(s, by_id, lanes, conf, site_url, heading=None) -> list:
    out = [heading or f'### {s["title"]}', ""]
    if heading:
        out += [s["what"].strip(), ""]
    else:
        out += [f'**What happened:** {s["what"].strip()}', ""]
    out += [f'**Why you care:** {s["why"].strip()}', ""]
    if s.get("who"):
        out += [f'**Whose move:** {s["who"].strip()}', ""]
    line = _sure_line(s, by_id, lanes, conf, site_url)
    if line:
        out += [line, ""]
    return out


def _deadlines(policy: dict, as_of: date) -> list:
    rows = []
    for r in (policy or {}).get("requests", []):
        if r.get("status") or not r.get("closes"):
            continue
        left = (_d(r["closes"]) - as_of).days
        if 0 <= left <= DEADLINE_DAYS:
            rows.append(r)
    rows.sort(key=lambda r: r["closes"])
    out = []
    for r in rows[:DEADLINES_MAX]:
        say = r.get("plain") or f'{r.get("body", "")}: {r["title"]}'
        out.append(f'- **{_long(r["closes"])}:** {say.rstrip(".")}. [Here\'s how.]({r["url"]})')
    return out


def render(e: dict, data: dict, lanes: dict, conf: dict, site_url: str, policy: dict,
           policy_url: str = "") -> str:
    """The digest as Markdown. Everything under CUT HERE is for the editor only."""
    dg, mon = e["digest"], e["week"]
    start = _d(mon)
    by_id = {i["id"]: i for i in data["items"]}
    week = [i for i in data["items"] if start <= _d(i["date"]) <= start + timedelta(days=6)]
    as_of = _d(data["updatedISO"])
    stories = dg.get("stories", [])
    lead = [s for s in stories if s.get("slot") == "lead"]
    quick = [s for s in stories if s.get("slot") == "quick"]
    personal = [s for s in stories if s.get("slot") == "personal"]

    out = [f"# Machine Speed: the week of {_long(mon)}", ""]
    if not e.get("ready"):
        out += ["> **DRAFT, written by the run for Daria to edit.** Write the opening, change anything,",
                f'> then set `"ready": true` in `{EDITIONS}/{mon}.json`. Nothing is sent until you publish it.',
                "> Delete this box and everything under CUT HERE before posting.", ""]
    if str(e.get("note", "")).strip():
        out += [e["note"].strip(), ""]
    else:
        out += ["**[YOUR OPENING: two or three sentences, the way you'd say it to a friend.]**", ""]
        if dg.get("angle"):
            out += [f'*What the week suggests, if it helps: {dg["angle"].strip()}*', ""]
    out += ["---", ""]

    if lead:
        out += ["## The big one", ""] + _story(lead[0], by_id, lanes, conf, site_url) + ["---", ""]
    if quick:
        words = {2: "Two", 3: "Three", 4: "Four"}.get(len(quick), "A few")
        out += [f"## {words} more, quickly", ""]
        for n, s in enumerate(quick, 1):
            out += _story(dict(s, title=f'{n}. {s["title"]}'), by_id, lanes, conf, site_url)
        out += ["---", ""]
    if personal:
        s = personal[0]
        out += _story(s, by_id, lanes, conf, site_url,
                      heading=f'## {s.get("heading") or "Did this one reach you?"}') + ["---", ""]

    if dg.get("salt"):
        out += ["## Take these with salt", ""]
        for s in dg["salt"]:
            it = by_id.get(s["item"])
            tail = (f' {_link(it, lanes, site_url, conf.get(it["confidence"], it["confidence"]) + ".")}'
                    if it else "")
            out.append(f'- **“{s["claim"].strip().strip(chr(34))}”** {s["because"].strip()}{tail}')
        out += ["", "---", ""]

    if any(dg.get(k) for k in ("ahead", "behind", "not_counted")):
        out += ["## Who came out ahead", ""]
        for k, label in (("ahead", "Ahead"), ("behind", "Behind"), ("not_counted", "Not counted")):
            if dg.get(k):
                out += [f"**{label}:** {dg[k].strip()}", ""]
        out += ["---", ""]

    dl = _deadlines(policy, as_of)
    if dl:
        n = {1: "One deadline is", 2: "Two deadlines are", 3: "Three deadlines are"}[len(dl)]
        out += ["## Have your say", "",
                f"Governments ask the public for input more often than you'd think. {n} coming up:", ""]
        out += dl + [""]
        if policy_url:
            out += [f"[See everything that's open.]({site_url}/{policy_url})", ""]
        out += ["---", ""]

    est = sum(1 for i in week if i["confidence"] in ESTABLISHED)
    own = sum(1 for i in week if i["confidence"] == "self-reported")
    out += [f"**The week in one line:** {len(week)} verified items. {est} came from an organization "
            f"confirming something itself or an official on the record. {own} were companies "
            f"describing their own products.", "",
            f"*Know someone who should read this? Forward it. "
            f"[See every item from the week.]({site_url}/week/{mon}/)*", ""]

    body_words = len(" ".join(out).split())
    out += ["---", "", "<!-- CUT HERE: everything below is for the editor and is not published -->", "",
            "## Notes for the editor", "",
            f'Drafted {dg.get("drafted_on", "")} from {len(week)} items. About {body_words} words above the cut'
            + (f", over the {BODY_WORDS_MAX}-word target." if body_words > BODY_WORDS_MAX else "."), ""]
    out += ["**How the run chose**", "", "| Story | Impact | Novelty | Realness | Total |",
            "|---|---|---|---|---|"]
    for s in stories:
        sc = s.get("score") or {}
        tot = sum(sc.get(k, 0) for k in ("impact", "novelty", "realness"))
        out.append(f'| {s["title"]} | {sc.get("impact", "")} | {sc.get("novelty", "")} | '
                   f'{sc.get("realness", "")} | {tot} |'
                   + (f' Exception: {s["exception"]}' if s.get("exception") else ""))
    out.append("")
    if dg.get("left_out"):
        out += ["**Scored high but left out**", ""]
        for s in dg["left_out"]:
            it = by_id.get(s["item"])
            name = _link(it, lanes, site_url, it["headline"]) if it else s["item"]
            out.append(f'- {name}: {s.get("reason", "").strip()}')
        out.append("")
    if dg.get("check"):
        out += ["**Things to check before you publish**", ""] + [f"- {c}" for c in dg["check"]] + [""]
    return "\n".join(out)


def write_drafts(root: Path, editions: dict, data: dict, lanes: dict, conf: dict,
                 site_url: str, policy: dict, policy_url: str = "") -> list:
    """Write newsletter/digest-<monday>.md for recent editions. Returns the paths written."""
    as_of = _d(data["updatedISO"])
    written = []
    for mon, e in editions.items():
        if (as_of - _d(mon)).days > RENDER_WEEKS * 7:
            continue
        rel = f"newsletter/digest-{mon}.md"
        (root / "newsletter").mkdir(exist_ok=True)
        (root / rel).write_text(render(e, data, lanes, conf, site_url, policy, policy_url) + "\n",
                                encoding="utf-8")
        written.append(rel)
    return written
