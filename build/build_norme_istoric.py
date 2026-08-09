"""Consolidation history of the Norme metodologice.

Same shape as build_anexa1.py: text and history come from the same source, so the
seventeen versions are diffed BY INDEX after identical cleaning — exact, no fuzzy
matching. The amending act for each date is read off the portal's own annotations.
"""
import re, json, os, difflib, collections
from lxml import html as LH

VERSIONS = [("271688","02.07.2023"),("275586","22.09.2023"),("277745","01.01.2024"),
            ("278590","31.01.2024"),("280814","05.04.2024"),("284481","01.07.2024"),
            ("284991","18.07.2024"),("287202","01.09.2024"),("288419","23.09.2024"),
            ("288486","01.10.2024"),("288536","03.10.2024"),("294321","13.02.2025"),
            ("294355","18.02.2025"),("296049","01.04.2025"),("300315","28.08.2025"),
            ("305898","31.12.2025"),("305902","01.01.2026")]
KEEPRUN = 20

MARKER_ONLY = re.compile(r"^(?:[0-9]{1,2}(?:\.[0-9]{1,2})*\.?|[a-zșşțţăâî]{1,2}\)|[A-ZȘŢ]\.|\([0-9]{1,3}\))$")
ANNOT = re.compile(r"^\(la \d{2}-\d{2}-\d{4},|a fost (modificat|modificată|completat|completată|abrogat|abrogată|înlocuit|înlocuită)\b|^\)\s*$|^publicat[ăa] în MONITORUL")
CHROME = {"Meniu","Forme act","+ istoric consolidări","Fișă act","Cuprinsul Actului",
          "EMITENT","Publicate în","Publicată în","Notă","...","Aprobate prin","Aprobată prin",
          "Text publicat","Forma sintetică la data"}

def raw(path):
    node = LH.parse(path).getroot().xpath("//body")[0]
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
    start = next((i for i,t in enumerate(ps) if t.startswith("NORME METODOLOGICE")), 0)
    ps = ps[start:]
    out, i = [], 0
    while i < len(ps):
        t = ps[i]
        if t in CHROME or t == "..." or ANNOT.search(t):
            i += 1; continue
        if MARKER_ONLY.match(t) and i + 1 < len(ps):
            nxt = ps[i+1]
            if not MARKER_ONLY.match(nxt) and nxt not in CHROME and nxt != "...":
                out.append(t.rstrip() + " " + nxt); i += 2; continue
        out.append(t); i += 1
    return out

# ---- the amending act per date, from the portal's own annotations -----------------
def acts_from(path):
    """„(la 31-12-2025, … a fost modificată de … ORDINUL nr. 2.339 din 30 decembrie 2025)".

    The note is long and contains parentheses of its own, so it cannot be delimited by
    the closing bracket — read a fixed window after the date instead, and take the act
    cited most often for that date.
    """
    txt = re.sub(r"<[^>]+>", " ", open(path, encoding="utf-8", errors="ignore").read())
    txt = re.sub(r"\s+", " ", txt)
    found = collections.defaultdict(collections.Counter)
    for m in re.finditer(r"\(la (\d{2})-(\d{2})-(\d{4})", txt):
        d = f"{m.group(1)}.{m.group(2)}.{m.group(3)}"
        a = re.search(r"(ORDINUL|ORDONAN[ŢT]A DE URGEN[ŢT][ĂA]|HOT[ĂA]R[ÂA]REA|RECTIFICAREA)"
                      r"\s+nr\.\s*([\d.]+)\s+din\s+\d{1,2}\s+\w+\s+(\d{4})", txt[m.end():m.end()+700])
        if a:
            kind = {"ORDINUL": "Ordinul", "RECTIFICAREA": "Rectificarea"}.get(
                a.group(1), a.group(1).capitalize())
            found[d][f"{kind} {a.group(2)}/{a.group(3)}"] += 1
    return {d: c.most_common(1)[0][0] for d, c in found.items()}

ACTS = {}
ACTS.update(acts_from(f"norme/{VERSIONS[-1][0]}.html"))

snap = {}
for vid, label in VERSIONS:
    p = f"norme/{vid}.html"
    if not os.path.exists(p) or os.path.getsize(p) < 2_000_000:
        print("LIPSĂ", vid, label); continue
    snap[label] = clean(raw(p))
    print(f"{label}  paragrafe={len(snap[label])}  act={ACTS.get(label,'?')}", flush=True)

CUR = snap[VERSIONS[-1][1]]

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
        if op == "equal":    ops += [(" ",w) for w in a[i1:i2]]
        elif op == "delete": ops += [("-",w) for w in a[i1:i2]]
        elif op == "insert": ops += [("+",w) for w in b[j1:j2]]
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

labels = [l for _,l in VERSIONS if l in snap]
NORMS = {l: [norm(x) for x in snap[l]] for l in labels}

# carry indices backwards so every version knows where its paragraphs sit today
cur_index = list(range(len(CUR)))
maps = {labels[-1]: cur_index}
for i in range(len(labels)-1, 0, -1):
    newer, older = labels[i], labels[i-1]
    a, b = NORMS[older], NORMS[newer]
    m = maps[newer]
    back = [None]*len(a)
    for op,i1,i2,j1,j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            for k in range(i2-i1): back[i1+k] = m[j1+k]
    maps[older] = back
    print("  hartă", older, "<-", newer, flush=True)

layers = {}
for i in range(1, len(labels)):
    older, newer = labels[i-1], labels[i]
    a, b = NORMS[older], NORMS[newer]
    m = maps[newer]
    act = ACTS.get(newer, "")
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
    print("  diferență", older, "->", newer, "| total marcate", len(layers), flush=True)

order = {l:i for i,l in enumerate(labels)}
for L in layers.values(): L.sort(key=lambda r: order[r["v"]])

json.dump({"versions": [{"id":v,"date":l,"act":ACTS.get(l,"")} for v,l in VERSIONS],
           "layersN": {str(k): v for k,v in sorted(layers.items())}},
          open("norme_istoric.json","w"), ensure_ascii=False, separators=(",",":"))

multi = {k:v for k,v in layers.items() if len(v) > 1}
print(f"\nparagrafe marcate: {len(layers)} | straturi: {sum(len(v) for v in layers.values())} | multi: {len(multi)}")
print("pe versiuni:", dict(collections.Counter(r["v"] for v in layers.values() for r in v)))
print("norme_istoric.json", os.path.getsize("norme_istoric.json"))
