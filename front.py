"""The redesigned front page and the "Start here" reader pages.

The front page presents the intelligence question first, including a static
report-count snapshot alongside the interactive Gap Map. The record and the
reader pages still come from the existing board data. Four reader pages sit behind a "Start here"
menu in the header, which reads "I am: ..." on those pages. Nothing is stored
about the reader: the menu is a set of links, and the label comes from the page.

Everything on these pages is drawn from data the board already has: the week's
picks and key items, the editor's alerts, the topics and their Watchlist status,
the policy layer, and the lanes. No text is written here that would need the
editor's approval beyond short labels.

Turn it off with FRONT_PAGE = False in build.py; the previous front page returns
and the reader pages and the menu are not written.
"""
from datetime import date, timedelta
from html import escape

import layers as lay_mod
import policy as pol_mod

READER_URL = "for/"
WEEK_ITEMS = 3            # "This week in three"
ALERTS = 3                # alert cards beside it
READER_ITEMS = 10         # items on a reader page
PEOPLE_ITEMS = 3          # People items on the front page

# slug, menu name, the "I am" label, one line under the name, and how the page
# chooses its items. `pick` is (kind, values): a lane list, a topic list, or
# the confidence labels that count as established.
READERS = [
    {"slug": "at-home", "name": "At home", "iam": "at home",
     "say": "Scams, kids, the devices in your house, and your town.",
     "head": "What this means at home",
     "sub": "Where AI and cybersecurity land on a household: scams aimed at families, children's "
            "safety, the devices in your house, and what your town is being asked to decide.",
     "pick": ("lanes", ("ppl",)), "list": "Latest from the People lane"},
    {"slug": "public-service", "name": "Public service", "iam": "in public service",
     "say": "Schools, hospitals, utilities and local government.",
     "head": "What could hit your services",
     "sub": "For the people who run schools, hospitals, utilities and local government: attacks on "
            "essential services, the rules being written, and the dates to plan around.",
     "pick": ("topics", ("critical-infrastructure",)), "list": "Latest on essential services"},
    {"slug": "boards", "name": "Boards and legal", "iam": "on a board or in legal",
     "say": "Liability, deadlines, insurance and money.",
     "head": "Liability, deadlines and money",
     "sub": "For directors, counsel and risk officers: who is being held to account, what insurers "
            "and investors are doing, and which rules are moving.",
     "pick": ("lanes", ("pol", "mkt")), "list": "Latest from Policy and Markets"},
    {"slug": "press", "name": "Reporters and researchers", "iam": "a reporter or researcher",
     "say": "Sources, data, method and corrections.",
     "head": "Sources, data and method",
     "sub": "For people who need to check the work: every item links to its source, the full "
            "record can be downloaded, and corrections are logged in the open.",
     "pick": ("conf", ("confirmed", "on-record")), "list": "Latest confirmed or on the record"},
]
BY_SLUG = {r["slug"]: r for r in READERS}


def reader_path(slug: str) -> str:
    return f"{READER_URL}{slug}/"


def head(asset_prefix: str, version: str = "", font_url: str = "") -> str:
    fonts = (f'<link rel="stylesheet" href="{font_url}">\n' if font_url else "")
    return f'{fonts}<link rel="stylesheet" href="{asset_prefix}front.css{version}">\n'


# ---------------------------------------------------------------------------
# The menu
# ---------------------------------------------------------------------------

def menu(site, active: str) -> str:
    """The Start here menu. On a reader page it reads "I am: ..." and marks the page."""
    here = next((r for r in READERS if reader_path(r["slug"]) == active), None)
    label = f'I am: {escape(here["iam"])}' if here else "Start here"
    rows = []
    for r in READERS:
        cur = here is r
        rows.append(
            f'<a href="{site.prefix}{reader_path(r["slug"])}"{" aria-current=page" if cur else ""}>'
            f'<span><b>{escape(r["name"])}</b><small>{escape(r["say"])}</small></span>'
            f'{"<i>You are here</i>" if cur else ""}</a>')
    return (f'<details class="startdd{" on" if here else ""}"><summary>{label}</summary>'
            f'<div class="startmenu" role="group" aria-label="Start here: choose who you are">'
            f'{"".join(rows)}</div></details>')


# ---------------------------------------------------------------------------
# Small pieces
# ---------------------------------------------------------------------------

def _lane(site, lanes, it) -> str:
    v = lanes[it["lane"]]
    return f'<span class="lanepill {v["pill"]}">{v["name"]}</span>'


def _board(site, lanes, it) -> str:
    return f'{site.prefix}{lanes[it["lane"]]["page"]}#{escape(it["id"])}'


def _conf(conf, it) -> str:
    c = it["confidence"]
    return f'<span class="conf c-{c}">{escape(conf.get(c, c))}</span>'


def _src(it) -> str:
    return (f'<a class="fx-src" href="{escape(it["url"], quote=True)}" target="_blank" '
            f'rel="noopener">{escape(it["outlet"])} ↗</a>')


def _item(site, lanes, conf, fmt, it, why: str = "", flag: str = "") -> str:
    why_html = f'<p class="fx-why">{escape(why)}</p>' if why else ""
    return (f'<article class="fx-item"><div class="fx-meta">{_lane(site, lanes, it)}'
            f'<time datetime="{it["date"]}">{fmt(it["date"])}</time>{flag}</div>'
            f'<h3><a href="{_board(site, lanes, it)}">{escape(it["headline"])}</a></h3>{why_html}'
            f'<div class="fx-meta">{_conf(conf, it)}{_src(it)}</div></article>')


def _level(L, t):
    """(level 0-4, label): the editor's reading if she set one, else the board's own count."""
    r = t.get("reading") or {}
    if isinstance(r.get("level"), int) and 0 <= r["level"] <= 4:
        return r["level"], lay_mod.SCALE[r["level"]][0]
    p, a = lay_mod.pace_count(L, t)
    lv = 0 if p == 0 else 4 if a == 0 else 1 if p <= a else 2 if p <= 2 * a else 3
    return lv, lay_mod.SCALE[lv][0]


# ---------------------------------------------------------------------------
# Front page sections
# ---------------------------------------------------------------------------

def _gap_snapshot(site, L, fmt) -> str:
    """Report counts, not the Gap Map's case-matching or weighted pace scores."""
    gap = next((p for p in site.so_what if "gap-map" in p["url"]), None)
    if not gap or not L.topics:
        return ""
    rows = [(t, *lay_mod.pace_count(L, t)) for t in L.topics]
    rows.sort(key=lambda r: (r[1] - r[2], r[1]), reverse=True)
    # Titles and counts remain visible without JavaScript and at all widths.
    maximum = max([max(p, a) for _, p, a in rows] + [1])
    more = sum(p > a for _, p, a in rows)
    bars = "".join(
        f'<li class="fx-gaprow"><span class="fx-gapname">{escape(t["name"])}</span>'
        f'<span class="fx-bars" aria-hidden="true">'
        f'<i class="problem" style="width:{p / maximum * 100:.2f}%"></i>'
        f'<i class="response" style="width:{a / maximum * 100:.2f}%"></i></span>'
        f'<span class="fx-pair"><b class="problem-value" aria-hidden="true">{p}</b>'
        f'<span aria-hidden="true"> / </span><b class="response-value" aria-hidden="true">{a}</b>'
        f'<span class="fx-sr">{p} problem reports; {a} response reports</span></span></li>'
        for t, p, a in rows)
    return f"""<aside class="fx-snapshot" aria-labelledby="gap-snapshot-title">
      <div class="fx-snapshot-head"><span class="fx-eyebrow">The Gap Map</span>
        <span class="fx-snapshot-date">Four weeks · {fmt(L.run.isoformat())}</span></div>
      <h2 id="gap-snapshot-title">Is defense keeping pace?</h2>
      <div class="fx-snapshot-kpi"><strong>{more}<span> / {len(rows)}</span></strong>
        <span>topics with more problem reports than responses</span></div>
      <div class="fx-legend"><span><i class="problem"></i> Problems</span><span><i class="response"></i> Responses</span></div>
      <ul class="fx-gaprows" aria-label="Reported problems and responses by topic">{bars}</ul>
      <p class="fx-method">Counts of capability and attack items versus policy, defense and market items by topic. Not resolved cases or the Gap Map's weighted pace scores.</p>
      <a class="fx-snapshot-link" href="{site.prefix}{gap['url']}">Explore the interactive Gap Map <span aria-hidden="true">↗</span></a>
    </aside>"""


def _hero(site, L, fmt, name: str, description: str, substack: str, sub_label: str) -> str:
    snapshot = _gap_snapshot(site, L, fmt)
    return f"""<section class="fx-hero{' has-snapshot' if snapshot else ''}" aria-labelledby="home-title">
      <div class="fx-intro">
        <p class="fx-eyebrow"><span class="fx-source-dot"></span> Source-verified intelligence</p>
        <h1 id="home-title">AI is moving at machine speed. Can defense keep up?</h1>
        <p class="fx-lede">{escape(description)}</p>
        <div class="fx-cta"><a class="fx-btn" href="#latest-intelligence">Read the latest intelligence <span aria-hidden="true">↓</span></a>
          <a class="fx-btn ghost" href="{site.prefix}{lay_mod.SEARCH_URL}">Search the board</a></div>
        <div class="fx-trust"><span><strong>{len(site.d["items"]):,}</strong> source-linked items</span>
          <span><strong>{len(L.topics)}</strong> topics tracked</span>
          <a href="{site.prefix}methodology/">How we source ↗</a></div>
        <p class="fx-updated">Last updated <time datetime="{escape(site.as_of, quote=True)}">{escape(site.d.get("updatedDisplay", ""))}</time></p>
      </div>
      {snapshot}
    </section>"""


def _audiences(site) -> str:
    doors = "".join(
        f'<a class="fx-door" href="{site.prefix}{reader_path(r["slug"])}"><b>{escape(r["name"])} <span aria-hidden="true">↗</span></b>'
        f'<span>{escape(r["say"])}</span></a>' for r in READERS)
    return f"""<section class="fx-section fx-audience" aria-labelledby="audience-title">
      <div class="fx-sech"><h2 id="audience-title">Intelligence for you</h2></div>
      <div class="fx-doors">{doors}</div>
    </section>"""


def _week(site, L, wk, lanes, conf, fmt) -> str:
    w = L.this_week
    picked = L.picks.get(w["monday"])
    rows, source = [], ""
    if picked and picked.get("picks"):
        for p in picked["picks"][:WEEK_ITEMS]:
            it = L.by_id.get(p["item"])
            if it:
                rows.append(_item(site, lanes, conf, fmt, it, why=p.get("why", "")))
        source = "The editor's picks"
    if not rows:
        keys = [i for i in w["items"] if i.get("key")] or w["items"]
        rows = [_item(site, lanes, conf, fmt, it) for it in keys[:WEEK_ITEMS]]
        source = "Key items, newest first"
    note = (f'<p class="fx-note">{escape(picked["note"])}</p>'
            if picked and picked.get("note") else "")
    alerts = []
    for a in (wk.alerts if wk else [])[:ALERTS]:
        it = a["it"]
        kind = "Impact" if a["type"] == "impact" else "Novel"
        alerts.append(
            f'<article class="fx-alert"><div class="fx-meta"><span class="fx-tag t-{a["type"]}">{kind}</span>'
            f'{_lane(site, lanes, it)}<time datetime="{it["date"]}">{fmt(it["date"])}</time></div>'
            f'<h3><a href="{_board(site, lanes, it)}">{escape(a["why"])}</a></h3>'
            f'<div class="fx-meta">{_conf(conf, it)}{_src(it)}</div></article>')
    side = (f'<aside class="fx-editor"><div class="fx-sech"><h2>Flagged by the editor</h2></div>'
            f'<p class="fx-sub">A real-world effect, or a first of its kind. The newest {len(alerts)}.</p>'
            f'{"".join(alerts)}</aside>') if alerts else ""
    return f"""<section class="fx-bento{"" if side else " one"}" id="latest-intelligence" aria-label="Latest intelligence">
    <div class="fx-news"><div class="fx-sech"><h2>Latest intelligence</h2>
      <a href="{site.prefix}{w["path"][:-len("index.html")]}">All {len(w["items"])} items →</a></div>
      <p class="fx-sub">{escape(w["label"])} · {source}</p>{note}{"".join(rows)}</div>
    {side}
  </section>"""


def _deeper(site, L, pol, briefs_url: str) -> str:
    feats = []
    for pg in site.so_what:
        if "gap-map" in pg["url"]:
            continue
        feats.append(
            f'<a class="fx-feature" href="{site.prefix}{pg["url"]}">'
            f'<div class="fx-feature-copy"><span class="fx-eyebrow">{escape(pg["kicker"].split(" · ")[0])}</span>'
            f'<h3>{escape(pg["title"])}</h3><p>{escape(pg["blurb"])}</p>'
            f'<span class="fx-go">Read the analysis →</span></div></a>')

    def tile(href, eye, title, say, n=None, unit=""):
        num = f'<div class="fx-num">{n}<small>{unit}</small></div>' if n is not None else ""
        return (f'<a class="fx-card fx-res small" href="{href}"><span class="fx-eyebrow">{eye}</span>'
                f'{num}<h3>{title}</h3><p class="fx-sub">{say}</p></a>')

    tiles = []
    if site.briefs:
        tiles.append(tile(site.prefix + briefs_url, "Briefs", "One case, start to finish",
                          "Long reads that follow a single event from first report to aftermath.",
                          len(site.briefs), "briefs"))
    if pol and pol_mod.POLICY_URL:
        live = pol.in_state("open")
        nxt = live[0] if live else None
        say = (f'Next recorded deadline: {escape(nxt["body"])}, {pol.fmt(nxt["closes"])}.' if nxt
               else "No open deadlines at the last board update.")
        tiles.append(tile(site.prefix + pol_mod.POLICY_URL, "Have your say", "Open for comment",
                          say, len(live), "open at update"))
        tiles.append(tile(site.prefix + pol_mod.TRACKER_URL, "Policy", "Policy tracker",
                          "Bills, orders, nominations and court cases, by stage.",
                          len(pol.measures), "tracked"))
    threads = len(site.d.get("watchlist", []))
    tiles.append(tile(site.prefix + lay_mod.TOPICS_URL, "Watchlist", "Threads still moving",
                      "Stories that are not finished, and where each one stands.", threads, "threads"))
    return f"""<section class="fx-section"><div class="fx-sech"><h2>Research &amp; analysis</h2></div>
    <div class="fx-feat">{"".join(feats)}</div>
    <div class="fx-tiles">{"".join(tiles)}</div></section>"""


def _people(site, lanes, conf, fmt) -> str:
    if "ppl" not in lanes:
        return ""
    its = site.lane_items("ppl")[:PEOPLE_ITEMS]
    if not its:
        return ""
    rows = "".join(_item(site, lanes, conf, fmt, it) for it in its)
    return (f'<section class="fx-card"><div class="fx-sech"><h2>At home and in town</h2>'
            f'<a href="{site.prefix}{lanes["ppl"]["page"]}">The People lane →</a></div>'
            f'<div class="fx-three">{rows}</div></section>')


def _dates(site, pol) -> str:
    if not pol:
        return ""
    rows = []
    for r in pol.in_state("open")[:3]:
        rows.append((r["closes"], "Comments close", r["title"], r["body"],
                     f'{site.prefix}{pol_mod.POLICY_URL}#{escape(r["id"])}'))
    for e in pol.dates_ahead()[:3]:
        rows.append((e["date"], pol_mod.DATE_TYPES[e["type"]], e["title"], e["body"],
                     f'{site.prefix}{pol_mod.POLICY_URL}#{escape(e["id"])}'))
    rows.sort(key=lambda r: r[0])
    if not rows:
        return ""
    lis = "".join(
        f'<a class="fx-date" href="{href}" data-fx-date="{escape(d, quote=True)}"><b><time datetime="{escape(d, quote=True)}">{pol.fmt(d)}</time></b><span><small>{escape(kind)} · {escape(body)}</small>'
        f'{escape(title)}<small class="fx-date-passed" hidden>Recorded date passed · confirm status</small></span></a>' for d, kind, title, body, href in rows[:4])
    return (f'<section class="fx-card"><div class="fx-sech"><h2>Dates and deadlines</h2>'
            f'<a href="{site.prefix}{pol_mod.POLICY_URL}">Policy &amp; deadlines →</a></div>'
            f'<p class="fx-sub fx-asof">Status at the last board update · {pol.fmt(pol.as_of)}. Check the linked notice for the current deadline.</p>'
            f'<div class="fx-dates">{lis}</div></section>')


def _stories(site, L) -> str:
    cards = []
    for t in L.topics:
        lv, label = _level(L, t)
        p, a = lay_mod.pace_count(L, t)
        latest = t["watch"][0] if t["watch"] else None
        status = (f'<p class="fx-sub"><b>{escape(latest["thread"])}.</b> '
                  f'{escape(lay_mod._clip(latest["status"], 200))}</p>') if latest else ""
        dots = "".join(f'<i class="{"on" if n < lv else ""}"></i>' for n in range(4))
        cards.append(
            f'<a class="fx-card fx-story" href="{site.prefix}topic/{t["id"]}/">'
            f'<div class="fx-meta"><span class="fx-level l{lv}"><span class="fx-dots">{dots}</span>{escape(label)}</span>'
            f'<span>{len(t["items"])} items</span></div><h3>{escape(t["name"])}</h3>'
            f'<p class="fx-sub">{escape(t["definition"])}</p>{status}'
            f'<p class="fx-count">Four weeks: {p} problem reports · {a} response reports</p></a>')
    return (f'<section><div class="fx-sech"><h2>The stories we follow</h2>'
            f'<a href="{site.prefix}{lay_mod.TOPICS_URL}">The Watchlist →</a></div>'
            f'<p class="fx-sub fx-asof">Topic ratings use the editor’s assessment when available; the report counts are not a measure of resolved cases.</p>'
            f'<div class="fx-grid3">{"".join(cards)}</div></section>')


def _weeks(site, L, archive_url: str) -> str:
    cards = "".join(lay_mod.week_card(site, L, x) for x in L.weeks[:lay_mod.FRONT_WEEK_CARDS])
    return (f'<section class="block"><h2 class="blockhead rw">Recent weeks '
            f'<a href="{site.prefix}{archive_url}">All {len(L.weeks)} weeks in the Archive &#8594;</a></h2>'
            f'<div class="wgrid front">{cards}</div></section>')


def home_body(site, L, wk, pol, lanes, conf, fmt, *, name, description, substack,
              sub_label, briefs_url, archive_url) -> str:
    if not L.this_week:
        return f'{site.nav("index.html", lanes=False)}<p class="lede">Nothing on the board yet.</p>{site.footer()}'
    return f"""<a class="fx-skip" href="#main-content">Skip to content</a>{site.nav("index.html", lanes=False)}

  <main class="fx fx-home" id="main-content">
  {_hero(site, L, fmt, name, description, substack, sub_label)}
  {_week(site, L, wk, lanes, conf, fmt)}
  {_deeper(site, L, pol, briefs_url)}
  {_audiences(site)}
  {_dates(site, pol)}
  {_stories(site, L)}
  {_people(site, lanes, conf, fmt)}
  {_weeks(site, L, archive_url)}
  {site.subscribe_block(compact=True)}
  </main>

  {site.footer()}"""


# ---------------------------------------------------------------------------
# Reader pages
# ---------------------------------------------------------------------------

def _reader_items(site, r):
    kind, vals = r["pick"]
    items = sorted(site.d["items"], key=lambda i: i["date"], reverse=True)
    if kind == "lanes":
        return [i for i in items if i["lane"] in vals]
    if kind == "topics":
        return [i for i in items if set(i.get("topics", [])) & set(vals)]
    return [i for i in items if i["confidence"] in vals]


def _tools(site, r, lanes, pol, urls) -> list:
    """(href, title, one line) for the links a reader of this page will want."""
    P = site.prefix
    out = []
    pol_on = bool(pol and pol_mod.POLICY_URL)
    if r["slug"] == "at-home":
        if "ppl" in lanes:
            out.append((P + lanes["ppl"]["page"], "The People lane", "Every item written for households and towns."))
        if pol_on:
            out.append((P + pol_mod.POLICY_URL, "Open for comment", "Where the public is being asked what it thinks."))
        out.append((P + lay_mod.TOPICS_URL, "The Watchlist", "The six stories the board follows."))
    elif r["slug"] == "public-service":
        out.append((P + "topic/critical-infrastructure/", "Critical infrastructure", "The whole story, week by week."))
        for pg in site.so_what:
            out.append((P + pg["url"], pg["title"], pg["kicker"]))
        if pol_on:
            out.append((P + pol_mod.POLICY_URL, "Open for comment", "Deadlines, hearings and votes."))
    elif r["slug"] == "boards":
        if pol_on:
            out.append((P + pol_mod.TRACKER_URL, "Policy tracker", "Bills, orders, nominations and court cases."))
            out.append((P + pol_mod.POLICY_URL, "Open for comment", "Consultations with a closing date."))
        out.append((P + lanes["mkt"]["page"], "The Markets lane", "Insurance, liability and capital."))
        for pg in site.so_what:
            if "gap-map" in pg["url"]:
                out.append((P + pg["url"], pg["title"], pg["kicker"]))
    else:
        out.append((P + urls["search"], "Search the board", "Every item, by keyword."))
        for key, title, say in (("data", "Download the data", "The full record as CSV and JSON."),
                                ("method", "Methodology", "How items are sourced and labeled."),
                                ("corrections", "Corrections", "What was changed, and when."),
                                ("entities", "Entities", "Every organization and system on the board.")):
            if urls.get(key):
                out.append((P + urls[key], title, say))
        out.append((P + "feed.xml", "RSS", "Every new item, as a feed."))
    return out


def reader_body(site, L, pol, lanes, conf, fmt, slug: str, urls: dict) -> str:
    r = BY_SLUG[slug]
    path = reader_path(slug)
    pills = "".join(
        f'<a class="fx-pill{" on" if x is r else ""}" href="{site.prefix}{reader_path(x["slug"])}"'
        f'{" aria-current=page" if x is r else ""}>{escape(x["name"])}</a>' for x in READERS)
    items = _reader_items(site, r)
    if items:
        rows = "".join(_item(site, lanes, conf, fmt, it) for it in items[:READER_ITEMS])
        more = (f'<p class="fx-sub" style="padding-top:14px">Showing the newest {min(len(items), READER_ITEMS)} '
                f'of {len(items)}.</p>') if len(items) > READER_ITEMS else ""
        listing = f'{rows}{more}'
    else:
        listing = ('<p class="fx-sub">Nothing here yet. This part of the board is new, and an item is '
                   'only added once it has been checked against its source.</p>')
    tools = "".join(f'<a class="fx-tool" href="{h}"><b>{escape(t)}</b><span>{escape(s)}</span></a>'
                    for h, t, s in _tools(site, r, lanes, pol, urls))
    dates = _dates(site, pol) if slug in ("public-service", "boards", "at-home") else ""
    return f"""{site.nav(path, lanes=False)}

  <div class="fx">
  <header class="fx-pagehead">
    <p class="fx-crumb"><a href="{site.home}">Home</a> / Start here / <b>{escape(r["name"])}</b></p>
    <h1>{escape(r["head"])}</h1>
    <p class="fx-lede">{escape(r["sub"])}</p>
    <div class="fx-pills" role="group" aria-label="Switch reader page">{pills}</div>
  </header>
  <section class="fx-split">
    <div class="fx-card"><div class="fx-sech"><h2>{escape(r["list"])}</h2></div>{listing}</div>
    <aside><div class="fx-card"><div class="fx-sech"><h2>Where to look</h2></div>
      <div class="fx-tools">{tools}</div></div></aside>
  </section>
  {dates}
  </div>

  {site.subscribe_block(compact=True)}

  {site.footer()}"""
