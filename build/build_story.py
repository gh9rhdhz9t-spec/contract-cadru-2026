import json, re, unicodedata

paras = json.load(open("contract_paras.json"))
changes = json.load(open("changes2.json"))

SUP = {"¹":"1","²":"2","³":"3","⁴":"4","⁵":"5"}

# ---- index the contract: articles, chapters, sections ----
def art_key(txt):
    m = re.match(r"^Art\.\s*(\d+)\s*([¹²³⁴⁵])?\s*$", txt)
    if not m: return None
    return m.group(1) + (SUP.get(m.group(2) or "", ""))

nodes = []   # flattened doc: {t, kind}
art_start = {}   # art key -> index in nodes
cur_cap = ""
cur_sec = ""
for p in paras:
    t = p["t"]
    kind = "p"
    if t.startswith("CAPITOLUL"):
        kind = "cap"; cur_cap = t
    elif t.startswith("SECŢIUNEA") or t.startswith("SECTIUNEA"):
        kind = "sec"; cur_sec = t
    else:
        ak = art_key(t)
        if ak:
            kind = "art"
            art_start[ak] = len(nodes)
    nodes.append({"t": t, "k": kind, "cap": cur_cap, "sec": cur_sec})

# article -> (start, end) span
order = sorted(art_start.items(), key=lambda kv: kv[1])
art_span = {}
for i, (ak, st) in enumerate(order):
    end = order[i+1][1] if i+1 < len(order) else len(nodes)
    # trim trailing chapter/section headers that belong to the NEXT article
    while end-1 > st and nodes[end-1]["k"] in ("cap","sec"):
        end -= 1
    art_span[ak] = (st, end)

print("articles indexed:", len(art_span))

# ---- attach each change to its article span ----
# Two items create articles that do not yet exist (71¹, 189¹). Anchor them to the
# article they follow so the journey stays continuous, but keep artText empty:
# there is no "forma actuală" to show.
NEW_ARTICLE = {"711": "71", "1891": "189"}

missing = []
for c in changes:
    a = c.get("art")
    if a in NEW_ARTICLE:
        host = NEW_ARTICLE[a]
        st, en = art_span[host]
        c["span"] = [st, en]
        c["cap"] = nodes[st]["cap"]
        c["sec"] = nodes[st]["sec"]
        c["artText"] = []
        c["brandNew"] = True
        c["after"] = "Art. " + host
        continue
    if a and a in art_span:
        st, en = art_span[a]
        c["span"] = [st, en]
        c["cap"] = nodes[st]["cap"]
        c["sec"] = nodes[st]["sec"]
        c["artText"] = [nodes[i]["t"] for i in range(st, en)]
    else:
        c["span"] = None
        c["cap"] = "Anexa nr. 1 — Pachetele de servicii medicale" if c["anexa"] == 1 else ""
        c["sec"] = ""
        c["artText"] = []
        if c["anexa"] == 2:
            missing.append((c["n"], c["where"]))
print("anexa-2 changes without article match:", missing)

# ---- pinpoint the exact alineat / literă each change lands on ----
def targets(where):
    """Which paragraph prefixes inside the article does this change touch?"""
    al, li = set(), set()
    # strip the leading "Anexa nr. 2, art. NN" so art numbers aren't read as alineate
    w = re.sub(r"^.*?art\.\s*\d+\s*[¹²³⁴⁵]?", "", where) or where
    for m in re.finditer(r"alin\.\s*\(([^)]{1,4})\)(?:\s*[-–]\s*\(([^)]{1,4})\))?", w):
        a, b = m.group(1), m.group(2)
        al.add(a)
        if b: al.add(b)
    # "alin. (1), (2) şi (2¹)" style continuations
    for m in re.finditer(r"alin\.\s*\(([^)]{1,4})\)((?:\s*[,şsi]+\s*\([^)]{1,4}\))+)", w):
        for mm in re.finditer(r"\(([^)]{1,4})\)", m.group(2)): al.add(mm.group(1))
    for m in re.finditer(r"lit\.\s*([a-zșşțţăâî]{1,2}[¹²³]?)\)?((?:\s*[-–,şsi]+\s*[a-zșşțţăâî]{1,2}[¹²³]?\))*)", w):
        li.add(m.group(1))
        for mm in re.finditer(r"([a-zșşțţăâî]{1,2}[¹²³]?)\)", m.group(2) or ""): li.add(mm.group(1))
    return al, li

def norm_sup(s):
    return "".join(SUP.get(c, c) for c in s)

for c in changes:
    hi = []
    if c["artText"]:
        al, li = targets(c["where"])
        al = {norm_sup(x) for x in al}
        li = {norm_sup(x) for x in li}
        hi_al, hi_li = [], []
        for i, t in enumerate(c["artText"]):
            m = re.match(r"^\(([^)]{1,4})\)", t)
            if m and norm_sup(m.group(1)) in al:
                hi_al.append(i); continue
            m = re.match(r"^([a-zșşțţăâî]{1,2}[¹²³]?)\)", t)
            if m and norm_sup(m.group(1)) in li:
                hi_li.append(i)
        # a named literă is the tighter target; fall back to the alineat
        hi = hi_li or hi_al
    c["hi"] = hi

hit = sum(1 for c in changes if c["hi"])
print(f"changes with a pinpointed paragraph: {hit}/{sum(1 for c in changes if c['artText'])}")

# ---- warp segments: contract text between consecutive change anchors ----
prev_end = 0
for c in changes:
    if c["span"]:
        st, en = c["span"]
        seg = list(range(prev_end, st))
        c["warp"] = seg
        c["warpText"] = [nodes[i]["t"] for i in seg]
        c["warpKinds"] = [nodes[i]["k"] for i in seg]
        c["warpArts"] = sum(1 for i in seg if nodes[i]["k"] == "art")
        c["warpFrom"] = next((nodes[i]["t"] for i in reversed(range(0, st)) if nodes[i]["k"] == "art"), "")
        c["warpCaps"] = [nodes[i]["t"] for i in seg if nodes[i]["k"] == "cap"]
        prev_end = max(prev_end, en)
    else:
        c["warp"] = []
        c["warpText"] = []
        c["warpKinds"] = []
        c["warpArts"] = 0
        c["warpFrom"] = ""
        c["warpCaps"] = []

tail = list(range(prev_end, len(nodes)))

# Trailing context: the paragraphs that follow the changed article, so the page never
# runs out of document below the edit. This is exactly where the next change's run-up
# begins, so the two segments line up seamlessly.
for c in changes:
    if c["span"]:
        en = c["span"][1]
        seg = list(range(en, min(en + 30, len(nodes))))
        c["trailText"] = [nodes[i]["t"] for i in seg]
        c["trailKinds"] = [nodes[i]["k"] for i in seg]
    else:
        c["trailText"] = []
        c["trailKinds"] = []

# ---- themes ----
THEMES = [
 {"id":"telerad","name":"Teleradiologia","color":"#7A5AF8",
  "desc":"Un serviciu care astăzi nu există în pachetul de bază capătă cadru normativ: listă proprie de investigații, contracte distincte, obligații de arhivare. Aplicare amânată însă până la 1 ianuarie 2028.",
  "items":[1,2,25,26,31,32,33]},
 {"id":"program","name":"Aplicația de programări","color":"#0B7FA8",
  "desc":"Din 1 octombrie 2026, orice furnizor care vrea contract cu casa trebuie să folosească aplicația informatică de programări — gratuită, cu specificații publice de interfațare, aliniată PIAS PNRR. Aceeași frază, repetată identic în șapte capitole.",
  "items":[5,10,20,24,29,37,61]},
 {"id":"drg","name":"De la paturi la cazuri","color":"#C8102E",
  "desc":"Cea mai grea schimbare din proiect: spitalele nu mai contractează paturi, ci cazuri. Mecanismul de repartizare urcă din norme direct în contractul-cadru, iar o comisie mixtă CAS–DSP stabilește numărul județean.",
  "items":[38,39,41,42]},
 {"id":"douacontracte","name":"Două contracte în loc de unul","color":"#B45309",
  "desc":"Medicul din specialitățile clinice și paraclinice putea avea un singur contract; acum poate avea două, în cinci ipoteze. În schimb, la spital, plafonul scade de la trei contracte la două.",
  "items":[15,28,40,27]},
 {"id":"timp","name":"Programul de lucru se înjumătățește","color":"#0E7A4A",
  "desc":"35 de ore și 5 zile pe săptămână devin 17,5 ore și 3 zile. Pragul care definea prezența minimă a medicului în ambulatoriu se taie exact în două.",
  "items":[17]},
 {"id":"fizio","name":"Fizioterapie și drenaj limfatic","color":"#8B5CF6",
  "desc":"„Masajul limfedemului” devine „drenaj limfatic manual”, iar lista profesiilor care pot acoperi norma se lărgește la asistenți de balneofizioterapie și licențiați în kinetoterapie.",
  "items":[3,19,21,22,23,60]},
 {"id":"contributie","name":"Contribuția personală","color":"#DB2777",
  "desc":"Pacienții din programele naționale de sănătate nu mai pot fi puși să plătească diferență la spitalele private — regula se scrie de două ori, la art. 93 și la art. 101.",
  "items":[47,52]},
 {"id":"sanctiuni","name":"Transparență, cost și sancțiuni","color":"#334155",
  "desc":"Indicatori de performanță publicați lunar, set minim de date de cost din 2027, interzicerea aplicațiilor care umflă ICM — și, în oglindă, un lanț nou de sancțiuni pentru fiecare obligație adăugată.",
  "items":[45,46,48,54,55,56,57,58,68]},
]
by_n = {int(c["n"]): c for c in changes}
for t in THEMES:
    t["items"] = [i for i in t["items"] if i in by_n]

meta = json.load(open("meta.json"))
obs = [m for m in meta if re.match(r"^\d+\.\s", m)]

out = {
  "title": meta[1] if len(meta) > 1 else "",
  "changes": changes,
  "tail": [nodes[i]["t"] for i in tail],
  "observations": obs,
  "themes": THEMES,
  "stats": {
     "total": len(changes),
     "add": sum(1 for c in changes if c["kind"]=="add"),
     "mod": sum(1 for c in changes if c["kind"]=="mod"),
     "cut": sum(1 for c in changes if c["kind"]=="cut"),
     "articles": len(art_span),
     "paragraphs": len(nodes),
     "chapters": sum(1 for n in nodes if n["k"]=="cap"),
  }
}
json.dump(out, open("story.json","w"), ensure_ascii=False, separators=(",",":"))
print(json.dumps(out["stats"], indent=1))
print("warp sizes:", [c["warpArts"] for c in changes])
import os; print("story.json", os.path.getsize("story.json"))
