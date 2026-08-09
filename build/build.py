"""Build the two „schimbări propuse" pages: one per act.

The contract and the norme are separate documents amended by separate acts, so they get
separate pages; `template.html` renders whichever body it is handed, keyed by MODE.
"""
import os, json

OUT = os.path.expanduser("~/Projects/contract-cadru-74-miscari")
tpl = open("template.html", encoding="utf-8").read()
assert "__DATA__" in tpl

def write(name, data):
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    p = os.path.join(OUT, name)
    open(p, "w", encoding="utf-8").write(tpl.replace("__DATA__", payload))
    return os.path.getsize(p)

# ---- contract: anexa nr. 1 + anexa nr. 2, with the 74 proposed changes ---------------
con = json.load(open("story2.json", encoding="utf-8"))
con["MODE"], con["PAGE"] = "contract", "schimbari"
n1 = write("index.html", con)

# ---- norme: the 51 annexes, with the 139 points of the amending order ----------------
nor = json.load(open("norme.json", encoding="utf-8"))
ref = json.load(open("referat.json", encoding="utf-8"))
nrm = {"MODE": "norme", "PAGE": "schimbari",
       "PN": nor["P"], "KN": nor["K"], "NCH": nor["changes"], "REF": ref["byChange"]}
n2 = write("norme.html", nrm)

print(f"index.html {n1:>9,}  | contract {len(con['P'])} + anexa 1 {len(con.get('P1', []))} "
      f"paragrafe, {len(con['changes'])} schimbări")
print(f"norme.html {n2:>9,}  | norme {len(nor['P'])} paragrafe, {len(nor['changes'])} schimbări")
