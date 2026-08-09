"""Compact story payload: one shared paragraph array, changes hold index ranges only.

The previous format inlined warpText / artText / trailText per change, which stored the
same paragraphs up to three times (a change's trail is the next change's run-up). This
emits every paragraph once and lets the page slice what it needs.
"""
import json, re

paras = json.load(open("contract_paras.json"))
changes = json.load(open("changes2.json"))
meta = json.load(open("meta.json"))

# The draft act itself (Proiect-HG_521_2023-3.pdf, parsed by check_hg.py) outranks CNAS's
# comparison table: the table's „forma propusă" cell often paraphrases the change and
# elides the unchanged parts with (…), while the draft carries the wording verbatim. Both
# name the same 74 provisions, in the same order — verified point by point — so the text
# and the operation are taken from the draft wherever it quotes one.
try:
    HG = json.load(open("proiect_hg.json"))
except FileNotFoundError:
    HG = {}
swapped = 0
for c in changes:
    d = HG.get(str(c["n"]))
    if not d: continue
    if d.get("new") and len(d["new"]) > 40:
        c["proposed"] = d["new"]; swapped += 1
    if d.get("kind"):
        c["kind"] = d["kind"]
print(f"text preluat din proiectul de act: {swapped}/{len(changes)}")

SUP = {"¹":"1","²":"2","³":"3","⁴":"4","⁵":"5"}

def art_key(txt):
    m = re.match(r"^Art\.\s*(\d+)\s*([¹²³⁴⁵])?\s*$", txt)
    return None if not m else m.group(1) + SUP.get(m.group(2) or "", "")

P, K, CAPS, SECS = [], [], [], []
art_start, cur_cap, cur_sec = {}, "", ""
for p in paras:
    t = p["t"]
    if t.startswith("CAPITOLUL"):
        k = "c"; cur_cap = t
    elif t.startswith("SECŢIUNEA") or t.startswith("SECTIUNEA"):
        k = "s"; cur_sec = t
    elif art_key(t):
        k = "a"; art_start[art_key(t)] = len(P)
    else:
        k = "p"
    P.append(t); K.append(k); CAPS.append(cur_cap); SECS.append(cur_sec)

order = sorted(art_start.items(), key=lambda kv: kv[1])
art_span = {}
for i, (ak, st) in enumerate(order):
    end = order[i+1][1] if i+1 < len(order) else len(P)
    while end-1 > st and K[end-1] in ("c", "s"):
        end -= 1
    art_span[ak] = (st, end)

NEW_ARTICLE = {"711": "71", "1891": "189"}

def targets(where):
    al, li = set(), set()
    w = re.sub(r"^.*?art\.\s*\d+\s*[¹²³⁴⁵]?", "", where) or where
    for m in re.finditer(r"alin\.\s*\(([^)]{1,4})\)(?:\s*[-–]\s*\(([^)]{1,4})\))?", w):
        al.add(m.group(1))
        if m.group(2): al.add(m.group(2))
    for m in re.finditer(r"alin\.\s*\(([^)]{1,4})\)((?:\s*[,şsi]+\s*\([^)]{1,4}\))+)", w):
        for mm in re.finditer(r"\(([^)]{1,4})\)", m.group(2)): al.add(mm.group(1))
    for m in re.finditer(r"lit\.\s*([a-zșşțţăâî]{1,2}[¹²³]?)\)?((?:\s*[-–,şsi]+\s*[a-zșşțţăâî]{1,2}[¹²³]?\))*)", w):
        li.add(m.group(1))
        for mm in re.finditer(r"([a-zșşțţăâî]{1,2}[¹²³]?)\)", m.group(2) or ""): li.add(mm.group(1))
    return {norm(x) for x in al}, {norm(x) for x in li}

def norm(s): return "".join(SUP.get(c, c) for c in s)

TRAIL = 26
prev_end = 0
out = []
for c in changes:
    a = c.get("art")
    host = NEW_ARTICLE.get(a, a)
    brand = a in NEW_ARTICLE
    if host and host in art_span:
        a0, a1 = art_span[host]
    else:
        a0 = a1 = None

    rec = {
        "n": int(c["n"]), "where": c["where"], "kind": c["kind"],
        "art": a, "current": c["current"], "proposed": c["proposed"], "nota": c["nota"],
    }
    if brand:
        rec["new"] = 1
        rec["after"] = "Art. " + host

    if a0 is None:
        # anexa nr. 1 — no text in the source document
        rec.update({"a0": -1, "a1": -1, "w0": -1, "t1": -1, "hi": [],
                    "cap": "Anexa nr. 1 — Pachetele de servicii medicale", "sec": "",
                    "wa": 0, "wf": "", "wc": ""})
        out.append(rec); continue

    # several changes can land in the same article — never run the tape backwards
    w0 = min(prev_end, a0)
    t1 = min(a1 + TRAIL, len(P))
    prev_end = max(prev_end, a1)

    hi = []
    if not brand:
        al, li = targets(c["where"])
        hi_al, hi_li = [], []
        for i in range(a0, a1):
            m = re.match(r"^\(([^)]{1,4})\)", P[i])
            if m and norm(m.group(1)) in al: hi_al.append(i); continue
            m = re.match(r"^([a-zșşțţăâî]{1,2}[¹²³]?)\)", P[i])
            if m and norm(m.group(1)) in li: hi_li.append(i)
        hi = hi_li or hi_al

    run = range(w0, a0)
    caps = [P[i] for i in run if K[i] == "c"]
    rec.update({
        "a0": a0, "a1": a1, "w0": w0, "t1": t1, "hi": hi,
        "cap": CAPS[a0], "sec": SECS[a0],
        "wa": sum(1 for i in run if K[i] == "a"),
        "wf": next((P[i] for i in reversed(range(0, a0)) if K[i] == "a"), ""),
        "wc": caps[-1] if caps else "",
    })
    out.append(rec)

THEMES = [
 {"id":"telerad","name":"Teleradiologia","color":"#7A5AF8",
  "desc":"Se introduce cadrul normativ pentru teleradiologie: listă proprie de investigații, contracte distincte, condiții de contractare și obligații de arhivare. Art. II amână aplicarea până la 1 ianuarie 2028.",
  "items":[1,2,25,26,31,32,33]},
 {"id":"program","name":"Aplicația de programări","color":"#0B7FA8",
  "desc":"Din 1 octombrie 2026, utilizarea aplicației informatice pentru gestionarea programărilor devine condiție de contractare. Prevederea apare identic în șapte capitole.",
  "items":[5,10,20,24,29,37,61]},
 {"id":"drg","name":"De la paturi la cazuri","color":"#C8102E",
  "desc":"Contractarea serviciilor spitalicești trece de la paturi la cazuri. Mecanismul de repartizare urcă din normele metodologice în contractul-cadru, iar numărul județean se stabilește de o comisie mixtă CAS–DSP.",
  "items":[38,39,41,42]},
 {"id":"douacontracte","name":"Două contracte în loc de unul","color":"#B45309",
  "desc":"Medicii din specialitățile clinice și paraclinice pot încheia două contracte în locul unuia, în cinci ipoteze. La spital, numărul maxim scade de la trei la două.",
  "items":[15,27,28,40]},
 {"id":"timp","name":"Pragul de program se reduce","color":"#0E7A4A",
  "desc":"În ambulatoriul de specialitate, programul minim scade de la 35 de ore și 5 zile pe săptămână la 17,5 ore și 3 zile.",
  "items":[17]},
 {"id":"fizio","name":"Fizioterapie și drenaj limfatic","color":"#8B5CF6",
  "desc":"Sintagma „masajul limfedemului” este înlocuită cu „drenaj limfatic manual”, iar categoriile de personal care pot acoperi norma se extind la asistenți de balneofizioterapie și licențiați în kinetoterapie.",
  "items":[3,19,21,22,23,60]},
 {"id":"contributie","name":"Contribuția personală","color":"#DB2777",
  "desc":"Contribuția personală nu mai poate fi solicitată beneficiarilor programelor naționale de sănătate. Prevederea este introdusă în două locuri, la art. 93 și la art. 101.",
  "items":[47,52]},
 {"id":"sanctiuni","name":"Raportare, cost și sancțiuni","color":"#334155",
  "desc":"Se introduc publicarea lunară a indicatorilor de performanță, transmiterea setului minim de date de cost din 2027 și interdicția aplicațiilor care distorsionează ICM, împreună cu sancțiunile aferente.",
  "items":[45,46,48,54,55,56,57,58,68]},
]
have = {r["n"] for r in out}
for t in THEMES: t["items"] = [i for i in t["items"] if i in have]

payload = {
  "title": meta[1] if len(meta) > 1 else "",
  "P": P, "K": "".join(K),
  "changes": out,
  "observations": [m for m in meta if re.match(r"^\d+\.\s", m)],
  "themes": THEMES,
  "stats": {"total": len(out),
            "add": sum(1 for r in out if r["kind"] == "add"),
            "mod": sum(1 for r in out if r["kind"] == "mod"),
            "cut": sum(1 for r in out if r["kind"] == "cut"),
            "articles": len(art_span), "paragraphs": len(P),
            "chapters": K.count("c")},
}
# ---- anexa nr. 1 ---------------------------------------------------------------------
# Its text is not in the sintact export (that is anexa nr. 2 only), so it comes from
# build_anexa1.py. The four points that touch it are anchored by hand: the draft names a
# provision, and these are the paragraphs that carry it — verified against P1 above.
#   1 → după «2.1.2. Investigații de înaltă performanță»
#   2 → «Condițiile și criteriile acordării investigațiilor paraclinice…» (Nota de la lit. E)
#   3 → «l) masajul limfedemului;»
#   4 → «1. Pacienții din statele membre ale UE…»
A1AT = {1: (368, "after"), 2: (370, None), 3: (399, None), 4: (447, None)}
try:
    a1 = json.load(open("anexa1.json"))
    payload["P1"], payload["K1"] = a1["P1"], a1["K1"]
    for r in payload["changes"]:
        if r["n"] in A1AT:
            at, mode = A1AT[r["n"]]
            r["a1at"] = at
            if mode: r["a1mode"] = mode
    print("anexa 1:", len(a1["P1"]), "paragrafe |", len(A1AT), "schimbări ancorate")
except FileNotFoundError:
    print("anexa1.json lipsește — pagina va porni direct cu anexa nr. 2")

json.dump(payload, open("story2.json", "w"), ensure_ascii=False, separators=(",", ":"))
import os
print("story2.json", os.path.getsize("story2.json"), "(was", os.path.getsize("story.json"), ")")
print("run lengths:", [r["a0"] - r["w0"] if r["w0"] >= 0 else 0 for r in out])
print("pinpointed:", sum(1 for r in out if r["hi"]), "/", sum(1 for r in out if r["a0"] >= 0))
