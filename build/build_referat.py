"""The referat de aprobare at the end of merged2.pdf, attached to the points it explains.

Unlike the contract's comparison table — where every row carried its own nota de
fundamentare — the referat is written as continuous prose, grouped by care area
(„În asistența medicală primară", „…spitalicească", „Alte reglementări"). Nothing in it
names a point number. So each justification paragraph has to be matched to the amendment
it argues for, by the wording the two have in common.

Scoring is IDF-weighted term overlap over the 139 points: terms that appear in few of
them (KDIGO, limfedem, cost-volum, VSH) carry the match; boilerplate carries nothing.
A paragraph may explain several points, and many points have no paragraph at all — the
referat argues the substantial changes, not the drafting ones.
"""
import re, json, os, math, collections

RAW = "\n".join(open("merged2.txt", encoding="utf-8").read().split("\f"))
REF = RAW[RAW.index("REFERAT"):]

# the referat restarts its own page numbering, so the folio is a lone 1–3 digit line
REF = re.sub(r"^[ \t]*\d{1,3}[ \t]*$\n?", "", REF, flags=re.M)

def tidy(s):
    s = re.sub(r"\s{2,}", " ", s.replace("\xa0", " ")).strip()
    # the care-area headings are bulleted with a Wingdings glyph that survives extraction
    # as a private-use codepoint, which is what hid every heading but the last
    return re.sub(r"^[-•·▪◦]\s*", "", s).strip()

# a paragraph starts on an indented line; its continuations sit flush left
paras, cur = [], []
for line in REF.split("\n"):
    if not line.strip():
        if cur: paras.append(tidy(" ".join(cur))); cur = []
        continue
    indent = len(line) - len(line.lstrip())
    if indent >= 2 and cur:
        paras.append(tidy(" ".join(cur))); cur = []
    cur.append(line.strip())
if cur: paras.append(tidy(" ".join(cur)))

HEAD = re.compile(r"^(În\s|Alte reglementări$)")
def is_head(t):
    return len(t) < 110 and not t.endswith((".", ",", ";", ":")) and bool(HEAD.match(t))

# drop the preamble: everything before the first care-area heading is the legal basis
first = next((i for i, t in enumerate(paras) if is_head(t)), 0)
body = paras[first:]

sections, sec = [], None
for t in body:
    if is_head(t):
        sec = {"name": t, "items": []}
        sections.append(sec)
    elif sec is not None and len(t) > 90:      # a real argument, not a stray fragment
        sec["items"].append(t)

items = [(s["name"], t) for s in sections for t in s["items"]]
print("secțiuni:", len(sections), "| paragrafe de motivare:", len(items))
for s in sections:
    print(f"  {len(s['items']):>3}  {s['name'][:80]}")

# ---- match each point to the paragraph that argues for it --------------------------
CH = json.load(open("norme.json", encoding="utf-8"))["changes"]

def terms(t):
    t = t.lower()
    for a, b in (("ş","s"),("ș","s"),("ţ","t"),("ț","t"),("ă","a"),("â","a"),("î","i")):
        t = t.replace(a, b)
    return set(w for w in re.findall(r"[a-z0-9]{5,}", t))

CHT = [terms((c.get("new") or "") + " " + c["head"]) for c in CH]
df = collections.Counter()
for s in CHT: df.update(s)
NC = len(CH)
idf = {w: math.log(NC / df[w]) for w in df}

def score(pt, ct):
    """Cosine over IDF weights — symmetric, so a long paragraph cannot win a point just
    by containing many words. Normalising by the point alone let the referat's longest
    paragraphs attach themselves to provisions they had nothing to do with."""
    common = pt & ct
    if not common: return 0.0
    num = sum(idf.get(w, 0) ** 2 for w in common)
    da = math.sqrt(sum(idf.get(w, 0) ** 2 for w in pt) or 1)
    db = math.sqrt(sum(idf.get(w, 0) ** 2 for w in ct) or 1)
    return num / (da * db)

ITEMS = [(nm, tx, terms(tx)) for nm, tx in items]

# Tuned by reading the matches at the edges. Below ~0.32 a paragraph starts winning on
# ordinary vocabulary — „medicii", „clinice", „contractuală" — and lands on a provision
# about something else; the referat argues the substantial changes only, so leaving the
# drafting ones unannotated is the correct outcome, not a gap to be filled.
MIN, MARGIN = 0.32, 1.25

out, hit = {}, 0
for i, c in enumerate(CH):
    ranked = sorted(((score(pt, CHT[i]), j) for j, (_, _, pt) in enumerate(ITEMS)),
                    reverse=True)
    bs, best = ranked[0]
    runner = ranked[1][0] if len(ranked) > 1 else 0.0
    if bs >= MIN and (runner <= 0 or bs >= runner * MARGIN):
        nm, tx, _ = ITEMS[best]
        out[str(c["n"])] = {"sec": nm, "text": tx, "score": round(bs, 3), "item": best}
        hit += 1

json.dump({"sections": [{"name": s["name"], "n": len(s["items"])} for s in sections],
           "items": [{"sec": nm, "text": tx} for nm, tx in items],
           "byChange": out},
          open("referat.json", "w"), ensure_ascii=False, separators=(",", ":"))

used = len(set(v["item"] for v in out.values()))
print(f"\npuncte cu motivare: {hit}/{len(CH)} | paragrafe folosite: {used}/{len(ITEMS)}")
print("referat.json", os.path.getsize("referat.json"))
