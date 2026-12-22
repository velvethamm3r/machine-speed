#!/usr/bin/env python3
"""Convert British spellings to American in the board's own prose.

    python3 tools/americanize.py                 # dry run: prints a report, changes nothing
    python3 tools/americanize.py --write         # rewrites the files in place
    python3 tools/americanize.py --csv out.csv   # also saves the report as a spreadsheet
    python3 tools/americanize.py FILE.json ...   # choose the files (default: data.json, topics.json)

What it leaves alone, on purpose:
  * anything inside quotation marks, because a quote is reproduced as written;
  * proper names, such as "National Cyber Security Centre" or "Ministry of Defence"
    (any capitalized word that is not the first word of a sentence);
  * ids, slugs, URLs and outlet names;
  * words where American usage keeps the same spelling (advertise, exercise, dialogue).

Everything it skips for the first two reasons is listed in the report, so an editor can
check the judgement calls. It only reads and writes JSON files and keeps their formatting
(two-space indent, non-ASCII characters kept as they are).
"""
import csv
import json
import re
import sys

import glob

# Everything a reader sees. A direct quote, and the published title of a source
# document, stay as the source wrote them; so do organizations' own names.
DEFAULT_FILES = (["data.json", "topics.json", "editorial/trackers.json", "editorial/policy.json",
                  "editorial/alerts.json", "entities.json"]
                 + sorted(glob.glob("editorial/editions/*.json")))
# Published titles of official documents: kept exactly as the issuing body wrote them.
SOURCE_TITLE_FILES = ("editorial/policy.json",)
SKIP_KEYS = {"id", "url", "slug", "outlet", "item", "href", "source_url", "guid"}

IZE_STEMS = (
    "organ|recogn|real|priorit|author|summar|standard|special|character|weapon|custom|"
    "central|final|formal|capital|incentiv|initial|memor|mobil|monet|normal|optim|"
    "synchron|subsid|modern|emphas|critic|apolog|general|personal|legal|neutral|stabil|"
    "digit|penal|polar|popular|public|scrutin|util|visual|minim|maxim|categor|harmon|"
    "familiar|national|privat|radical|victim|item|anonym|token|operational|"
    "institutional|criminal|hospital|jeopard|monopol|sympath|theor|sensit|commercial|"
    "local|global|external|internal|material|rational|social|vandal|tantal|serial|"
    "virtual|contextual|conceptual|professional|regional|marginal|natural|liberal|"
    "equal|actual|crystall|parallel|colon|patron|antagon|agon|econom|amort|sanit|"
    "secur|militar|polit|burglar|pressur|comput|random|maxim|atom|item|system|"
    "alphabet|magnet|hypothes|synthes|paraly|catal"
)
OUR_STEMS = "behavi|fav|hon|rum|neighb|lab|col|harb|arm|hum|endeav|flav|sav|vig|rig|od|tum|vap"

RULES = [
    # organise, organised, organisation, reorganising ...
    (re.compile(r"\b(\w*(?:%s))is(e|ed|es|ing|ation|ations|ational|er|ers|able)\b" % IZE_STEMS, re.I),
     lambda m: m.group(1) + _case("iz", m.group(0)) + m.group(2)),
    # analyse, analysed, analysing (not "analyses", which is also the plural of analysis)
    (re.compile(r"\b(\w*(?:anal|paral|catal))ys(e|ed|ing|er|ers)\b", re.I),
     lambda m: m.group(1) + _case("yz", m.group(0)) + m.group(2)),
    # behaviour, favourite, honoured, neighbours ...
    (re.compile(r"\b(\w*(?:%s))our(s|ed|ing|able|ably|ite|ites|ful|less|hood|hoods|ist|ists|al|ally)?\b" % OUR_STEMS, re.I),
     lambda m: m.group(1) + _case("or", m.group(0)) + (m.group(2) or "")),
    (re.compile(r"\b(cent|met|lit|theat|fib|calib|sab|lust|somb|meag)re(s|d)?\b", re.I),
     lambda m: m.group(1) + _case("er", m.group(0)) + ({"d": "ed"}.get((m.group(2) or "").lower(), m.group(2) or ""))),
    (re.compile(r"\b(def|off|pret)ence(s|less)?\b", re.I),
     lambda m: m.group(1) + _case("ense", m.group(0)) + (m.group(2) or "")),
    (re.compile(r"\blicence(s|d)?\b", re.I),
     lambda m: m.group(0)[:3] + _case("ense", m.group(0)) + (m.group(1) or "")),
    (re.compile(r"\bprogramme(s)?\b", re.I),
     lambda m: m.group(0)[:7] + (m.group(1) or "")),
    (re.compile(r"\b(catal|anal)ogue(s|d)?\b", re.I),
     lambda m: m.group(1) + _case("og", m.group(0)) + ({"d": "ed"}.get((m.group(2) or "").lower(), m.group(2) or ""))),
    (re.compile(r"\b(judg|acknowledg|abridg)ement(s)?\b", re.I),
     lambda m: m.group(1) + _case("ment", m.group(0)) + (m.group(2) or "")),
    # cancelled, modelling, labelled, signalled, travelled, empanelled ...
    (re.compile(r"\b(\w*(?:cance|mode|labe|signa|trave|counse|leve|fue|channe|tunne|pane|funne|"
                r"tota|dia|equa|initia|riva|spira|jewe|marsha|quarre|shove|penci))ll(ed|ing|er|ers)\b", re.I),
     lambda m: m.group(1) + _case("l", m.group(0)) + m.group(2)),
    (re.compile(r"\b(to|after|back|for|up|down|in|out|on)wards\b", re.I),
     lambda m: m.group(0)[:-1]),
    (re.compile(r"\bamongst\b", re.I), lambda m: m.group(0)[:5]),
    (re.compile(r"\bwhilst\b", re.I), lambda m: _case("while", m.group(0), whole=True)),
    (re.compile(r"\bgrey(s|ed|ing|er|est)?\b", re.I),
     lambda m: m.group(0)[:2] + _case("a", m.group(0)) + m.group(0)[3:]),
    (re.compile(r"\b(a)geing\b", re.I), lambda m: m.group(1) + m.group(0)[3:]),
    (re.compile(r"\b(fulfil|enrol|instal)(s|ment|ments)?\b", re.I),
     lambda m: m.group(1) + _case("l", m.group(0)) + (m.group(2) or "")),
    (re.compile(r"\b(lear|bur|spel|dream|lea)nt\b", re.I),
     lambda m: {"lear": "learned", "bur": "burned", "spel": "spelled", "dream": "dreamed", "lea": "leaned"}[m.group(1).lower()]
     if m.group(0).islower() else m.group(0)),
    (re.compile(r"\b(sceptic)(s|al|ally|ism)?\b", re.I),
     lambda m: m.group(0)[0] + _case("k", m.group(0)) + m.group(0)[2:]),
    (re.compile(r"\bcyber security\b"), lambda m: "cybersecurity"),
]

# Words the patterns above would catch that American English spells the same way.
KEEP = {"glamour", "contour", "contours", "velour", "detour"}

QUOTED = re.compile(r"“[^”]*”|\"[^\"]*\"|‘[^’]{12,}’")
CAP = re.compile(r"^[A-Z][\w’'-]*$")


def _case(repl, original, whole=False):
    if original.isupper() and len(original) > 1:
        return repl.upper()
    if whole and original[:1].isupper():
        return repl.capitalize()
    return repl


def _is_proper(text, start, end):
    """A capitalized word in mid-sentence reads as part of a name."""
    word = text[start:end]
    if not word[:1].isupper():
        return False
    before = text[:start].rstrip()
    after = text[end:].lstrip()
    prev_word = re.search(r"([\w’'-]+)$", before)
    next_word = re.match(r"([\w’'-]+)", after) if text[end:end + 1] == " " else None
    at_start = (not before) or before[-1] in ".!?:;—–·|"
    prev_cap = bool(prev_word and CAP.match(prev_word.group(1)) and text[start - 1:start] == " ")
    next_cap = bool(next_word and CAP.match(next_word.group(1)))
    if at_start:
        return next_cap and word.lower() in {"centre", "centres", "defence", "programme", "organisation"}
    return True  # a capital in mid-sentence is a name: Labour, the Centre, Spectre


def convert(text, report, where):
    """Return the converted text; append (where, old, new, context, action) rows to report."""
    spans = [(m.start(), m.end()) for m in QUOTED.finditer(text)]

    def in_quote(pos):
        return any(a <= pos < b for a, b in spans)

    out = text
    for pattern, fn in RULES:
        pieces, last = [], 0
        for m in pattern.finditer(out):
            old = m.group(0)
            if old.lower() in KEEP:
                continue
            new = fn(m)
            if new == old:
                continue
            ctx = out[max(0, m.start() - 50):m.end() + 40].replace("\n", " ")
            # Quote spans were found on the original text; lengths barely move, so re-find them.
            q = any(a <= m.start() < b for a, b in ((x.start(), x.end()) for x in QUOTED.finditer(out)))
            if q:
                report.append((where, old, new, ctx, "left: inside a quote"))
                continue
            if _is_proper(out, m.start(), m.end()):
                report.append((where, old, new, ctx, "left: looks like a name"))
                continue
            report.append((where, old, new, ctx, "changed"))
            pieces.append(out[last:m.start()])
            pieces.append(new)
            last = m.end()
        pieces.append(out[last:])
        out = "".join(pieces)
    return out


def walk(node, report, path, key=None):
    if isinstance(node, str):
        if key in SKIP_KEYS or node.startswith(("http://", "https://")) or " " not in node:
            return node
        if key == "title" and path.startswith(SOURCE_TITLE_FILES):
            scratch = []
            convert(node, scratch, path)
            report.extend(tuple(r[:4]) + ("left: source's own title",) for r in scratch)
            return node
        return convert(node, report, path)
    if isinstance(node, list):
        return [walk(v, report, _label(path, v, i), key) for i, v in enumerate(node)]
    if isinstance(node, dict):
        return {k: walk(v, report, path + "." + k if path else k, k) for k, v in node.items()}
    return node


def _label(path, value, i):
    if isinstance(value, dict):
        for k in ("id", "slug", "thread", "title", "name"):
            if isinstance(value.get(k), str):
                return "%s[%s]" % (path, value[k][:60])
    return "%s[%d]" % (path, i)


def main(argv):
    write = "--write" in argv
    csv_path = None
    if "--csv" in argv:
        csv_path = argv[argv.index("--csv") + 1]
    files = [a for a in argv if not a.startswith("--") and a != csv_path] or DEFAULT_FILES
    report = []
    for path in files:
        with open(path, encoding="utf-8") as fh:
            raw = fh.read()
        data = json.loads(raw)
        before = len(report)
        new = walk(data, report, path)
        changed = sum(1 for r in report[before:] if r[4] == "changed")
        if write and changed:
            indent = 2 if "\n  \"" in raw else (1 if "\n \"" in raw else None)
            text = json.dumps(new, ensure_ascii=False, indent=indent,
                              separators=None if indent else (",", ":"))
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text + ("\n" if raw.endswith("\n") else ""))
        print("%s: %d changed, %d left alone%s" % (
            path, changed, len(report) - before - changed, " (written)" if write and changed else ""))
    if csv_path:
        with open(csv_path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["where", "was", "becomes", "context", "action"])
            w.writerows(report)
    else:
        for r in report:
            if r[4] != "changed":
                print("  %-26s %s -> %s | %s" % (r[4], r[1], r[2], r[3]))
    if not write:
        print("Dry run. Add --write to change the files.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
