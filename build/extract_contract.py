import json, re
from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
tree = etree.parse("contract/word/document.xml")
body = tree.getroot().find(W+"body")

def run_text(r):
    """Skip runs the source struck through: those are superseded wording kept for
    reference, and concatenating them with the replacement corrupts the text
    (e.g. '10' + '5' -> '105' where the act actually says 5)."""
    rpr = r.find(W+"rPr")
    if rpr is not None and rpr.find(W+"strike") is not None:
        return ""
    return "".join(t.text or "" for t in r.iter(W+"t"))

paras = []
for p in body.iter(W+"p"):
    txt = "".join(run_text(r) for r in p.iter(W+"r"))   # iter: runs can be nested
    txt = txt.replace("\xa0", " ").strip()
    if txt:
        # style
        ppr = p.find(W+"pPr")
        st = None
        if ppr is not None:
            ps = ppr.find(W+"pStyle")
            if ps is not None: st = ps.get(W+"val")
        b = any(r.find(W+"rPr") is not None and r.find(W+"rPr").find(W+"b") is not None for r in p.findall(W+"r"))
        paras.append({"t": txt, "s": st, "b": b})

print("paras:", len(paras))
json.dump(paras, open("contract_paras.json","w"), ensure_ascii=False)
for p in paras[:60]:
    print(repr(p["t"][:120]), p["s"], p["b"])
