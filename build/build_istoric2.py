"""Diff consecutive consolidations, then map each changed paragraph onto the current
sintact text so the page can mark it.

The two sources segment differently (just.ro ~7 200 short paragraphs, sintact 2 648
longer ones), so matching is done on normalised content: exact hit first, then a
containment/similarity pass against candidates that share a rare token.
"""
import re, json, difflib, os
from collections import defaultdict

VERSIONS = [("274552","18.09.2023"),("277649","01.01.2024"),("278582","01.02.2024"),
            ("280867","12.04.2024"),("284278","01.07.2024"),("287257","02.09.2024"),
            ("288469","01.10.2024"),("293386","31.01.2025"),("300331","29.08.2025"),
            ("303060","01.11.2025"),("306031","16.01.2026")]

snap = json.load(open("istoric_versions.json"))
CUR  = json.load(open("story2.json"))["P"]

def norm(t):
    t = t.lower()
    for a,b in (("ş","s"),("ș","s"),("ţ","t"),("ț","t"),("ă","a"),("â","a"),("î","i")):
        t = t.replace(a,b)
    return re.sub(r"[^a-z0-9]+"," ",t).strip()

# ---- 1. what each consolidation introduced -------------------------------------
changed = {}                       # label -> list of normalised paragraph texts
for i in range(1, len(VERSIONS)):
    pid, plabel = VERSIONS[i-1]
    cid, clabel = VERSIONS[i]
    if pid not in snap or cid not in snap: continue
    a = [norm(x) for x in snap[pid]]
    b = [norm(x) for x in snap[cid]]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    new = []
    for op,i1,i2,j1,j2 in sm.get_opcodes():
        if op in ("insert","replace"):
            new += [x for x in b[j1:j2] if len(x) > 25]
    changed[clabel] = new
    print(f"{clabel}: {len(new)} paragrafe noi/modificate")

# ---- 2. map them onto the current sintact paragraphs ---------------------------
curn = [norm(x) for x in CUR]
exact = {}
for i,t in enumerate(curn):
    exact.setdefault(t, i)

# rare-token index for the fuzzy pass
df = defaultdict(int)
toks = []
for t in curn:
    ws = set(w for w in t.split() if len(w) > 6)
    toks.append(ws)
    for w in ws: df[w] += 1
inv = defaultdict(list)
for i,ws in enumerate(toks):
    for w in ws:
        if df[w] <= 40: inv[w].append(i)

def locate(t):
    if t in exact: return exact[t], 1.0
    # any current paragraph that contains this fragment verbatim
    ws = [w for w in t.split() if len(w) > 6 and df.get(w,0) <= 40]
    cands = set()
    for w in ws[:8]: cands.update(inv.get(w, []))
    best, bs = None, 0.0
    for i in cands:
        c = curn[i]
        if t in c: return i, 0.99
        s = difflib.SequenceMatcher(None, t, c).quick_ratio()
        if s > bs: bs, best = s, i
    if best is not None and bs >= 0.62:
        s = difflib.SequenceMatcher(None, t, curn[best]).ratio()
        if s >= 0.62: return best, round(s,3)
    return None, 0.0

# newest version wins when several touched the same paragraph
order = {l: i for i, (v, l) in enumerate(VERSIONS)}
mark, stats = {}, {}
for i in range(1, len(VERSIONS)):
    label = VERSIONS[i][1]
    hit = miss = 0
    for t in changed.get(label, []):
        idx, _ = locate(t)
        if idx is None:
            miss += 1
            continue
        hit += 1
        if idx not in mark or order[label] >= order[mark[idx]]:
            mark[idx] = label
    stats[label] = (hit, miss)
    print(f"  {label}: mapate {hit}, neregăsite {miss}")

hist = {"versions": [{"id":v, "date":l} for v,l in VERSIONS],
        "mark": {str(k): v for k,v in sorted(mark.items())},
        "stats": {l: {"changed": len(changed.get(l,[])), "mapped": stats.get(l,(0,0))[0]}
                  for _,l in VERSIONS[1:]}}
json.dump(hist, open("istoric.json","w"), ensure_ascii=False, separators=(",",":"))
print("\nparagrafe curente marcate:", len(mark), "din", len(CUR))
print("istoric.json", os.path.getsize("istoric.json"))
