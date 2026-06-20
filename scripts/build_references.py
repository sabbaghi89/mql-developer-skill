#!/usr/bin/env python3
"""Rebuild the MQL reference set from the official MQL4/MQL5 .chm help files.

This regenerates everything under ../references/ from MetaQuotes' own help files:
  - mql4_docs.md / mql5_docs.md   (every page, full text, page-delimited)
  - mql4_docs_index.tsv / ...     (title -> byte offset, for fast extraction)
  - mql4_toc.md / mql5_toc.md     (table of contents)

Why a build script: the MQL documentation is MetaQuotes' copyrighted material.
Shipping a build script (instead of, or in addition to, the converted text)
lets each user generate the reference locally from the .chm they already have
in MetaEditor, keeping a public fork clean.

Requirements:
  - Python 3.8+  with  beautifulsoup4   (pip install beautifulsoup4)
  - extract_chmLib  (Debian/Ubuntu: apt-get install libchm-bin)

Usage:
  python3 build_references.py --mql4 /path/mql4.chm --mql5 /path/mql5.chm \
                              --out ../references
"""
import argparse, os, re, shutil, subprocess, sys, tempfile

try:
    from bs4 import BeautifulSoup
except ImportError:
    sys.exit("Missing dependency: pip install beautifulsoup4")

DELIM = "<<<<<PAGE id="
CODE_CLASSES = ("CodeExample", "Function", "FunctionParameter")


def _text(el):
    return re.sub(r"[ \t]+", " ", el.get_text(" ", strip=True).replace("\u00a0", " ")).strip()


def _code(el):
    for br in el.find_all("br"):
        br.replace_with("\n")
    raw = el.get_text("").replace("\u00a0", " ")
    lines = [ln.rstrip() for ln in raw.split("\n")]
    txt = re.sub(r"\n\s*\n", "\n", "\n".join(lines))
    return txt.strip("\n")


def convert_html(html):
    soup = BeautifulSoup(html, "html.parser")
    for t in soup.select("script, style"):
        t.decompose()
    for t in soup.find_all(class_=re.compile(r"\b(nav|topiclink)\b", re.I)):
        t.decompose()
    title = (soup.find("title").text.strip() if soup.find("title") else "")

    out, code_buf = [], []

    def flush():
        if code_buf:
            block = "\n".join(code_buf).strip("\n")
            if block.strip():
                out.append("```mql\n" + block + "\n```")
            code_buf.clear()

    sigs = []
    for tbl in soup.find_all("table"):
        if tbl.find("p"):
            continue
        rows = []
        for tr in tbl.find_all("tr"):
            line = " ".join(c for c in (_text(td) for td in tr.find_all(["td", "th"])) if c)
            if line:
                rows.append(line)
        if rows:
            sigs.append((tbl, "\n".join(rows)))

    done = set()
    for p in soup.find_all("p"):
        cls = " ".join(p.get("class", []))
        if "CodeExample" in cls:
            code_buf.append(_code(p))
            continue
        flush()
        prev = p.find_previous("table")
        for tbl, body in sigs:
            if tbl is prev and id(tbl) not in done:
                out.append("```mql\n" + body + "\n```")
                done.add(id(tbl))
        txt = _text(p)
        if not txt:
            continue
        if "p_H1" in cls:
            continue
        elif "BoldTitles" in cls:
            out.append("\n## " + txt)
        elif "FunctionParameter" in cls:
            out.append("**" + txt + "**")
        else:
            out.append(txt)
    flush()
    for tbl, body in sigs:
        if id(tbl) not in done:
            out.insert(1, "```mql\n" + body + "\n```")
            done.add(id(tbl))

    md = ("# " + title + "\n\n" if title else "") + "\n\n".join(out)
    return title, re.sub(r"\n{3,}", "\n\n", md).strip()


def build_lang(chm, out_dir, lang):
    tmp = tempfile.mkdtemp(prefix=f"{lang}_chm_")
    try:
        subprocess.run(["extract_chmLib", chm, tmp],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    except (FileNotFoundError, subprocess.CalledProcessError):
        sys.exit("extract_chmLib not found/failed. Install: apt-get install libchm-bin")

    pages = []
    for f in sorted(os.listdir(tmp)):
        if not f.endswith((".htm", ".html")):
            continue
        try:
            html = open(os.path.join(tmp, f), encoding="latin-1").read()
            title, md = convert_html(html)
            if len(md) < 30:
                continue
            pages.append((os.path.splitext(f)[0] + ".md", title, md))
        except Exception as e:
            print("skip", f, e, file=sys.stderr)

    doc_path = os.path.join(out_dir, f"{lang}_docs.md")
    idx = []
    with open(doc_path, "w", encoding="utf-8") as out:
        for fid, title, md in pages:
            out.write("\n")
            off = out.tell()
            out.write(f"{DELIM}{fid} | {title}>>>>>\n{md}\n")
            idx.append((fid, title, off))
    with open(os.path.join(out_dir, f"{lang}_docs_index.tsv"), "w", encoding="utf-8") as fh:
        for fid, title, off in sorted(idx, key=lambda x: x[1].lower()):
            fh.write(f"{fid}\t{title}\t{off}\n")

    # TOC from the .hhc if present
    hhc = next((os.path.join(tmp, h) for h in os.listdir(tmp) if h.lower().endswith(".hhc")), None)
    if hhc:
        soup = BeautifulSoup(open(hhc, encoding="latin-1").read(), "html.parser")
        lines = [f"# {lang.upper()} Reference - Table of Contents\n",
                 f'Use: python3 scripts/search_docs.py {lang} "<title>" --show'
                 f"  (pages live in references/{lang}_docs.md)\n"]
        for obj in soup.find_all("object"):
            name = file = None
            for prm in obj.find_all("param"):
                if prm.get("name") == "Name":
                    name = prm.get("value")
                if prm.get("name") == "Local":
                    file = prm.get("value")
            if not name:
                continue
            d = len(obj.find_parents("ul"))
            ind = "  " * max(d - 1, 0)
            if file:
                fn = file.split("/")[-1].replace(".htm", ".md").replace(".html", ".md")
                lines.append(f"{ind}- {name} -> `{fn}`")
            else:
                lines.append(f"\n{ind}**{name}**")
        open(os.path.join(out_dir, f"{lang}_toc.md"), "w", encoding="utf-8").write("\n".join(lines))

    print(f"{lang}: {len(pages)} pages -> {doc_path}")
    shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mql4", help="path to mql4.chm")
    ap.add_argument("--mql5", help="path to mql5.chm")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "references"))
    args = ap.parse_args()
    if not (args.mql4 or args.mql5):
        ap.error("provide --mql4 and/or --mql5")
    os.makedirs(args.out, exist_ok=True)
    if args.mql4:
        build_lang(args.mql4, args.out, "mql4")
    if args.mql5:
        build_lang(args.mql5, args.out, "mql5")
    print("Done. references written to", os.path.abspath(args.out))


if __name__ == "__main__":
    main()
