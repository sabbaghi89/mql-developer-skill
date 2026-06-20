#!/usr/bin/env python3
"""Search the bundled MQL4/MQL5 docs (consolidated) and return matching pages.

Usage:
    python3 scripts/search_docs.py <mql4|mql5> "<query>" [--limit N] [--show]

Examples:
    python3 scripts/search_docs.py mql5 "OrderSend trade request"
    python3 scripts/search_docs.py mql4 iMA --show          # print full top page
    python3 scripts/search_docs.py mql5 "position close" --limit 5

All docs live in one file per language (references/<lang>_docs.md). This script
finds the right page and, with --show, prints just that page's text.
"""
import os, re, sys, argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DELIM = "<<<<<PAGE id="

def paths(lang):
    base = os.path.join(ROOT, "references", f"{lang}_docs")
    return base + ".md", base + "_index.tsv"

def load_index(lang):
    _, idx = paths(lang)
    rows = []
    with open(idx, encoding="utf-8") as fh:
        for line in fh:
            p = line.rstrip("\n").split("\t")
            if len(p) == 3:
                rows.append((p[0], p[1], int(p[2])))  # id, title, offset
    return rows

def extract_page(lang, offset):
    docfile, _ = paths(lang)
    with open(docfile, encoding="utf-8") as fh:
        fh.seek(offset)
        first = fh.readline()  # the delimiter line
        buf = [first]
        for line in fh:
            if line.startswith(DELIM):
                break
            buf.append(line)
    return "".join(buf).strip()

def body_at(lang, offset):
    return extract_page(lang, offset).lower()

def score(query, title, lang, offset, cache):
    q = query.lower().strip()
    terms = [t for t in re.split(r"\s+", q) if t]
    tl = title.lower()
    tw = tl.split()
    s = 0
    if tl == q: s += 2000                       # whole title == query
    if any(t == tl for t in terms): s += 1500   # a term IS the title (e.g. "ima")
    if any(t in tw for t in terms): s += 600     # a term is a title word
    if any(tl.startswith(t) for t in terms): s += 300
    if terms and all(t in tl for t in terms): s += 200
    s += sum(40 for t in terms if t in tl)
    if offset not in cache:
        cache[offset] = body_at(lang, offset)
    body = cache[offset]
    s += sum(min(body.count(t), 5) * 2 for t in terms)  # body: low weight
    return s

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lang", choices=["mql4", "mql5"])
    ap.add_argument("query")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--show", action="store_true")
    args = ap.parse_args()

    rows = load_index(args.lang)
    cache = {}
    scored = [(score(args.query, t, args.lang, off, cache), fid, t, off) for fid, t, off in rows]
    scored = [x for x in scored if x[0] > 0]
    scored.sort(reverse=True)
    top = scored[:args.limit]

    if not top:
        print("No matches. Try fewer/different terms or browse references/%s_toc.md" % args.lang)
        return
    print(f"Top {len(top)} matches in {args.lang} docs:\n")
    for sc, fid, title, off in top:
        print(f"  {title}  (id={fid})")
    if args.show:
        print("\n" + "=" * 60)
        print(extract_page(args.lang, top[0][3]))

if __name__ == "__main__":
    main()
