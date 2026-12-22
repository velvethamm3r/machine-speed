#!/usr/bin/env python3
"""Merge approved items from a file into data.json.

    python3 tools/add_items.py editorial/proposed/people-2026-12-21.json           # dry run
    python3 tools/add_items.py editorial/proposed/people-2026-12-21.json --write

An item whose id is already on the board is skipped, so running this twice is safe.
New items go in by date, newest first, the way the board is kept. Nothing else in
data.json is touched, and the file keeps its formatting.
"""
import json
import sys

REQUIRED = ("id", "lane", "date", "headline", "core", "confidence", "outlet", "url")


def main(argv):
    write = "--write" in argv
    files = [a for a in argv if not a.startswith("--")]
    if not files:
        print(__doc__)
        return 1
    with open("data.json", encoding="utf-8") as fh:
        raw = fh.read()
    data = json.loads(raw)
    have = {i["id"] for i in data["items"]}
    added = 0
    for path in files:
        with open(path, encoding="utf-8") as fh:
            new = json.load(fh)["items"]
        for it in new:
            missing = [k for k in REQUIRED if not it.get(k)]
            if missing:
                print("  stop: %s is missing %s" % (it.get("id", "?"), ", ".join(missing)))
                return 1
            if it["id"] in have:
                print("  skip (already on the board): %s" % it["id"])
                continue
            at = next((n for n, x in enumerate(data["items"]) if x["date"] <= it["date"]),
                      len(data["items"]))
            data["items"].insert(at, it)
            have.add(it["id"])
            added += 1
            print("  add  %s  %s  %s" % (it["date"], it["lane"], it["id"]))
    if write and added:
        indent = 2 if '\n  "' in raw else (1 if '\n "' in raw else None)
        with open("data.json", "w", encoding="utf-8") as fh:
            fh.write(json.dumps(data, ensure_ascii=False, indent=indent)
                     + ("\n" if raw.endswith("\n") else ""))
    print("%d item(s) %s." % (added, "added" if write else "would be added. Add --write to change data.json"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
