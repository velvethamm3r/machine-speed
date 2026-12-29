"""The policy layer: requests for comment and a tracker of measures.

Two pages, one feed, one calendar and one data file, all generated from
`editorial/policy.json`:

    open-for-comment/index.html   Open for comment — live requests, soonest deadline first
    policy-tracker/index.html     Policy tracker — bills, orders and rules by jurisdiction
    policy-watch.xml              RSS: new requests, closing-soon reminders, stage changes
    policy-watch.ics              Calendar of comment deadlines (subscribe once, stays current)
    policy-watch.json             The same records as open data

Why a file of its own rather than more fields on items[]: a request for comment
or a bill is a *thing that persists and changes state* (opens, closes, moves a
stage), while a board item is a dated report of one event. The two link through
`items` — the board item ids that report on the record — exactly as tracker
cases do in editorial/trackers.json. Nothing here touches items[], so the Gap
Map's `stage` rule (DAILY_RUN.md, "Policy items") is unaffected.

A daily run keeps the file current (DAILY_RUN.md, "The policy sweep"). The
build derives everything that depends on today's date — open or closed, days
left, closing-soon reminders — from `closes` and the run date, so a record never
needs editing just because time passed.

Set POLICY_URL to "" and the pages, the nav link, the feed, the calendar and the
sitemap entries all leave the build; the file and this module can stay.
"""

import json
import re
from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path

# Not "policy/": that path is the Policy lane page, and has been since the first build.
POLICY_URL = "open-for-comment/"
TRACKER_URL = "policy-tracker/"
POLICY_NAV = "Open for comment"
POLICY_FEED = "policy-watch.xml"
POLICY_ICS = "policy-watch.ics"
POLICY_JSON = "policy-watch.json"
EDITORIAL = "editorial"

CLOSING_SOON_DAYS = 14   # a deadline this near is shown in the warning color
REMIND_DAYS = 7          # the feed sends one "closes in N days" reminder inside this window
CLOSED_SHOW_DAYS = 120   # how long a closed request stays under "Recently closed"
STALE_DAYS = 45          # warn when an undated or upcoming request has not been re-checked
FEED_MAX = 60

# Order here is the order sections appear on the tracker and filters appear on both pages.
JURISDICTIONS = {
    "us": "United States",
    "us-state": "US states",
    "uk": "United Kingdom",
    "eu": "European Union",
    "ca": "Canada",
    "au": "Australia",
    "jp": "Japan",
    "kr": "South Korea",
    "in": "India",
    "sg": "Singapore",
    "intl": "International and industry bodies",
    "other": "Elsewhere",
}
KINDS = {
    "bill": "Bill",
    "law": "Law",
    "order": "Executive order",
    "plan": "Government plan",
    "regulator": "Regulator action",
    "guidance": "Guidance",
    "nomination": "Nomination",
    "case": "Court case or investigation",
}
# A dated event: something scheduled that a reader could watch, attend or plan around.
DATE_TYPES = {
    "hearing": "Hearing",
    "vote": "Vote",
    "effective": "Takes effect",
    "expiry": "Lapses unless renewed",
    "other": "Date",
}
DATES_PAST_DAYS = 21     # how long a past date stays under "Just happened"
# stage -> (how many of the three marks are filled, label)
STAGES = {
    "proposed": (1, "Proposed or announced"),
    "moving": (2, "Moving: through a committee, a chamber or final stages"),
    "in-force": (3, "Signed, published, confirmed, decided or in force"),
    "dropped": (0, "Dropped or lapsed"),
}
EMAIL = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")   # respond_email entries
REQUEST_STATUS = ("upcoming", "closed")   # the only values a record may set by hand

_ID = re.compile(r"^[a-z0-9][a-z0-9-]{2,80}$")


def _d(iso: str) -> date:
    return datetime.strptime(iso, "%Y-%m-%d").date()


def _is_date(v) -> bool:
    try:
        _d(v)
        return True
    except (TypeError, ValueError):
        return False


def load(root: Path) -> dict:
    """{"requests": [...], "measures": [...], "dates": [...]} — all empty when the file is missing."""
    path = root / EDITORIAL / "policy.json"
    if not path.exists():
        return {"requests": [], "measures": [], "dates": []}
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {"requests": raw.get("requests", []), "measures": raw.get("measures", []),
            "dates": raw.get("dates", [])}


def validate(pol: dict, data: dict):
    """Structural checks. An error stops the build, as a bad item does."""
    errors, warnings = [], []
    ids = {i.get("id") for i in data.get("items", [])}
    as_of = (data.get("updatedISO") or "")[:10]
    seen = set()

    def common(r, where, need):
        for k in need:
            if not r.get(k):
                errors.append(f"{where}: missing {k}")
        rid = r.get("id", "")
        if rid and not _ID.match(rid):
            errors.append(f"{where}: id must be lowercase letters, digits and hyphens")
        if rid in seen:
            errors.append(f"{where}: duplicate id")
        seen.add(rid)
        if r.get("jurisdiction") not in JURISDICTIONS:
            errors.append(f"{where}: jurisdiction must be one of {', '.join(JURISDICTIONS)}")
        if r.get("url") and not str(r["url"]).startswith(("https://", "http://")):
            errors.append(f"{where}: url must be an absolute http(s) link")
        for k in ("added", "changed", "opened", "closes", "date"):
            if r.get(k) and not _is_date(r[k]):
                errors.append(f"{where}: {k} must be YYYY-MM-DD")
        for iid in r.get("items", []):
            if iid not in ids:
                errors.append(f"{where}: items lists '{iid}', which is not on the board")

    for r in pol["requests"]:
        where = f"editorial/policy.json request '{r.get('id')}'"
        common(r, where, ("id", "title", "body", "jurisdiction", "url", "summary", "added"))
        if r.get("status") and r["status"] not in REQUEST_STATUS:
            errors.append(f"{where}: status may only be {' or '.join(REQUEST_STATUS)}; "
                          "open and closed-by-date are worked out from closes")
        if _is_date(r.get("opened")) and _is_date(r.get("closes")) and r["closes"] < r["opened"]:
            errors.append(f"{where}: closes is before opened")
        if as_of and not r.get("closes") and r.get("status") != "closed":
            checked = r.get("changed") or r.get("added")
            if _is_date(checked) and (_d(as_of) - _d(checked)).days > STALE_DAYS:
                warnings.append(f"{where}: no closing date and not re-checked since {checked}")

    for m in pol["measures"]:
        where = f"editorial/policy.json measure '{m.get('id')}'"
        common(m, where, ("id", "title", "jurisdiction", "kind", "stage", "stage_text",
                          "summary", "url", "added", "changed"))
        if m.get("kind") and m["kind"] not in KINDS:
            errors.append(f"{where}: kind must be one of {', '.join(KINDS)}")
        if m.get("stage") and m["stage"] not in STAGES:
            errors.append(f"{where}: stage must be one of {', '.join(STAGES)}")

    measure_ids = {m.get("id") for m in pol["measures"]}
    for e in pol.get("dates", []):
        where = f"editorial/policy.json date '{e.get('id')}'"
        common(e, where, ("id", "title", "body", "jurisdiction", "type", "date", "url",
                          "summary", "added"))
        if e.get("type") and e["type"] not in DATE_TYPES:
            errors.append(f"{where}: type must be one of {', '.join(DATE_TYPES)}")
        if e.get("measure") and e["measure"] not in measure_ids:
            errors.append(f"{where}: measure '{e['measure']}' is not a measure in this file")
    return errors, warnings


class Policy:
    def __init__(self, pol: dict, data: dict, lanes: dict, fmt_date, site_url: str):
        self.requests = pol["requests"]
        self.measures = pol["measures"]
        self.dates = pol.get("dates", [])
        self.lanes = lanes
        self.fmt = fmt_date
        self.site_url = site_url
        self.as_of = (data.get("updatedISO") or "")[:10]
        self.today = _d(self.as_of)
        self.by_id = {i["id"]: i for i in data.get("items", [])}

    def __bool__(self):
        return bool(self.requests or self.measures or self.dates)

    # -- requests -----------------------------------------------------------
    def days_left(self, r) -> int:
        return (_d(r["closes"]) - self.today).days

    def state(self, r) -> str:
        """open | nodate | upcoming | closed — worked out, never stored (bar the two overrides)."""
        if r.get("status") == "closed":
            return "closed"
        if r.get("status") == "upcoming":
            return "upcoming"
        if r.get("closes"):
            return "open" if self.days_left(r) >= 0 else "closed"
        return "nodate"

    def in_state(self, state: str):
        rows = [r for r in self.requests if self.state(r) == state]
        if state == "open":
            return sorted(rows, key=lambda r: r["closes"])
        if state == "closed":
            rows = [r for r in rows if not r.get("closes")
                    or (self.today - _d(r["closes"])).days <= CLOSED_SHOW_DAYS]
            return sorted(rows, key=lambda r: r.get("closes") or r.get("changed") or r["added"],
                          reverse=True)
        return sorted(rows, key=lambda r: r.get("changed") or r["added"], reverse=True)

    # -- dates ---------------------------------------------------------------
    def dates_ahead(self):
        """Scheduled events on or after the run date, soonest first."""
        return sorted((e for e in self.dates
                       if _d(e["date"]) >= self.today and not e.get("outcome")),
                      key=lambda e: e["date"])

    def dates_past(self):
        """Events of the last few weeks, newest first, so the outcome can be read."""
        rows = [e for e in self.dates
                if (0 < (self.today - _d(e["date"])).days <= DATES_PAST_DAYS)
                or (e.get("outcome") and 0 <= (self.today - _d(e["date"])).days <= DATES_PAST_DAYS)]
        return sorted(rows, key=lambda e: e["date"], reverse=True)

    def long_date(self, iso: str) -> str:
        # build.py's fmt_date already carries the year ("Dec 18, 2026").
        return self.fmt(iso)


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------
HEAD = ('<link rel="stylesheet" href="{p}policy.css{v}">\n'
        '<link rel="alternate" type="application/rss+xml" title="Machine Speed — policy" '
        'href="{site}/' + POLICY_FEED + '">\n')


def head(asset_prefix: str, site_url: str, v_css: str = "") -> str:
    return HEAD.format(p=asset_prefix, v=v_css, site=site_url)


def _board_links(site, p, rec) -> str:
    """The official link, then whether the board carries it — and where."""
    out = [f'<a href="{escape(rec["url"], quote=True)}" rel="noopener">Official page ↗</a>']
    its = [p.by_id[i] for i in rec.get("items", []) if i in p.by_id]
    if its:
        it = max(its, key=lambda x: x["date"])
        href = f'{site.prefix}{p.lanes[it["lane"]]["page"]}#{it["id"]}'
        more = f" and {len(its) - 1} more" if len(its) > 1 else ""
        out.append(f'<a class="pol-onb" href="{href}">On the board, {p.fmt(it["date"])}{more}</a>')
    else:
        out.append('<span class="pol-onb no">Not yet on the board</span>')
    return " ".join(out)


def _tabs(site, here: str) -> str:
    def tab(url, label):
        cur = ' aria-current="page"' if url == here else ""
        return f'<a class="pol-tab" href="{site.prefix}{url}"{cur}>{label}</a>'
    return ('<nav class="pol-tabs" aria-label="Policy pages">'
            + tab(POLICY_URL, "Open for comment") + tab(TRACKER_URL, "Policy tracker")
            + f'<span class="pol-subs"><a href="{site.prefix}{POLICY_FEED}">RSS</a>'
            f'<a href="{site.prefix}{POLICY_ICS}">Calendar</a>'
            f'<a href="{site.prefix}{POLICY_JSON}">Data</a></span></nav>')


def _filters(codes) -> str:
    """Jurisdiction filter. Rendered as buttons; the inline script hides rows."""
    present = [c for c in JURISDICTIONS if c in codes]
    if len(present) < 2:
        return ""
    btns = ['<button type="button" class="pol-f" data-pol-j="" aria-pressed="true">Everywhere</button>']
    btns += [f'<button type="button" class="pol-f" data-pol-j="{c}" aria-pressed="false">'
             f'{escape(JURISDICTIONS[c])}</button>' for c in present]
    return ('<div class="pol-filters" role="group" aria-label="Filter by place" hidden>'
            + "".join(btns) + '</div>')


# Runs on both pages. Server-rendered text is correct as of the build; this only
# refreshes "N days left" for a reader who opens the page later in the day or
# from a cached copy, and wires the place filter. Nothing breaks without it.
SCRIPT = """<script>
(function(){
  var MS=864e5, now=new Date(), today=Date.UTC(now.getFullYear(),now.getMonth(),now.getDate());
  document.querySelectorAll('[data-closes]').forEach(function(el){
    var p=el.getAttribute('data-closes').split('-'), d=Math.round((Date.UTC(+p[0],+p[1]-1,+p[2])-today)/MS);
    if(d<0){el.textContent='Closed';el.className='pol-due none';}
    else{el.textContent=d===0?'Closes today':d+(d===1?' day left':' days left');
         el.className='pol-due '+(d<=%d?'soon':'later');}
  });
  var bar=document.querySelector('.pol-filters'); if(!bar) return; bar.hidden=false;
  bar.addEventListener('click',function(e){
    var b=e.target.closest('button'); if(!b) return; var j=b.getAttribute('data-pol-j');
    bar.querySelectorAll('button').forEach(function(x){x.setAttribute('aria-pressed',String(x===b));});
    document.querySelectorAll('[data-j]').forEach(function(r){r.hidden=!!j&&r.getAttribute('data-j')!==j;});
    document.querySelectorAll('.pol-sec').forEach(function(s){
      var rows=s.querySelectorAll('[data-j]'); if(!rows.length) return;
      s.hidden=!s.querySelector('[data-j]:not([hidden])');});
  });
})();
</script>""" % CLOSING_SOON_DAYS


def _due(p, r) -> str:
    d = p.days_left(r)
    cls = "soon" if d <= CLOSING_SOON_DAYS else "later"
    text = "Closes today" if d == 0 else f"{d} day{'' if d == 1 else 's'} left"
    return f'<span class="pol-due {cls}" data-closes="{r["closes"]}">{text}</span>'


def _request_row(site, p, r, right: str, body: str) -> str:
    return (f'<article class="pol-row" id="{escape(r["id"])}" data-j="{r["jurisdiction"]}">'
            f'<div><div class="pol-kicker">{escape(JURISDICTIONS[r["jurisdiction"]])} · '
            f'{escape(r["body"])}</div><h3>{escape(r["title"])}</h3>{body}'
            f'<div class="pol-links">{_board_links(site, p, r)}</div></div>'
            f'<div class="pol-side">{right}</div></article>')


def open_body(site, p) -> str:
    live, nodate = p.in_state("open"), p.in_state("nodate")
    coming, closed = p.in_state("upcoming"), p.in_state("closed")

    def how(r):
        bits = [f'<b>Closes {p.long_date(r["closes"])}.</b>'] if r.get("closes") else []
        if r.get("who"):
            bits.append(f'Who can respond: {escape(r["who"])}.')
        if r.get("how"):
            bits.append(escape(r["how"]))
        acts = ""
        if p.state(r) in ("open", "nodate"):
            mails = [m for m in r.get("respond_email", []) if EMAIL.match(m)]
            acts = "".join(f'<a class="pol-act" href="mailto:{escape(m, quote=True)}">Email {escape(m)}</a>'
                           for m in mails)
            acts += (f'<a class="pol-act ghost" href="{escape(r["url"], quote=True)}" target="_blank" '
                     f'rel="noopener">Read the official document ↗</a>')
            acts = f'<p class="pol-acts">{acts}</p>'
        return f'<p>{escape(r["summary"])}</p><p class="pol-how">{" ".join(bits)}</p>{acts}'

    secs = [f'<section class="pol-sec"><div class="pol-sechead"><h2>Open at board update '
            f'<span>{len(live)}</span></h2></div>'
            + ("".join(_request_row(site, p, r, _due(p, r), how(r)) for r in live)
               or '<p class="pol-empty">Nothing with a deadline is open right now.</p>')
            + '</section>']
    ahead, past = p.dates_ahead(), p.dates_past()

    def date_row(e, side):
        bits = []
        if e.get("time"):
            bits.append(f'<b>{escape(e["time"])}.</b>')
        if e.get("watch"):
            bits.append(escape(e["watch"]))
        how_ = f'<p class="pol-how">{" ".join(bits)}</p>' if bits else ""
        out_ = ""
        if e.get("outcome"):
            link = (f' <a href="{escape(e["outcome_url"], quote=True)}" rel="noopener">Read it ↗</a>'
                    if e.get("outcome_url") else "")
            out_ = f'<p><b>What happened:</b> {escape(e["outcome"])}{link}</p>'
        tracked = (f'<a href="{site.prefix}{TRACKER_URL}#{escape(e["measure"])}">In the tracker →</a>'
                   if e.get("measure") else "")
        return (f'<article class="pol-row" id="{escape(e["id"])}" data-j="{e["jurisdiction"]}">'
                f'<div><div class="pol-kicker">{escape(DATE_TYPES[e["type"]])} · '
                f'{escape(JURISDICTIONS[e["jurisdiction"]])} · {escape(e["body"])}</div>'
                f'<h3>{escape(e["title"])}</h3><p>{escape(e["summary"])}</p>{how_}{out_}'
                f'<div class="pol-links">{_board_links(site, p, e)}{tracked}</div></div>'
                f'<div class="pol-side">{side}</div></article>')

    if ahead:
        def when_(e):
            d = (_d(e["date"]) - p.today).days
            cls = "soon" if d <= CLOSING_SOON_DAYS else "later"
            return f'<span class="pol-due {cls}">{p.fmt(e["date"])}</span>'
        secs.append('<section class="pol-sec"><div class="pol-sechead"><h2>Dates to watch '
                    f'<span>{len(ahead)}</span></h2><p>Hearings, votes and dates when something '
                    'starts or lapses</p></div>'
                    + "".join(date_row(e, when_(e)) for e in ahead) + '</section>')
    if nodate:
        secs.append('<section class="pol-sec"><div class="pol-sechead"><h2>Open, with no '
                    'confirmed deadline</h2></div>'
                    + "".join(_request_row(site, p, r, '<span class="pol-due none">No date</span>',
                                           how(r)) for r in nodate) + '</section>')
    if coming:
        secs.append('<section class="pol-sec"><div class="pol-sechead"><h2>Coming</h2>'
                    '<p>Announced, not yet open</p></div>'
                    + "".join(_request_row(site, p, r,
                                           '<span class="pol-due none">Not open yet</span>',
                                           f'<p>{escape(r["summary"])}</p>') for r in coming)
                    + '</section>')
    if closed:
        def when(r):
            return f'Closed {p.fmt(r["closes"])}' if r.get("closes") else "Closed"

        def result(r):
            if not r.get("outcome"):
                return ""
            link = (f' <a href="{escape(r["outcome_url"], quote=True)}" rel="noopener">Read it ↗</a>'
                    if r.get("outcome_url") else "")
            return f'<p><b>Outcome:</b> {escape(r["outcome"])}{link}</p>'
        secs.append('<section class="pol-sec"><div class="pol-sechead"><h2>Recently closed</h2>'
                    '<p>Watch for the outcome</p></div>'
                    + "".join(_request_row(site, p, r,
                                           f'<span class="pol-due none">{when(r)}</span>',
                                           result(r)) for r in closed) + '</section>')
    if past:
        secs.append('<section class="pol-sec"><div class="pol-sechead"><h2>Just happened</h2>'
                    '<p>Hearings and votes of the last three weeks</p></div>'
                    + "".join(date_row(e, f'<span class="pol-due none">{p.fmt(e["date"])}</span>')
                              for e in past) + '</section>')
    codes = {r["jurisdiction"] for r in live + nodate + coming + closed + ahead + past}
    return f"""{site.nav(POLICY_URL)}

  <header class="pol-head">
    <h1>Open for comment</h1>
    <p>Governments and standards bodies ask the public what they think before they set
    rules. These are the live requests on AI and cybersecurity, soonest deadline first,
    followed by the hearings and votes worth watching. Check the official notice before acting.</p>
    <div class="stamp">Board updated {p.long_date(p.as_of)}</div>
  </header>
  {_tabs(site, POLICY_URL)}
  {_filters(codes)}
  {"".join(secs)}
  <p class="pol-note">As of {p.long_date(p.as_of)}. Deadlines are copied from each official
  page; check there before you rely on one.</p>
  {SCRIPT}

  {site.footer()}"""


def tracker_body(site, p) -> str:
    groups = {}
    for m in p.measures:
        groups.setdefault(m["jurisdiction"], []).append(m)

    def mark(m):
        n = STAGES[m["stage"]][0]
        dots = "".join(f'<i{" class=on" if k < n else ""}></i>' for k in range(3))
        return (f'<span class="pol-stage" title="{escape(STAGES[m["stage"]][1], quote=True)}">'
                f'{dots} {escape(m["stage_text"])}</span>')

    def row(m):
        ident = f' · {escape(m["identifier"])}' if m.get("identifier") else ""
        return (f'<article class="pol-row" id="{escape(m["id"])}" data-j="{m["jurisdiction"]}">'
                f'<div><div class="pol-kicker">{KINDS[m["kind"]]}{ident}</div>'
                f'<h3>{escape(m["title"])}</h3><p>{escape(m["summary"])}</p>'
                f'<div class="pol-links">{_board_links(site, p, m)}</div></div>'
                f'<div class="pol-side">{mark(m)}</div></article>')

    secs = []
    for code, name in JURISDICTIONS.items():
        rows = sorted(groups.get(code, []), key=lambda m: m["changed"], reverse=True)
        if rows:
            secs.append(f'<section class="pol-sec"><div class="pol-sechead"><h2>{escape(name)} '
                        f'<span>{len(rows)}</span></h2></div>{"".join(row(m) for m in rows)}</section>')
    key = "".join(
        f'<span><span class="pol-stage">'
        + "".join(f'<i{" class=on" if k < n else ""}></i>' for k in range(3))
        + f'</span> {escape(label)}</span>'
        for s, (n, label) in STAGES.items() if s != "dropped")
    return f"""{site.nav(POLICY_URL)}

  <header class="pol-head">
    <h1>Policy tracker</h1>
    <p>Where each bill, order, rule, nomination and court case on AI and cybersecurity
    stands. Three stages: proposed, moving, and decided or in force.</p>
    <div class="stamp">Board updated {p.long_date(p.as_of)}</div>
  </header>
  {_tabs(site, TRACKER_URL)}
  {_filters(set(groups))}
  <div class="pol-key">{key}</div>
  {"".join(secs) or '<p class="pol-empty">Nothing tracked yet.</p>'}
  <p class="pol-note">As of {p.long_date(p.as_of)}. Stages are set by hand from the board and
  official sources; check each against its official page before you rely on it.</p>
  {SCRIPT}

  {site.footer()}"""


# ---------------------------------------------------------------------------
# Feed, calendar, data
# ---------------------------------------------------------------------------
def feed_xml(site, p, rfc822) -> str:
    """New requests, one closing-soon reminder each, outcomes, and stage changes.

    Guids are built so that a reader is told once per event: a request when it is
    added, once more when it enters the reminder window, once more when an outcome
    is recorded; a measure once per stage it reaches.
    """
    rows = []   # (pub date, xml)

    def item(title, link, guid, pub, desc):
        rows.append((pub, f"""  <item>
    <title>{escape(title)}</title>
    <link>{escape(link)}</link>
    <guid isPermaLink="false">{escape(guid)}</guid>
    <pubDate>{rfc822(pub)}</pubDate>
    <description>{escape(desc)}</description>
  </item>"""))

    for r in p.requests:
        link = f"{p.site_url}/{POLICY_URL}#{r['id']}"
        place = JURISDICTIONS[r["jurisdiction"]]
        tail = f" (Official page: {r['url']})"
        state = p.state(r)
        if r.get("closes"):
            item(f"[Open for comment] {r['title']} — closes {p.long_date(r['closes'])}",
                 link, f"{r['id']}-added", r["added"],
                 f"{r['body']}, {place}. {r['summary']}" + tail)
            if state == "open" and p.days_left(r) <= REMIND_DAYS:
                remind = (_d(r["closes"]) - timedelta(days=REMIND_DAYS)).isoformat()
                item(f"[Closing soon] {r['title']} — closes {p.long_date(r['closes'])}",
                     link, f"{r['id']}-closing", max(remind, r["added"]),
                     f"{r['body']}, {place}. {r.get('how', '')}" + tail)
        else:
            label = "Coming" if state == "upcoming" else "Open for comment"
            item(f"[{label}] {r['title']}", link, f"{r['id']}-added", r["added"],
                 f"{r['body']}, {place}. {r['summary']}" + tail)
        if r.get("outcome"):
            item(f"[Outcome] {r['title']}", r.get("outcome_url") or link,
                 f"{r['id']}-outcome", r.get("changed") or r["added"], r["outcome"])
    for m in p.measures:
        item(f"[{KINDS[m['kind']]}] {m['title']}: {m['stage_text']}",
             f"{p.site_url}/{TRACKER_URL}#{m['id']}", f"{m['id']}-{m['stage']}-{m['changed']}",
             m["changed"], f"{JURISDICTIONS[m['jurisdiction']]}. {m['summary']}"
             f" (Official page: {m['url']})")
    for e in p.dates:
        link = f"{p.site_url}/{POLICY_URL}#{e['id']}"
        item(f"[{DATE_TYPES[e['type']]}] {e['title']} — {p.long_date(e['date'])}", link,
             f"{e['id']}-added", e["added"],
             f"{e['body']}, {JURISDICTIONS[e['jurisdiction']]}. {e['summary']}"
             f" (Official page: {e['url']})")
        if e.get("outcome"):
            item(f"[What happened] {e['title']}", e.get("outcome_url") or link,
                 f"{e['id']}-outcome", e.get("changed") or e["date"], e["outcome"])
    rows.sort(key=lambda x: x[0], reverse=True)
    return site.rss("Machine Speed — policy",
                    "Requests for comment as they open and close, hearings and votes as they are "
                    "scheduled, and bills, orders, rules and nominations as they move, on AI and "
                    "cybersecurity.",
                    POLICY_FEED, [x for _, x in rows[:FEED_MAX]])


def _ics_text(s: str) -> str:
    return (s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
            .replace("\r", "").replace("\n", "\\n"))


def _fold(line: str) -> str:
    """RFC 5545 line folding at 75 octets."""
    out, cur = [], ""
    for ch in line:
        if len((cur + ch).encode("utf-8")) > 75:
            out.append(cur)
            cur = " " + ch
        else:
            cur += ch
    out.append(cur)
    return "\r\n".join(out)


def ics(p) -> str:
    """One all-day event per dated request (its closing day) and per scheduled date."""
    host = p.site_url.split("//", 1)[-1]
    stamp = p.as_of.replace("-", "") + "T000000Z"
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:-//Machine Speed//Policy deadlines//EN",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
             "X-WR-CALNAME:Machine Speed: policy dates",
             "X-WR-CALDESC:Comment deadlines\\, hearings and votes on AI and cybersecurity"]
    for r in sorted((r for r in p.requests if r.get("closes")), key=lambda r: r["closes"]):
        day = _d(r["closes"])
        desc = " ".join(x for x in (r["summary"], r.get("how", ""), r["url"]) if x)
        lines += ["BEGIN:VEVENT", f"UID:{r['id']}@{host}", f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{day.strftime('%Y%m%d')}",
                  f"DTEND;VALUE=DATE:{(day + timedelta(days=1)).strftime('%Y%m%d')}",
                  f"SUMMARY:{_ics_text('Comments close: ' + r['title'] + ' (' + r['body'] + ')')}",
                  f"DESCRIPTION:{_ics_text(desc)}", f"URL:{r['url']}", "TRANSP:TRANSPARENT",
                  "END:VEVENT"]
    for e in sorted(p.dates, key=lambda e: e["date"]):
        day = _d(e["date"])
        desc = " ".join(x for x in (e["summary"], e.get("time", ""), e.get("watch", ""), e["url"]) if x)
        label = f"{DATE_TYPES[e['type']]}: {e['title']} ({e['body']})"
        lines += ["BEGIN:VEVENT", f"UID:{e['id']}@{host}", f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{day.strftime('%Y%m%d')}",
                  f"DTEND;VALUE=DATE:{(day + timedelta(days=1)).strftime('%Y%m%d')}",
                  f"SUMMARY:{_ics_text(label)}",
                  f"DESCRIPTION:{_ics_text(desc)}", f"URL:{e['url']}", "TRANSP:TRANSPARENT",
                  "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(x) for x in lines) + "\r\n"


def export_json(p) -> str:
    """The records as written, plus the state the build worked out for each request."""
    reqs = []
    for r in p.requests:
        row = dict(r)
        row["state"] = p.state(r)
        if r.get("closes") and row["state"] == "open":
            row["days_left"] = p.days_left(r)
        reqs.append(row)
    return json.dumps({"as_of": p.as_of, "jurisdictions": JURISDICTIONS, "kinds": KINDS,
                       "stages": {k: v[1] for k, v in STAGES.items()},
                       "date_types": DATE_TYPES,
                       "requests": reqs, "measures": p.measures,
                       "dates": [dict(e, state="ahead" if e in p.dates_ahead() else "past")
                                 for e in p.dates]},
                      ensure_ascii=False, indent=1) + "\n"
