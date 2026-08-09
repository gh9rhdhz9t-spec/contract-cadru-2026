"""Check the 74 changes against the draft act itself.

They were built from CNAS's comparison table; `Proiect-HG_521_2023-3.pdf` is the draft
hotărâre. The table is a reading aid, the draft is the act — so the draft decides.
Compares three things per point: which provision it touches, what operation it performs,
and the wording it proposes.
"""
import re, json, difflib, collections

pages = open("proiect_hg.txt", encoding="utf-8").read().split("\f")
TXT = "\n".join(re.sub(rf"^[ \t]*{i}[ \t]*$\n?", "", pg, flags=re.M)
                for i, pg in enumerate(pages, 1))

def tidy(s):
    return re.sub(r"\s{2,}", " ", s.replace("\xa0", " ").replace("\n", " ")).strip()

HEAD = re.compile(r"^\s*(\d{1,3})\.\s+((?:În|La|Anexa|Titlul|După)\b.*?)$", re.M)
heads, want = [], 1
for m in HEAD.finditer(TXT):
    if int(m.group(1)) == want:
        heads.append((want, m.start(), m.end())); want += 1
assert heads[-1][0] == 74, heads[-1][0]

end = len(TXT)
m = re.search(r"^\s*Art\.\s*II\b", TXT[heads[-1][1]:], re.M)
if m: end = heads[-1][1] + m.start()

def quoted(seg):
    m = re.search(r"(,,|„|“|”)", seg)
    if not m: return None
    body = seg[m.end():]
    ends = [x.start() for x in re.finditer(r"(?:”|’’|'')", body)]
    return body[:ends[-1]] if ends else body

KINDS = [(r"se abrog[ăa]|se elimin[ăa]", "cut"),
         (r"se introduc|se introduce|se adaug[ăa]|se completeaz[ăa]", "add"),
         (r"se modific[ăa]", "mod")]

PDF = {}
for i, (n, s, e) in enumerate(heads):
    stop = heads[i+1][1] if i+1 < len(heads) else end
    seg = tidy(TXT[s:stop])
    m = re.search(r"(cuprins\s*:|se abrog[ăa]\s*\.|dup[ăa] cum urmeaz[ăa]\s*:)", seg[:900])
    head = seg[:m.end()] if m else seg[:260]
    kind = next((k for rx, k in KINDS if re.search(rx, head)), "mod")
    PDF[n] = {"head": head, "kind": kind,
              "new": tidy(quoted(seg[m.end():]) or "") if m else ""}

MINE = {c["n"]: c for c in json.load(open("story2.json", encoding="utf-8"))["changes"]}

def norm(t):
    t = (t or "").lower()
    for a, b in (("ş","s"),("ș","s"),("ţ","t"),("ț","t"),("ă","a"),("â","a"),("î","i"),
                 ("¹","1"),("²","2"),("³","3")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9]+", " ", t).strip()

def target(head):
    """(anexa, articol, alineat, literă, punct) as named by the draft."""
    h = norm(head)
    g = lambda rx: (re.search(rx, h).group(1) if re.search(rx, h) else None)
    return (g(r"anexa nr (\d+)"), g(r"articolul (\d+)"), g(r"alineat(?:ul|ele) (\d+)"),
            g(r"liter(?:a|ele) ([a-z])\b"), g(r"punctul ([\d.]+)"))

bad_t, bad_k, bad_x = [], [], []
for n in range(1, 75):
    p, mine = PDF[n], MINE[n]
    tp, tm = target(p["head"]), target(mine["where"])
    # compare only the fields the draft names
    for k, (a, b) in enumerate(zip(tp, tm)):
        if a and b and a != b:
            bad_t.append((n, "anexa art alin lit pct".split()[k], a, b)); break
    if p["kind"] != mine["kind"]:
        bad_k.append((n, p["kind"], mine["kind"]))
    if p["new"] and mine.get("proposed"):
        r = difflib.SequenceMatcher(None, norm(p["new"])[:600], norm(mine["proposed"])[:600]).ratio()
        if r < 0.75: bad_x.append((n, round(r, 2)))

print(f"puncte: {len(PDF)} în proiect, {len(MINE)} în pagină")
print(f"\nprovizia vizată — nepotriviri: {len(bad_t)}")
for n, f, a, b in bad_t: print(f"   nr. {n}: proiectul spune {f}={a}, pagina {f}={b}")
print(f"\noperațiunea — nepotriviri: {len(bad_k)}")
for n, a, b in bad_k: print(f"   nr. {n}: proiect={a}, pagină={b}")
print(f"\ntextul propus — sub 0.75 similaritate: {len(bad_x)}")
for n, r in sorted(bad_x, key=lambda x: x[1]): print(f"   nr. {n}: {r}")
print("\noperațiuni în proiect:", dict(collections.Counter(v["kind"] for v in PDF.values())))
print("operațiuni în pagină: ", dict(collections.Counter(v["kind"] for v in MINE.values())))

json.dump({str(n): PDF[n] for n in PDF}, open("proiect_hg.json", "w"),
          ensure_ascii=False, separators=(",", ":"))
