"""Anexa nr. 1 (pachetele de servicii) — text and consolidation history.

Unlike anexa 2, both the text and the history come from the same source, so the
eleven versions can be diffed by index after identical cleaning: no fuzzy matching
is needed and the result is exact.
"""
import re, json, difflib, os
from lxml import html as LH

VERSIONS = [("274551","18.09.2023"),("277648","01.01.2024"),("278581","01.02.2024"),
            ("280866","12.04.2024"),("284277","01.07.2024"),("287256","02.09.2024"),
            ("288468","01.10.2024"),("293385","31.01.2025"),("300330","29.08.2025"),
            ("303059","01.11.2025"),("306030","16.01.2026")]
KEEPRUN = 20
ACTS = json.load(open("acte.json"))

MARKER_ONLY = re.compile(r"^(?:[0-9]{1,2}(?:\.[0-9]{1,2})*\.?|[a-zșşțţăâî]{1,2}\)|[A-ZȘŢ]\.|\([0-9]{1,3}\))$")
CHROME = {"Meniu","Forme act","+ istoric consolidări","Fișă act","Cuprinsul Actului",
          "EMITENT","Publicată în","Notă","...","Aprobată prin","Text publicat"}

def raw(path):
    doc = LH.parse(path).getroot()
    node = None
    for sel in ('//*[@id="hitTextContainer"]', '//*[@id="doc"]', '//body'):
        f = doc.xpath(sel)
        if f: node = f[0]; break
    out = []
    for p in node.iter():
        if p.tag not in ("p","div","span"): continue
        txt = (p.text or "") if len(p) else p.text_content()
        txt = re.sub(r"\s+", " ", (txt or "")).replace("\xa0", " ").strip()
        if len(txt) > 1: out.append(txt)
    ded = []
    for t in out:
        if not ded or ded[-1] != t: ded.append(t)
    return ded

def clean(ps):
    """Drop the portal chrome and glue bare markers back onto their sentence."""
    start = next((i for i,t in enumerate(ps) if t.startswith("ANEXĂ din")), 0)
    ps = ps[start:]
    out = []
    i = 0
    while i < len(ps):
        t = ps[i]
        if t in CHROME or t == "...":
            i += 1; continue
        if MARKER_ONLY.match(t) and i + 1 < len(ps):
            nxt = ps[i+1]
            if not MARKER_ONLY.match(nxt) and nxt not in CHROME and nxt != "...":
                out.append(t.rstrip() + " " + nxt); i += 2; continue
        out.append(t); i += 1
    return out

def kind_of(t):
    if re.match(r"^(CAPITOLUL|Capitolul)\b", t): return "c"
    if re.match(r"^(SEC[ŢT]IUNEA|Sec[țţ]iunea)\b", t): return "s"
    if re.match(r"^(Articolul|Art\.)\s", t): return "a"
    if re.match(r"^[A-ZȘŢ]\.\s", t) and len(t) < 140: return "s"
    return "p"

snap = {}
for vid, label in VERSIONS:
    p = f"istoric/{vid}.html"
    if not os.path.exists(p) or os.path.getsize(p) < 100000:
        print("LIPSĂ", vid, label); continue
    snap[label] = clean(raw(p))
    print(f"{label}  paragrafe={len(snap[label])}  caractere={sum(len(x) for x in snap[label])}")

CUR = snap[VERSIONS[-1][1]]
K = "".join(kind_of(t) for t in CUR)

def key(w):
    w = w.lower()
    for a,b in (("ş","s"),("ș","s"),("ţ","t"),("ț","t"),("ă","a"),("â","a"),("î","i")):
        w = w.replace(a,b)
    return re.sub(r"[^a-z0-9,.]", "", w)
def norm(t): return " ".join(key(w) for w in t.split()).strip()
def esc(s): return s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

def word_ops(old, new):
    a, b = old.split(), new.split()
    ka, kb = [key(w) for w in a], [key(w) for w in b]
    ops = []
    for op,i1,i2,j1,j2 in difflib.SequenceMatcher(None, ka, kb, autojunk=False).get_opcodes():
        if op == "equal":   ops += [(" ",w) for w in a[i1:i2]]
        elif op == "delete":ops += [("-",w) for w in a[i1:i2]]
        elif op == "insert":ops += [("+",w) for w in b[j1:j2]]
        else: ops += [("-",w) for w in a[i1:i2]] + [("+",w) for w in b[j1:j2]]
    res, i = [], 0
    while i < len(ops):
        if ops[i][0] == "-":
            j = i
            while j < len(ops) and ops[j][0] == "-": j += 1
            run = ops[i:j]
            res += [(" ",w) for _,w in run] if len(run) > KEEPRUN else run
            i = j
        else: res.append(ops[i]); i += 1
    return res

def render(ops):
    groups = []
    for op,w in ops:
        if groups and groups[-1][0] == op: groups[-1][1].append(w)
        else: groups.append((op,[w]))
    return " ".join("<del class='hd'>"+esc(" ".join(ws))+"</del>" if op=="-" else
                    "<ins class='hi'>"+esc(" ".join(ws))+"</ins>" if op=="+" else esc(" ".join(ws))
                    for op,ws in groups)

# ---- walk the versions forward, carrying indices into the current text ----------
# every step maps "where a paragraph of version N ends up in the current text"
labels = [l for _,l in VERSIONS if l in snap]
cur_index = list(range(len(CUR)))          # identity for the newest version
maps = {labels[-1]: cur_index}
for i in range(len(labels)-1, 0, -1):
    newer, older = labels[i], labels[i-1]
    a, b = [norm(x) for x in snap[older]], [norm(x) for x in snap[newer]]
    m = maps[newer]
    back = [None]*len(a)
    for op,i1,i2,j1,j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            for k in range(i2-i1): back[i1+k] = m[j1+k]
    maps[older] = back

layers = {}
for i in range(1, len(labels)):
    older, newer = labels[i-1], labels[i]
    a, b = [norm(x) for x in snap[older]], [norm(x) for x in snap[newer]]
    m = maps[newer]
    act = (ACTS.get(newer) or [""])[0]
    for op,i1,i2,j1,j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op not in ("insert","replace"): continue
        old_join = " ".join(snap[older][i1:i2]) if op == "replace" else None
        for j in range(j1, j2):
            idx = m[j]
            if idx is None or len(b[j]) < 25: continue
            rec = {"v": newer, "act": act}
            if old_join is None:
                rec["kind"] = "add"
            else:
                ops = word_ops(old_join, CUR[idx])
                d = sum(1 for o,_ in ops if o=="-"); ad = sum(1 for o,_ in ops if o=="+")
                kp = sum(1 for o,_ in ops if o==" ")
                if (d+ad) and d/max(1,d+kp) < .5 and (d+ad)/max(1,d+ad+kp) < .75:
                    rec["kind"] = "mod"; rec["html"] = render(ops)
                else:
                    rec["kind"] = "add"
            L = layers.setdefault(idx, [])
            if not any(x["v"] == newer for x in L): L.append(rec)

order = {l:i for i,l in enumerate(labels)}
for L in layers.values(): L.sort(key=lambda r: order[r["v"]])

out = {"P1": CUR, "K1": K,
       "layers1": {str(k): v for k,v in sorted(layers.items())}}
json.dump(out, open("anexa1.json","w"), ensure_ascii=False, separators=(",",":"))

import collections
print(f"\nanexa 1: {len(CUR)} paragrafe | marcate {len(layers)} | straturi {sum(len(v) for v in layers.values())}")
print("pe versiuni:", dict(collections.Counter(r["v"] for v in layers.values() for r in v)))
print("structura:", dict(collections.Counter(K)))
print("anexa1.json", os.path.getsize("anexa1.json"))
