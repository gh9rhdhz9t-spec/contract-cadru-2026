import json, re

ch = json.load(open("changes.json"))

def anchor(where):
    """Return (anexa, art_number_str or None)."""
    an = 2 if "Anexa nr. 2" in where else (1 if "Anexa nr. 1" in where else None)
    m = re.search(r"art\.\s*(\d+)\s*([¹²³⁴⁵])?", where)
    if not m:
        return an, None
    n = m.group(1)
    sup = m.group(2)
    if sup:
        n = n + {"¹":"1","²":"2","³":"3","⁴":"4","⁵":"5"}[sup]
    return an, n

ADD_PAT = re.compile(r"nou[ăiî]?\s+(alin|lit|art)|noi\s+(alin|lit)|nou\s+(alin|art)|se introduce|se adaug|se completeaz", re.I)
CUT_PAT = re.compile(r"se elimin|se scoate|eliminarea", re.I)

for c in ch:
    an, art = anchor(c["where"])
    c["anexa"] = an
    c["art"] = art
    w, p = c["where"], c["proposed"]
    blob = w + " " + p
    add = bool(ADD_PAT.search(w)) or bool(re.search(r"se introduce|nou[ăl]?", w, re.I))
    cut = bool(CUT_PAT.search(blob))
    if cut and not re.search(r"nou[ăiî]?\s+(alin|lit)|noi\s+(alin|lit)|nou\s+(alin)", w, re.I):
        c["kind"] = "cut"
    elif ADD_PAT.search(w):
        c["kind"] = "add"
    else:
        c["kind"] = "mod"

import collections
print(collections.Counter(c["kind"] for c in ch))
for c in ch:
    print(c["n"], c["kind"], "| anexa", c["anexa"], "| art", c["art"], "|", c["where"][:85])
json.dump(ch, open("changes2.json","w"), ensure_ascii=False, indent=1)
