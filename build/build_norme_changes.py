"""The 139 proposed amendments to the Norme metodologice, from merged2.pdf.

Unlike the CNAS comparison table, this source is an *amending order*: each point
names the provision and gives only the new wording. The current wording therefore
has to be found in the Norme themselves (build_norme.py) and diffed against it.
"""
import re, json, os

RAW = open("merged2.txt", encoding="utf-8").read()

# The running page number sits on a line of its own and lands in the middle of a quoted
# provision („să elibereze 46 medicamentele"). Drop it per page, matching only the
# number that page actually carries — a blanket „lone number" rule would eat the prices
# and codes that legitimately stand alone in the tables.
def strip_folio(pages):
    out = []
    for i, pg in enumerate(pages, 1):
        out.append(re.sub(rf"^[ \t]*{i}[ \t]*$\n?", "", pg, flags=re.M))
    return out

TXT = "\n".join(strip_folio(RAW.split("\f")))

def tidy(s):
    s = s.replace(" ", " ")
    # the PDF breaks words across a soft line wrap with a stray space ("măsura rea")
    s = re.sub(r"[ \t]*\n[ \t]*", " ", s)
    s = re.sub(r"\s{2,}", " ", s)
    return s.strip()

# layout mode indents to mimic justification, so the leading run can be wide
HEAD = re.compile(r"^\s*(\d{1,3})\.\s+((?:În|La|Anexa|Titlul|După)\b.*?)$", re.M)

heads = []
want = 1
for m in HEAD.finditer(TXT):
    n = int(m.group(1))
    if n == want:
        heads.append((n, m.start(), m.end()))
        want += 1
assert heads[-1][0] == 139, heads[-1][0]

# Art. II onwards is the order's own closing, not an amendment
end_all = len(TXT)
m = re.search(r"^\s*Art\.\s*II\b", TXT[heads[-1][1]:], re.M)
if m:
    end_all = heads[-1][1] + m.start()

KINDS = [
    (r"se abrog[ăa]", "cut"),
    (r"se introduc|se introduce", "add"),
    (r"se modific[ăa] (?:şi|și) (?:va|vor) avea", "mod"),
    (r"se completeaz[ăa]", "add"),
    (r"se înlocuie(?:ş|ș)te|se înlocuiesc", "mod"),
    (r"se elimin[ăa]", "cut"),
]

def kind_of(head):
    for rx, k in KINDS:
        if re.search(rx, head):
            return k
    return "mod"

def quoted(seg):
    """The new wording, between the opening quote and its closing ”.

    The order mixes conventions: ,, and „ open most points, but a handful (20, 121,
    128, 132) open with ” itself. So take whichever quote mark comes first, then close
    at the LAST ” — the quoted text may contain quotes of its own (accesoriul ”mască”).
    """
    m = re.search(r'(,,|„|“|”)', seg)
    if not m:
        return None
    body = seg[m.end():]
    ends = [mm.start() for mm in re.finditer(r'(?:”|’’|\'\')', body)]
    return body[:ends[-1]] if ends else body

def where_of(head):
    """anexa / literă / punct / articol, for the label and for locating the target."""
    h = re.sub(r"\s+", " ", head)
    # the annex letter is part of its name and is written detached: „anexa nr. 11 A",
    # and two annexes carry a roman tail on top of that ("anexa nr. 23 B II")
    anx = re.search(r"anex(?:a|ele) nr\.\s*(\d+)\s*([A-Z])?(?:\s+([IVX]{1,3}))?\b", h, re.I)
    art = re.search(r"articolul (\d+[¹²³\d]*)", h)
    # a point can name an outer and an inner one („punctul 1.7 … punctul 5") — the
    # innermost is the target
    pcts = re.findall(r"(?:punctul|pct\.) ([\d.]+[a-z]?)", h)
    pct = re.match(r"(.*)", pcts[-1]) if pcts else None
    spct = re.search(r"subpunct(?:ul|ele) ([\d.]+)", h)
    # every division the point walks through, in the order it names them — the norme
    # repeat the same numbering under litera A and litera B, so the path is what
    # distinguishes them
    lits = re.findall(r"liter(?:a|ele) ([A-Za-z]\d?)\b", h)
    lit = re.search(r"(?:la )?litera ([A-Za-z]\d?)\b", h)
    alin = re.search(r"alineat(?:ul|ele) \(([^)]+)\)", h)
    crt = re.search(r"nr\. crt\. (\d+(?:\^?\d)?)", h)
    cap = re.search(r"[Cc]apitolul ([IVX]+)", h)
    # „după punctul 63 se introduce …" — the new marker does not exist in the text yet,
    # so an insertion has to be anchored on the provision it follows
    aft = re.search(r"[Dd]up[ăa] (?:punctul|pct\.|nr\. crt\.|alineatul|alin\.|articolul|art\.|litera|lit\.)\s*"
                    r"\(?([\w.^¹²³]+?)\)?[,\s]", h)
    # „după textul marcat cu «*16)» din NOTA 1" — a footnote, addressed by its own mark
    marked = re.search(r"textul marcat cu\s*[“„\"']?\s*(\*?\d+\)?)", h)
    return {
        "anexa": (anx.group(1) + (anx.group(2) or "") +
                  ((" " + anx.group(3)) if anx.group(2) and anx.group(3) else "")) if anx else None,
        "crt": crt.group(1) if crt else None,
        "lits": lits,
        "pcts": pcts,
        "after": (aft.group(1).rstrip(".") if aft else None),
        "afterMark": marked.group(1) if marked else None,
        "cap": cap.group(1) if cap else None,
        "art": art.group(1) if art else None,
        "pct": (spct or pct).group(1) if (spct or pct) else None,
        "lit": lit.group(1) if lit else None,
        "alin": alin.group(1) if alin else None,
        "text": h.rstrip(": "),
    }

out = []
for i, (n, s, e) in enumerate(heads):
    stop = heads[i+1][1] if i+1 < len(heads) else end_all
    head = tidy(TXT[s:e])
    body = TXT[e:stop]
    head_full = head
    # the header can wrap onto the next lines, up to "cuprins:" / "se abrogă."
    # the instruction ends at „…cuprins:", „…după cum urmează:" or „…se abrogă."
    m = re.search(r"(cuprins\s*:|se abrog[ăa]\s*\.|dup[ăa] cum urmeaz[ăa]\s*:)",
                  tidy(TXT[s:stop])[:900])
    if m:
        head_full = tidy(TXT[s:stop])[:m.end()]
        body = tidy(TXT[s:stop])[m.end():]
    else:
        body = tidy(body)

    k = kind_of(head_full)
    # six points replace or add a whole annex, supplied as an annex to the order itself
    # rather than quoted in place — there is no wording to diff, only a pointer
    # look past head_full: point 71's pointer wraps onto the next line
    sep = bool(re.search(r"(redat[ăe]|se înlocuie(?:ş|ș)te cu) (?:în )?anexa nr\. \d+",
                         tidy(TXT[s:stop])[:400]))
    q = None if (k == "cut" or sep) else quoted(body)
    out.append({
        "n": n,
        "head": re.sub(r"\s+", " ", head_full).strip(),
        "kind": k,
        "sep": sep,
        "where": where_of(head_full),
        "new": tidy(q) if q else None,
    })

json.dump(out, open("norme_changes.json", "w"), ensure_ascii=False, separators=(",", ":"))

import collections
print("puncte:", len(out))
print("operațiuni:", dict(collections.Counter(c["kind"] for c in out)))
print("fără text nou:", [c["n"] for c in out if not c["new"] and c["kind"] != "cut" and not c["sep"]])
print("anexe întregi (trimit la anexa ordinului):", [c["n"] for c in out if c["sep"]])
print("pe anexe:", dict(collections.Counter(c["where"]["anexa"] for c in out)))
print("lungime medie text nou:", int(sum(len(c["new"] or "") for c in out)/len(out)))
print()
for c in out[:3] + out[-2:]:
    print(c["n"], "|", c["kind"], "|", c["head"][:110])
    print("   →", (c["new"] or "")[:160].replace("\n", " "))
print("\nnorme_changes.json", os.path.getsize("norme_changes.json"))
