"""Trace every past amendment by diffing the eleven consolidated versions.

legislatie.just.ro serves each consolidation as a full HTML page. Extracting the
paragraphs from each and diffing consecutive versions tells us, for every paragraph
of the current text, which consolidation introduced or last touched it.
"""
import re, json, difflib, os
from lxml import html as LH

VERSIONS = [                      # oldest first; the label is the date it took effect
    ("274552", "18.09.2023"),
    ("277649", "01.01.2024"),
    ("278582", "01.02.2024"),
    ("280867", "12.04.2024"),
    ("284278", "01.07.2024"),
    ("287257", "02.09.2024"),
    ("288469", "01.10.2024"),
    ("293386", "31.01.2025"),
    ("300331", "29.08.2025"),
    ("303060", "01.11.2025"),
    ("306031", "16.01.2026"),
]

def paragraphs(path):
    doc = LH.parse(path).getroot()
    # the act body sits in the printable container; fall back to the whole body
    node = None
    for sel in ('//*[@id="hitTextContainer"]', '//*[@id="doc"]', '//body'):
        found = doc.xpath(sel)
        if found:
            node = found[0]
            break
    out = []
    for p in node.iter():
        if p.tag not in ("p", "div", "span"):
            continue
        if len(p):          # only leaf-ish nodes, to avoid duplicating nested text
            txt = p.text or ""
        else:
            txt = p.text_content()
        txt = re.sub(r"\s+", " ", (txt or "")).replace("\xa0", " ").strip()
        if len(txt) > 1:
            out.append(txt)
    # collapse consecutive duplicates the markup sometimes produces
    ded = []
    for t in out:
        if not ded or ded[-1] != t:
            ded.append(t)
    return ded

def norm(t):
    """Compare on content, ignoring punctuation/diacritic noise between editions."""
    t = t.lower()
    for a, b in (("ş","s"),("ș","s"),("ţ","t"),("ț","t"),("ă","a"),("â","a"),("î","i")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9]+", " ", t).strip()

snap = {}
for vid, label in VERSIONS:
    path = f"istoric/{vid}.html"
    if not os.path.exists(path) or os.path.getsize(path) < 100000:
        print("MISSING", vid); continue
    ps = paragraphs(path)
    snap[vid] = ps
    print(f"{label}  {vid}  paragraphs={len(ps)}  chars={sum(len(x) for x in ps)}")

json.dump({v: snap[v] for v in snap}, open("istoric_versions.json", "w"), ensure_ascii=False)
print("\nsaved istoric_versions.json", os.path.getsize("istoric_versions.json"))
