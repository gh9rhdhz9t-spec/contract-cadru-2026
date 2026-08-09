import re, json, sys
from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
path = "tabel/word/document.xml"
tree = etree.parse(path)
root = tree.getroot()
body = root.find(W+"body")

def run_fmt(r):
    rpr = r.find(W+"rPr")
    f = {}
    if rpr is None: return f
    c = rpr.find(W+"color")
    if c is not None: f["color"] = c.get(W+"val")
    h = rpr.find(W+"highlight")
    if h is not None: f["hl"] = h.get(W+"val")
    sh = rpr.find(W+"shd")
    if sh is not None: f["shd"] = sh.get(W+"fill")
    if rpr.find(W+"b") is not None: f["b"] = 1
    if rpr.find(W+"i") is not None: f["i"] = 1
    u = rpr.find(W+"u")
    if u is not None: f["u"] = u.get(W+"val")
    st = rpr.find(W+"strike")
    if st is not None: f["strike"] = 1
    return f

def para_runs(p):
    out = []
    for r in p.iter(W+"r"):
        txt = "".join(t.text or "" for t in r.iter(W+"t"))
        if r.find(W+"tab") is not None: txt = "\t"+txt
        if not txt: continue
        out.append((txt, run_fmt(r)))
    # merge adjacent same-fmt
    merged = []
    for txt, f in out:
        if merged and merged[-1][1] == f:
            merged[-1][0] += txt
        else:
            merged.append([txt, f])
    return merged

def para_shd(p):
    ppr = p.find(W+"pPr")
    if ppr is None: return None
    sh = ppr.find(W+"shd")
    return sh.get(W+"fill") if sh is not None else None

def cell_shd(tc):
    pr = tc.find(W+"tcPr")
    if pr is None: return None
    sh = pr.find(W+"shd")
    return sh.get(W+"fill") if sh is not None else None

result = []
for el in body:
    if el.tag == W+"p":
        rs = para_runs(el)
        if rs:
            result.append({"type":"p","shd":para_shd(el),"runs":rs})
    elif el.tag == W+"tbl":
        rows = []
        for tr in el.findall(W+"tr"):
            cells = []
            for tc in tr.findall(W+"tc"):
                paras = []
                for p in tc.findall(W+"p"):
                    rs = para_runs(p)
                    paras.append({"shd":para_shd(p),"runs":rs})
                cells.append({"shd":cell_shd(tc),"paras":paras})
            rows.append(cells)
        result.append({"type":"tbl","rows":rows})

json.dump(result, open("tabel.json","w"), ensure_ascii=False, indent=1)
print("blocks", len(result))
for b in result:
    if b["type"]=="tbl":
        print("TABLE rows:", len(b["rows"]), "cols:", [len(r) for r in b["rows"][:3]])
