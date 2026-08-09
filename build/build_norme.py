"""Norme metodologice (ORDIN 1.857/441/2023) — current text + the 139 proposed changes.

The Norme body is a document of its own on legislatie.just.ro (306095-line: 300095,
current consolidation 305902), not the order page 270914 — that one is only the order.
At 30k paragraphs it is twelve times the contract, so the page renders it lazily.

The amending order (merged2.pdf) quotes only the NEW wording, so for every point the
current wording has to be located in the Norme and diffed against it. Locating is by
annex + the provision's own marker (1.1.4.2., art. 7 alin. (2), litera u) …), then the
extent of the old text is taken to be the run of paragraphs up to the next marker of
the same rank.
"""
import re, json, os, difflib, collections
from lxml import html as LH

CUR_ID = "305902"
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

# „Anexa nr. 7", „Anexa nr. 11A", and two that carry a roman tail: „Anexa nr. 23B II"
ANEXA = re.compile(r"^Anexa nr\.\s*(\d+)\s*([A-Z])?(?:\s+([IVX]{1,3}))?\s*$")

def kind_of(t):
    if ANEXA.match(t): return "x"                       # annex heading
    if re.match(r"^(CAPITOLUL|Capitolul)\b", t): return "c"
    if re.match(r"^(SEC[ŢT]IUNEA|Sec[țţ]iunea)\b", t): return "s"
    if re.match(r"^(Articolul|Art\.)\s", t): return "a"
    if re.match(r"^[A-ZȘŢ]\.\s", t) and len(t) < 140: return "s"
    return "p"

CUR = clean(raw(f"norme/{CUR_ID}.html"))
K = "".join(kind_of(t) for t in CUR)
print(f"Norme: {len(CUR)} paragrafe | {sum(len(x) for x in CUR)} caractere")

# ---- annex spans -----------------------------------------------------------------
spans = {}          # "7" / "11B" / "23B II" -> (start, end)
def anx_name(m):
    return m.group(1) + (m.group(2) or "") + ((" " + m.group(3)) if m.group(3) else "")
heads = [(i, anx_name(ANEXA.match(t))) for i, t in enumerate(CUR) if ANEXA.match(t)]
for j, (i, name) in enumerate(heads):
    end = heads[j+1][0] if j+1 < len(heads) else len(CUR)
    spans.setdefault(name, (i, end))
print("anexe găsite:", len(heads), "| distincte:", len(spans))

# ---- locate each proposed change --------------------------------------------------
def key(w):
    w = w.lower()
    for a,b in (("ş","s"),("ș","s"),("ţ","t"),("ț","t"),("ă","a"),("â","a"),("î","i")):
        w = w.replace(a,b)
    return re.sub(r"[^a-z0-9,.]", "", w)
def norm(t): return " ".join(key(w) for w in t.split()).strip()
def esc(s): return s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

CURN = [norm(t) for t in CUR]

def rank(t):
    """A crude shape for a paragraph marker, so a division can be closed at its next
    sibling rather than at the end of the annex: „1.2.3." -> ('n',3), „B." -> ('L',1)."""
    m = re.match(r"^([0-9]+(?:\.[0-9]+)*)\.", t)
    if m: return ("n", m.group(1).count(".") + 1)
    # a lettered division may stand alone on its line and may carry a number in either
    # style — „B.", „B1.", „B.2." are all siblings
    if re.match(r"^[A-ZȘŢ](?:\d+|\.\d+)?\.(\s|$)", t): return ("L", 1)
    return None

def starts(t, mark):
    """A prefix match on a whole marker: „1.1.4." must not match „1.1.4.2. …", or
    narrowing to point 1.1.4 lands inside its first subpoint and loses the rest."""
    if not t.startswith(mark): return False
    nxt = t[len(mark):len(mark)+1]
    return nxt == "" or not (nxt.isdigit() or nxt == ".")

def is_caps(t, mark):
    """A top-level division of an annex is titled in capitals — „B. PACHETUL DE
    SERVICII …" — while „B. Evaluarea periodică …" is an ordinary lettered item that
    happens to carry the same letter."""
    rest = "".join(ch for ch in t[len(mark):] if ch.isalpha())
    if len(rest) < 6: return False
    return sum(ch.isupper() for ch in rest) / len(rest) >= 0.8

def narrow(lo, hi, mark, caps=False):
    """The extent of the division that starts with `mark`, inside [lo, hi)."""
    hits = [k for k in range(lo, hi) if starts(CUR[k], mark)]
    if caps:
        hits = [k for k in hits if is_caps(CUR[k], mark)] or hits
    i = hits[0] if hits else None
    if i is None: return None
    r = rank(CUR[i])
    # close at a sibling of the same kind: a division titled in capitals ends at the
    # next capitalised one, not at the first sentence-case item that shares its rank —
    # „B. PACHETUL DE SERVICII" would otherwise end at „A. Nivelul de control …"
    opened_caps = caps and is_caps(CUR[i], mark)
    j = hi
    for k in range(i + 1, hi):
        if K[k] == "x": j = k; break                       # never cross into another annex
        if not r or rank(CUR[k]) != r: continue
        if opened_caps:
            m = re.match(r"^([A-ZȘŢ]\d?\.)\s", CUR[k])
            if not (m and is_caps(CUR[k], m.group(1))): continue
        j = k; break
    return (i, j)

def span_for(c):
    """The annex, and the chapter inside it when one is named — a hard bound."""
    w = c["where"]
    a = w["anexa"]
    if not a or a not in spans: return (0, len(CUR))
    lo, hi = spans[a]
    cap = w.get("cap")
    if cap:
        caps = [i for i in range(lo, hi)
                if re.match(rf"^(CAPITOLUL|Capitolul)\s+{cap}\b", CUR[i])]
        if caps:
            nxt = next((i for i in range(caps[0]+1, hi) if K[i] == "c"), hi)
            lo, hi = caps[0], nxt
    return (lo, hi)

def prefer_span(c, lo, hi):
    """The divisions the point walks through, as a PREFERENCE rather than a bound.

    Anexa nr. 1 of the norme repeats the same point numbering under litera A (insured)
    and litera B (uninsured), so the path is what tells points 1–5 from points 6–10.
    But a heading is not always where the run of paragraphs ends, and bounding the
    search by it lost the target outright — so the path is used only to rank candidates.
    """
    w = c["where"]
    for lit in [l for l in (w.get("lits") or []) if l[0].isupper()]:
        # the portal writes a lettered-and-numbered division both ways: „B1." and „B.2."
        forms = [lit + "."] + ([lit[0] + "." + lit[1:] + "."] if len(lit) > 1 else [])
        for f in forms:
            got = narrow(lo, hi, f, caps=True)
            if got: lo, hi = got; break
    for p in (w.get("pcts") or [])[:-1]:
        got = narrow(lo, hi, p.rstrip(".") + ".")
        if got: lo, hi = got
    return (lo, hi)

def pick(hits, c, lo, hi):
    """Among paragraphs carrying the marker, the one the point actually means."""
    if not hits: return None
    if len(hits) == 1: return hits[0]
    plo, phi = prefer_span(c, lo, hi)
    inside = [i for i in hits if plo <= i < phi]
    if len(inside) == 1: return inside[0]
    pool = inside or hits
    new = c.get("new") or ""
    if new:
        n0 = norm(new)[:200]
        return max(pool, key=lambda i: difflib.SequenceMatcher(None, n0, CURN[i][:200]).ratio())
    return pool[0]

def head_marker(c):
    """The marker the amended provision starts with, as it appears in the text."""
    w = c["where"]
    if w.get("crt"):                       # a row of a table: „nr. crt. 83", „nr. crt. 80^1"
        n = w["crt"]
        bare = n.replace("^", "")
        return [n + ".", n + " ", bare + ".", bare + " "]
    if w["pct"]:
        p = w["pct"].rstrip(".")
        return [p + ".", p]
    # „articolul 7, alineatul (1), litera b)" — the letter is the innermost division, so
    # it wins over the paragraph it sits in
    m = re.search(r"liter(?:a|ele) ([a-z])[.)]", w["text"])
    if m: return [m.group(1) + ")", m.group(1) + "."]
    if w["alin"]:
        first = re.split(r"\s*[-–,]\s*", w["alin"])[0].strip()
        return ["(" + first + ")"]
    m = re.search(r"litera ([A-Z]\d?)\b", w["text"])   # „litera A" is a division, not a point
    if m: return [m.group(1) + ".", m.group(1) + " "]
    return []

def locate(c):
    """Index of the paragraph the amendment starts at, or None."""
    lo, hi = span_for(c)
    new = c.get("new") or ""
    # a point that replaces, adds or repeals a whole annex anchors on its heading
    if c["sep"] or (c["kind"] == "cut" and not c["where"].get("pct")
                    and not c["where"].get("crt") and not c["where"]["art"]):
        a = c["where"]["anexa"]
        if a in spans: return spans[a][0]
    # a footnote insertion names the mark it follows („după textul marcat cu *16)")
    mk = c["where"].get("afterMark")
    if mk:
        m2 = re.sub(r"^\*?(\d+)\)?$", r"*\1)", mk)
        hits = [i for i in range(lo, hi) if CUR[i].lstrip().startswith(m2)]
        if hits: return hits[-1]
    # an insertion names the provision it follows; that one does exist, so anchor there
    aft = c["where"].get("after")
    if c["kind"] == "add" and aft:
        cands = [aft + ".", aft + " ", "(" + aft + ")", aft.replace("^", "") + "."]
        hits = [i for i in range(lo, hi) if any(starts(CUR[i], m) for m in cands)]
        if not hits:
            # the PDF flattens superscripts inconsistently — „80^1" keeps the caret,
            # „95^1" arrives as „951". Try the caret form, then the plain number.
            alt = [re.sub(r"(\d+)(\d)$", r"\1^\2", aft)] if "^" not in aft else []
            alt.append(aft.split("^")[0] if "^" in aft else re.sub(r"\d$", "", aft))
            for a in alt:
                hits = [i for i in range(lo, hi) if starts(CUR[i], a + ".")]
                if hits: break
        got = pick(hits, c, lo, hi)
        if got is not None: return got
    # 1. the new wording usually opens with the provision's own marker, and the old
    #    text opens with the same one — try that first inside the annex
    marks = head_marker(c)
    if c["where"]["art"]:
        art = c["where"]["art"]
        for i in range(lo, hi):
            if re.match(rf"^(Articolul|Art\.)\s+{re.escape(art)}\b", CUR[i]):
                if not marks: return i
                for j in range(i, min(i + 60, hi)):
                    if any(CUR[j].startswith(m) for m in marks): return j
                return i
    def by_text(lo, hi, floor):
        """The paragraph whose opening reads most like the new wording."""
        if not new: return None
        n0 = norm(new)[:220]
        best, bs = None, 0.0
        for i in range(lo, hi):
            if len(CURN[i]) < 20: continue
            s = difflib.SequenceMatcher(None, n0, CURN[i][:220]).quick_ratio()
            if s > bs: bs, best = s, i
        if best is None: return None
        return best if difflib.SequenceMatcher(None, n0, CURN[best][:220]).ratio() >= floor else None

    if marks:
        hits = [i for i in range(lo, hi) if any(starts(CUR[i], m) for m in marks)]
        got = pick(hits, c, lo, hi)
        if got is not None:
            # a marker match that reads nothing like the new wording is the wrong one —
            # the notes under a table all sit below „1.", so „1." finds the table instead
            if new and len(norm(new)) > 60:
                r = difflib.SequenceMatcher(None, norm(new)[:220], CURN[got][:220]).ratio()
                if r < 0.34:
                    plo, phi = prefer_span(c, lo, hi)   # stay inside the named division
                    alt = by_text(plo, phi, 0.45)
                    if alt is not None: return alt
            return got
    # 2. otherwise match the opening of the new wording against the text
    return by_text(lo, hi, 0.55)

def extent(c, at):
    """How many paragraphs the amended provision covers, from `at`."""
    lo, hi = span_for(c)
    new = c.get("new") or ""
    if not new: return 1
    target = len(norm(new))
    acc, n = 0, 0
    while at + n < hi and n < 80:
        acc += len(CURN[at + n]) + 1
        n += 1
        if acc >= target * 0.92: break
    return max(1, n)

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
    return " ".join("<del>"+esc(" ".join(ws))+"</del>" if op=="-" else
                    "<ins>"+esc(" ".join(ws))+"</ins>" if op=="+" else esc(" ".join(ws))
                    for op,ws in groups)

CH = json.load(open("norme_changes.json"))
out, stats = [], collections.Counter()
for c in CH:
    at = locate(c)
    rec = {"n": c["n"], "kind": c["kind"], "head": c["head"], "sep": c["sep"],
           "anexa": c["where"]["anexa"], "new": c["new"]}
    if at is None:
        rec["at"] = None; stats["nelocalizat"] += 1
    else:
        rec["at"] = at
        rec["len"] = extent(c, at) if c["kind"] != "add" else 0
        # If the paragraph we landed on reads nothing like the new wording, the anchor is
        # a guess. Striking 62 paragraphs of an unrelated table on the strength of a
        # guess would misrepresent the act, so show the new text alone and say so.
        if rec["len"] and c["new"]:
            # probe over a window the size of the new wording, not over the estimated
            # extent — a short estimate would fail an anchor that is in fact correct
            probe, acc, j = [], 0, at
            while j < len(CUR) and acc < len(c["new"]) and j - at < 60:
                probe.append(CUR[j]); acc += len(CUR[j]) + 1; j += 1
            sim = difflib.SequenceMatcher(None, norm(c["new"])[:600],
                                          norm(" ".join(probe))[:600]).ratio()
            # A substantial rewrite scores low against its own provision, so a low score
            # alone means little. What must not happen is a long strike on a poor match:
            # that is the case where the page would deny text the act still contains.
            # …unless the provision's own opening line matches, which identifies it even
            # when everything after it was rewritten
            head_sim = difflib.SequenceMatcher(None, norm(c["new"])[:80], CURN[at][:80]).ratio()
            if sim < 0.15 and head_sim < 0.6 and rec["len"] >= 4:
                rec["len"] = 0; rec["weak"] = True; stats["ancoră slabă"] += 1
        if c["kind"] == "mod" and c["new"] and rec["len"]:
            old = " ".join(CUR[at:at+rec["len"]])
            ops = word_ops(old, c["new"])
            d = sum(1 for o,_ in ops if o=="-"); a = sum(1 for o,_ in ops if o=="+")
            k = sum(1 for o,_ in ops if o==" ")
            if (d+a) and d/max(1,d+k) < .55 and (d+a)/max(1,d+a+k) < .8:
                rec["html"] = render(ops); stats["redline"] += 1
            else:
                stats["bloc"] += 1
        stats["localizat"] += 1

    out.append(rec)

json.dump({"P": CUR, "K": K, "changes": out,
           "spans": {k: list(v) for k, v in spans.items()}},
          open("norme.json","w"), ensure_ascii=False, separators=(",",":"))

print("localizare:", dict(stats))
print("nelocalizate:", [c["n"] for c in out if c["at"] is None])
print("norme.json", os.path.getsize("norme.json"))
