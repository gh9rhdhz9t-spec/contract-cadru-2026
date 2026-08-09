"""Per-word diffs for the past consolidations.

build_istoric2 only recorded *which* consolidation touched a paragraph. This adds
*what* it changed: for a `replace` the old wording is diffed against the current text
word by word, for an `insert` the whole paragraph is new. Rendered to HTML here rather
than in the browser so the result can be checked offline.
"""
import re, json, difflib, os
from collections import defaultdict

VERSIONS = [("274552","18.09.2023"),("277649","01.01.2024"),("278582","01.02.2024"),
            ("280867","12.04.2024"),("284278","01.07.2024"),("287257","02.09.2024"),
            ("288469","01.10.2024"),("293386","31.01.2025"),("300331","29.08.2025"),
            ("303060","01.11.2025"),("306031","16.01.2026")]
KEEPRUN = 20

snap = json.load(open("istoric_versions.json"))
CUR  = json.load(open("story2.json"))["P"]

def norm(t):
    t = t.lower()
    for a,b in (("ş","s"),("ș","s"),("ţ","t"),("ț","t"),("ă","a"),("â","a"),("î","i")):
        t = t.replace(a,b)
    return re.sub(r"[^a-z0-9]+"," ",t).strip()

def key(w):
    w = w.lower()
    for a,b in (("ş","s"),("ș","s"),("ţ","t"),("ț","t"),("ă","a"),("â","a"),("î","i")):
        w = w.replace(a,b)
    return re.sub(r"[^a-z0-9,.]", "", w)

def esc(s): return s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

# just.ro appends its own amendment notes and splits the paragraph marker off into a
# separate element; neither exists in the sintact text, so both would read as edits.
ANNOT = re.compile(r"\(la \d{2}-\d{2}-\d{4}[\s\S]*$")
MARKER = re.compile(r"^\s*(\([0-9]{1,3}[¹²³⁴⁵]?\)|[a-zșşțţăâî]{1,2}[¹²³]?\)|[0-9]{1,2}\.)\s*")

def clean_old(old, new):
    old = ANNOT.sub("", old).strip()
    m = MARKER.match(new)
    if m and not MARKER.match(old):
        old = m.group(1) + old            # carry the current marker over
    return old

def word_ops(old, new):
    old = clean_old(old, new)
    a, b = old.split(), new.split()
    ka, kb = [key(w) for w in a], [key(w) for w in b]
    ops = []
    for op,i1,i2,j1,j2 in difflib.SequenceMatcher(None, ka, kb, autojunk=False).get_opcodes():
        if op == "equal":  ops += [(" ", w) for w in a[i1:i2]]
        elif op == "delete": ops += [("-", w) for w in a[i1:i2]]
        elif op == "insert": ops += [("+", w) for w in b[j1:j2]]
        else: ops += [("-", w) for w in a[i1:i2]] + [("+", w) for w in b[j1:j2]]
    # long deleted runs are segmentation noise between the two sources, not real cuts
    res, i = [], 0
    while i < len(ops):
        if ops[i][0] == "-":
            j = i
            while j < len(ops) and ops[j][0] == "-": j += 1
            run = ops[i:j]
            res += [(" ", w) for _, w in run] if len(run) > KEEPRUN else run
            i = j
        else:
            res.append(ops[i]); i += 1
    return res

def render(ops):
    groups = []
    for op, w in ops:
        if groups and groups[-1][0] == op: groups[-1][1].append(w)
        else: groups.append((op, [w]))
    out = []
    for op, ws in groups:
        t = esc(" ".join(ws))
        out.append("<del class='hd'>"+t+"</del>" if op == "-" else
                   "<ins class='hi'>"+t+"</ins>" if op == "+" else t)
    return " ".join(out)

# ---- collect (old, new) pairs per consolidation ---------------------------------
pairs = {}
for i in range(1, len(VERSIONS)):
    pid, cid, label = VERSIONS[i-1][0], VERSIONS[i][0], VERSIONS[i][1]
    if pid not in snap or cid not in snap: continue
    A, B = snap[pid], snap[cid]
    na, nb = [norm(x) for x in A], [norm(x) for x in B]
    got = []
    for op,i1,i2,j1,j2 in difflib.SequenceMatcher(None, na, nb, autojunk=False).get_opcodes():
        if op == "insert":
            for j in range(j1, j2):
                if len(nb[j]) > 25: got.append((None, B[j], nb[j]))
        elif op == "replace":
            old_join = " ".join(A[i1:i2])
            for j in range(j1, j2):
                if len(nb[j]) > 25: got.append((old_join, B[j], nb[j]))
    pairs[label] = got

# ---- locate each one in the current text ---------------------------------------
curn = [norm(x) for x in CUR]
exact = {}
for i,t in enumerate(curn): exact.setdefault(t, i)
df = defaultdict(int); toks = []
for t in curn:
    ws = set(w for w in t.split() if len(w) > 6); toks.append(ws)
    for w in ws: df[w] += 1
inv = defaultdict(list)
for i,ws in enumerate(toks):
    for w in ws:
        if df[w] <= 40: inv[w].append(i)

def locate(t):
    if t in exact: return exact[t]
    ws = [w for w in t.split() if len(w) > 6 and df.get(w,0) <= 40]
    cands = set()
    for w in ws[:8]: cands.update(inv.get(w, []))
    best, bs = None, 0.0
    for i in cands:
        c = curn[i]
        if t in c: return i
        s = difflib.SequenceMatcher(None, t, c).quick_ratio()
        if s > bs: bs, best = s, i
    if best is not None and bs >= 0.62 and \
       difflib.SequenceMatcher(None, t, curn[best]).ratio() >= 0.62:
        return best
    return None

order = {l:i for i,(v,l) in enumerate(VERSIONS)}
ACTS = json.load(open("acte.json"))

# a paragraph can be touched by several consolidations — keep them all, in order
layers = {}
for i in range(1, len(VERSIONS)):
    label = VERSIONS[i][1]
    for old_raw, new_raw, new_norm in pairs.get(label, []):
        idx = locate(new_norm)
        if idx is None: continue
        rec = {"v": label, "act": (ACTS.get(label) or [""])[0]}
        if old_raw is None:
            rec["kind"] = "add"
        else:
            ops = word_ops(old_raw, CUR[idx])
            d = sum(1 for o,_ in ops if o == "-")
            a = sum(1 for o,_ in ops if o == "+")
            k = sum(1 for o,_ in ops if o == " ")
            if (d + a) and d / max(1, d + k) < 0.5 and (d + a) / max(1, d + a + k) < 0.75:
                rec["kind"] = "mod"; rec["html"] = render(ops)
            else:
                rec["kind"] = "add"
        L = layers.setdefault(idx, [])
        if not any(x["v"] == label for x in L):      # one entry per consolidation
            L.append(rec)
for L in layers.values():
    L.sort(key=lambda r: order[r["v"]])

hist = {"versions": [{"id":v,"date":l,"act":(ACTS.get(l) or [""])[0]} for v,l in VERSIONS],
        "layers": {str(k): v for k,v in sorted(layers.items())}}
json.dump(hist, open("istoric.json","w"), ensure_ascii=False, separators=(",",":"))

import collections
multi = {k: v for k, v in layers.items() if len(v) > 1}
print("paragrafe marcate:", len(layers), "| atinse de mai multe consolidări:", len(multi))
print("straturi totale:", sum(len(v) for v in layers.values()),
      "| cu diferență pe cuvinte:", sum(1 for v in layers.values() for r in v if r.get("html")))
print("pe versiuni:", dict(collections.Counter(r["v"] for v in layers.values() for r in v)))
print("exemple multi-strat:", [(k, [r["v"] for r in v]) for k, v in list(multi.items())[:5]])
print("istoric.json", os.path.getsize("istoric.json"))
