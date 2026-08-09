"""Generate the two „istoric consolidări" pages from template.html, so no page drifts.

A history page is the same document plus a second layer: every paragraph that a past
consolidation introduced or rewrote carries its date in the right margin, and picking a
version from the bar paints that version's text blue. One page per act — the contract and
the norme are amended by different acts, on different dates.
"""
import json, os

tpl = open("template.html", encoding="utf-8").read()
def sub(a, b):
    global tpl
    assert a in tpl, "MISS: " + a[:90]
    tpl = tpl.replace(a, b, 1)

# the page nav and the title are set from MODE/PAGE by the template itself

# ---------------------------------------------------------------- extra styles
sub("/* ══════════════ CHROME ══════════════ */", """
/* ══════════════ HISTORY LAYER ══════════════ */
:root{--blue:#1D4ED8; --blueSoft:rgba(29,78,216,.10)}
@media (prefers-color-scheme:dark){ :root{--blue:#7AA2FF; --blueSoft:rgba(122,162,255,.16)} }
:root[data-theme="dark"]{--blue:#7AA2FF; --blueSoft:rgba(122,162,255,.16)}
:root[data-theme="light"]{--blue:#1D4ED8; --blueSoft:rgba(29,78,216,.10)}

/* Past consolidations use the same colour code as the proposed changes but a
   deliberately different treatment: dashed rules and a whisper of tint, versus the
   solid filled blocks of the project. */
.hd{color:var(--redInk);opacity:.75;text-decoration:line-through;
  text-decoration-style:dashed;text-decoration-thickness:1px;text-underline-offset:2px}
.hi{color:var(--greenInk);border-bottom:1.5px dashed var(--greenInk);padding-bottom:1px}
.hrow{padding:11px 14px 3px;margin:0 -14px 13px -17px;border-left:3px dashed transparent}
.hrow>p{margin-bottom:8px}
.hrow.newp{border-left-color:var(--greenInk);
  background:color-mix(in srgb,var(--greenInk) 6%,transparent)}
.hrow.modp{border-left-color:var(--redInk);
  background:color-mix(in srgb,var(--redInk) 5%,transparent)}
/* the same label the project blocks carry, but with an outlined badge */
.hlab{display:flex;align-items:center;gap:9px;margin-bottom:9px;
  font-family:var(--sans);font-size:9.5px;letter-spacing:.15em;text-transform:uppercase;
  font-weight:700;color:var(--greenInk)}
.hrow.modp .hlab{color:var(--redInk)}
.hsig{width:16px;height:16px;border:1.5px dashed currentColor;
  display:grid;place-items:center;font-size:11px;line-height:1;letter-spacing:0;flex:none}

/* the date a paragraph entered the contract, in the right-hand margin */
.hrow{position:relative}
.vstamp{position:absolute;left:calc(100% + 30px);top:10px;width:150px;
  display:flex;flex-direction:column;gap:3px}
.vline{display:block;font-family:var(--sans);font-size:10px;font-weight:700;
  letter-spacing:.05em;color:var(--mut);opacity:.5;cursor:pointer;white-space:nowrap;
  border-left:2px solid transparent;padding-left:7px;transition:opacity .2s,color .2s}
.vline i{display:block;font-style:normal;font-weight:600;letter-spacing:0;opacity:.85}
.vline:hover{opacity:.9}
.vline.cur{opacity:1;color:var(--ink);border-left-color:currentColor}
.hrow.modp .vline.cur{color:var(--redInk)}
.hrow.newp .vline.cur{color:var(--greenInk)}
.hrow.on .vline.cur{color:var(--blue)}
.hrow.multi .vstamp::before{content:attr(data-n) " consolidări";display:block;
  font-family:var(--sans);font-size:9px;letter-spacing:.14em;text-transform:uppercase;
  color:var(--mut);opacity:.7;margin-bottom:2px}
.hrow.on{background:var(--blueSoft)!important;border-left-color:var(--blue)!important;
  border-left-style:solid}
.dcol.picked .hrow:not(.on){opacity:.45}
.dcol.picked .hrow:not(.on) .vstamp{opacity:.25}
@media (max-width:1300px){
  .vstamp{position:static;width:auto;flex-direction:row;flex-wrap:wrap;gap:10px;margin-bottom:6px}
  .vline i{display:inline;margin-left:5px}
}

/* the version bar */
.vbar{position:sticky;top:0;z-index:30;background:var(--bg);
  border-bottom:1px solid var(--line);padding:10px 0;margin-bottom:26px}
.vbarin{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.vbar b{font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--mut);
  font-weight:700;margin-right:6px}
.vchip{border:1px solid var(--line);background:var(--card);color:var(--ink);font:inherit;
  font-size:11.5px;padding:7px 11px;cursor:pointer;white-space:nowrap;
  font-variant-numeric:tabular-nums}
.vchip:hover{background:var(--grey)}
.vchip.sel{background:var(--blue);border-color:var(--blue);color:#fff}
.vchip i{font-style:normal;opacity:.6;margin-left:6px}
.vchip.sel i{opacity:.85}
/* consolidations whose changes fall outside anexa nr. 2 have nothing to light up */
.vchip.empty,.vitem.empty{opacity:.4;cursor:default}
.vchip.empty:hover,.vitem.empty:hover{background:var(--card)}

/* the version list on the opening screen */
.vlist{display:flex;flex-direction:column;gap:5px}
.vitem{display:grid;grid-template-columns:1fr auto;gap:14px;align-items:baseline;
  background:var(--card);border:1px solid var(--line);padding:clamp(7px,1vh,11px) 15px;box-shadow:inset 4px 0 0 var(--blue);cursor:pointer}
.vitem:hover{background:var(--grey)}
.vitem b{font-size:13.5px;font-variant-numeric:tabular-nums}
.vitem span{font-size:11px;color:var(--mut);white-space:nowrap}

/* ══════════════ CHROME ══════════════ */""")

# ---------------------------------------------------------------- opening screen
sub("""      <div class="tkick">Grupare tematică</div>
      <div class="tlist" id="themes"></div>""",
"""      <div class="tkick">Istoric consolidări · alege o versiune</div>
      <div class="vlist" id="vlist"></div>""")

sub("""      <div class="kicker">CNAS · transparență decizională · 7 august 2026</div>
      <h1>Contractul-cadru 2023–2026: <em>74 de schimbări propuse</em></h1>
      <p class="isub">Proiect de hotărâre pentru modificarea și completarea HG nr. 521/2023.
        Comparație între forma în vigoare a anexei nr. 2 și forma propusă.</p>""",
"""      <div class="kicker">Istoricul actului · legislatie.just.ro</div>
      <h1>Contractul-cadru 2023–2026: <em>istoricul consolidărilor</em></h1>
      <p class="isub">Consolidările succesive ale contractului-cadru (2023–2026) și ale
        normelor metodologice, peste care se suprapun schimbările propuse acum. Alegeți o
        versiune pentru a vedea în albastru textul intrat în vigoare atunci.</p>""")

sub("""        <div class="stat"><div class="n" id="s0">74</div><div class="l">schimbări</div></div>
        <div class="stat add"><div class="n" id="s1">38</div><div class="l">adăugiri</div></div>
        <div class="stat mod"><div class="n" id="s2">32</div><div class="l">înlocuiri</div></div>
        <div class="stat cut"><div class="n" id="s3">4</div><div class="l">eliminări</div></div>""",
"""        <div class="stat" style="box-shadow:inset 4px 0 0 var(--blue)">
          <div class="n" id="h0" style="color:var(--blue)">–</div><div class="l">consolidări</div></div>
        <div class="stat" style="box-shadow:inset 4px 0 0 var(--blue)">
          <div class="n" id="h1" style="color:var(--blue)">176</div><div class="l">paragrafe atinse</div></div>
        <div class="stat"><div class="n" id="s0">74</div><div class="l">schimbări propuse</div></div>
        <div class="stat mod"><div class="n" id="s2">32</div><div class="l">înlocuiri</div></div>""")

sub("""      <div class="legend">
        <span class="lg a"><i></i> text adăugat</span>
        <span class="lg c"><i></i> text tăiat</span>
        <span class="lg m"><i></i> înlocuire, cuvânt cu cuvânt</span>
      </div>""",
"""      <div class="legend">
        <span class="lg" style="border-left:3px dashed var(--greenInk)">
          <i style="background:var(--greenInk)"></i> adăugat prin consolidare</span>
        <span class="lg" style="border-left:3px dashed var(--redInk)">
          <i style="background:var(--redInk)"></i> înlocuit prin consolidare</span>
        <span class="lg" style="color:var(--blue)"><i style="background:var(--blue)"></i> versiunea aleasă</span>
      </div>""")

import re as _re
# the paragraph count in this blurb is generated, so anchor on the stable parts
_m = _re.search(r'      <div class="kicker">Textul consolidat cu schimbările aplicate</div>\n'
                r'      <h2>[^<]*</h2>\n      <p>[\s\S]*?</p>', tpl)
assert _m, "dochead blurb not found"
sub(_m.group(0),
"""      <div class="kicker">Textul consolidat, cu istoricul în margine</div>
      <h2>Anexa nr. 2 — Contractul-cadru, integral</h2>
      <p>Fiecare paragraf intrat sau rescris printr-o consolidare anterioară poartă în marginea
         din dreapta data de la care se aplică, cu bară punctată la stânga — verde dacă a fost
         adăugat atunci, roșu dacă a fost rescris, iar la rescrieri se văd cuvintele schimbate.
         Blocurile pline, cu bară continuă, sunt schimbările propuse acum.</p>""")

# the version bar sits between the document header and the text
sub('    <div class="dcol" id="doccol"></div>',
    """    <div class="vbar"><div class="vbarin" id="vbar"><b>Consolidare</b></div></div>
    <div class="dcol" id="doccol"></div>""")

# ---------------------------------------------------------------- the minimap gutter
# the map gains a narrow left lane carrying the past consolidations, so both layers
# of the document's history are visible at once
sub("const MAPW = 48;", "const MAPW = 58, GUT = 7;")

sub("""const lineFill = [], lineMark = [], lineChap = [];
for (let i = 0; i < DP.length; i++){
  const len = DP[i].length || 1;
  const n = Math.max(1, Math.ceil(len / CPL));
  const rem = len - (n - 1) * CPL;
  for (let k = 0; k < n; k++){
    lineFill.push(k === n - 1 ? Math.max(.14, rem / CPL) : 1);
    lineMark.push(MARK[i]);
    lineChap.push(k === 0 && (DK[i] === 'c' || DK[i] === 'x') ? 1 : 0);
  }
}""",
"""const lineFill = [], lineMark = [], lineChap = [], lineHist = [], lineHistV = [];
const HLAY = isN ? (HIST.layersN || {}) : (HIST.layers || {});
for (let i = 0; i < DP.length; i++){
  const len = DP[i].length || 1;
  const n = Math.max(1, Math.ceil(len / CPL));
  const rem = len - (n - 1) * CPL;
  const L = HLAY[i];
  const hk = L ? (L[L.length - 1].kind === 'mod' ? 1 : 2) : 0;
  for (let k = 0; k < n; k++){
    lineFill.push(k === n - 1 ? Math.max(.14, rem / CPL) : 1);
    lineMark.push(MARK[i]);
    lineChap.push(k === 0 && (DK[i] === 'c' || DK[i] === 'x') ? 1 : 0);
    lineHist.push(hk);
    lineHistV.push(L ? L.map(r => r.v) : null);
  }
}""")

sub("""    const w = 3 + lineFill[a] * (MAPW - 6);
    if (chapter){ g.fillStyle = ink; g.globalAlpha = .22; g.fillRect(0, r, MAPW, 1); }
    if (mark){
      g.fillStyle = mark === 1 ? red : green; g.globalAlpha = .9;
      g.fillRect(2, r, Math.max(w, MAPW * .5), 1);
    } else {
      g.fillStyle = ink; g.globalAlpha = .3;
      g.fillRect(2, r, w, 1);
    }""",
"""    /* the consolidation lane, on the far left */
    let hist = 0, histSel = false;
    for (let i = a; i < b; i++){
      if (lineHist[i]){
        hist = hist || lineHist[i];
        if (picked && lineHistV[i] && lineHistV[i].indexOf(picked) >= 0) histSel = true;
      }
    }
    if (hist){
      g.fillStyle = histSel ? blue : (hist === 1 ? red : green);
      g.globalAlpha = histSel ? 1 : .5;
      g.fillRect(0, r, histSel ? GUT : GUT - 2, 1);
    }

    const x0 = GUT + 3;
    const w = 3 + lineFill[a] * (MAPW - x0 - 3);
    if (chapter){ g.fillStyle = ink; g.globalAlpha = .22; g.fillRect(x0, r, MAPW - x0, 1); }
    if (mark){
      g.fillStyle = mark === 1 ? red : green; g.globalAlpha = .9;
      g.fillRect(x0, r, Math.max(w, (MAPW - x0) * .5), 1);
    } else {
      g.fillStyle = ink; g.globalAlpha = .3;
      g.fillRect(x0, r, w, 1);
    }""")

sub("""  const green = cs.getPropertyValue('--greenInk').trim() || '#0E7A4A';
  const per = lineFill.length / MAPH;""",
"""  const green = cs.getPropertyValue('--greenInk').trim() || '#0E7A4A';
  const blue = cs.getPropertyValue('--blue').trim() || '#1D4ED8';
  const per = lineFill.length / MAPH;""")

# ---------------------------------------------------------------- data + logic
sub("const DATA = __DATA__;", "const DATA = __DATA__;\nconst HIST = __HIST__;")

sub("""/* ---------- position readout ---------- */""",
"""/* ---------- the history layer ----------
   Every paragraph a past consolidation introduced or rewrote is wrapped so it can
   carry a date in the right margin and be lit blue when its version is picked. */
const LAYERS = HIST.layers || {};               /* paragraph index -> consolidations */
const VERS = HIST.versions.slice(1).reverse();  /* newest first, skip the base text */

function applyHistory(){
  const count = {};
  doccol.querySelectorAll('[data-p]').forEach(() => {});
  /* every rendered paragraph that maps to a marked source index */
  Object.keys(MARK_V).forEach(k => {
    const date = MARK_V[k];
    count[date] = (count[date] || 0) + 1;
  });
  return count;
}

/* Apply one consolidation layer to a paragraph: its wording, its label, its colour. */
function showLayer(row, i){
  const p = row.querySelector('p');
  const key = p.dataset.hsrc || p.dataset.src;
  const L = key.startsWith('a1:') ? HIST.layers1[key.slice(3)] : HIST.layers[key];
  const r = L[i];
  p.innerHTML = r.html || p.dataset.orig;
  row.dataset.v = r.v;
  row.classList.toggle('modp', r.kind === 'mod');
  row.classList.toggle('newp', r.kind !== 'mod');
  row.querySelector('.hlab').innerHTML =
    '<b class="hsig">' + (r.kind === 'mod' ? '±' : '+') + '</b>' +
    (r.kind === 'mod' ? 'Text rescris prin consolidare' : 'Text adăugat prin consolidare') +
    (L.length > 1 ? ' · ' + (i + 1) + ' din ' + L.length : '');
  row.querySelectorAll('.vline').forEach((b, k) => b.classList.toggle('cur', k === i));
}

/* wrap the marked paragraphs — done on the built DOM, using the index we stamped */
function stampHistory(){
  const nodes = doccol.querySelectorAll('[data-src],[data-a1]');
  nodes.forEach(el => {
    const L = el.dataset.a1 !== undefined ? (HIST.layers1 || {})[el.dataset.a1]
                                          : HIST.layers[el.dataset.src];
    if (!L) return;
    el.dataset.hsrc = el.dataset.a1 !== undefined ? 'a1:' + el.dataset.a1 : el.dataset.src;
    const row = document.createElement('div');
    row.className = 'hrow';
    el.parentNode.insertBefore(row, el);
    const vt = document.createElement('span');
    vt.className = 'vtag';
    vt.textContent = 'În vigoare';
    row.appendChild(vt);
    const lab = document.createElement('span');
    lab.className = 'hlab';
    row.appendChild(lab);
    row.appendChild(el);                   /* label first, then the paragraph */
    el.dataset.orig = el.innerHTML;        /* so a layer can be un-applied */

    const box = document.createElement('span');
    box.className = 'vstamp';
    box.dataset.n = L.length;
    box.innerHTML = L.map((r, i) =>
      '<b class="vline" data-i="' + i + '">' + r.v +
      (r.act ? '<i>' + r.act + '</i>' : '') + '</b>').join('');
    row.appendChild(box);
    if (L.length > 1) row.classList.add('multi');
    showLayer(row, L.length - 1);          /* the most recent one, by default */
  });
}
stampHistory();

doccol.addEventListener('click', e => {
  const b = e.target.closest('.vline');
  if (!b) return;
  showLayer(b.closest('.hrow'), +b.dataset.i);
});

const vbar = $('#vbar'), vlist = $('#vlist');
const counts = {};
Object.values(LAYERS).forEach(L => L.forEach(r => { counts[r.v] = (counts[r.v] || 0) + 1; }));
Object.values(HIST.layers1 || {}).forEach(L => L.forEach(r => { counts[r.v] = (counts[r.v] || 0) + 1; }));

function paint(date){
  picked = date;
  doccol.classList.toggle('picked', !!date);
  document.querySelectorAll('.hrow').forEach(r => {
    const p0 = r.querySelector('p');
    const k0 = p0.dataset.hsrc || p0.dataset.src;
    const L = k0.startsWith('a1:') ? HIST.layers1[k0.slice(3)] : LAYERS[k0];
    const i = date ? L.findIndex(x => x.v === date) : L.length - 1;
    if (i >= 0) showLayer(r, i);
    r.classList.toggle('on', !!date && i >= 0);
  });
  document.querySelectorAll('.vchip').forEach(c =>
    c.classList.toggle('sel', c.dataset.v === (date || '')));
  if (date){
    const first = document.querySelector('.hrow.on');
    if (first) scrollTo({top: Math.max(0, first.getBoundingClientRect().top + scrollY - VH * 0.28),
                         behavior:'smooth'});
  }
}

vbar.insertAdjacentHTML('beforeend',
  '<button class="vchip sel" data-v="">Toate <i>' + document.querySelectorAll('.hrow').length + '</i></button>' +
  VERS.map(v => {
    const n = counts[v.date] || 0;
    return '<button class="vchip' + (n ? '' : ' empty') + '" data-v="' + v.date + '"' +
      ' title="' + (n ? v.act : 'Schimbările acestei consolidări nu ating anexa nr. 2') + '">' +
      v.date + ' <i>' + n + '</i></button>';
  }).join(''));
vbar.addEventListener('click', e => {
  const b = e.target.closest('.vchip');
  if (b && !b.classList.contains('empty')) paint(b.dataset.v || null);
});

vlist.innerHTML = VERS.map(v => {
  const n = counts[v.date] || 0;
  return '<div class="vitem' + (n ? '' : ' empty') + '" data-v="' + v.date + '">' +
    '<b>' + v.date + (v.act ? ' <em style="font-style:normal;font-weight:600;opacity:.6">· ' +
      v.act + '</em>' : '') + '</b>' +
    '<span>' + (n ? n + ' paragrafe' : 'în afara anexei nr. 2') + '</span></div>';
}).join('');
vlist.addEventListener('click', e => {
  const it = e.target.closest('.vitem');
  if (it && !it.classList.contains('empty')) paint(it.dataset.v);
});

$('#h0').textContent = VERS.length;
$('#h1').textContent = document.querySelectorAll('.hrow').length;
const multiN = document.querySelectorAll('.hrow.multi').length;

/* ---------- position readout ---------- */""")

# tag each rendered contract paragraph with its source index so history can find it
sub("""        html += (k % 12 === 0) ? line(k).replace(/^<p/, '<p data-p="' + k + '"') : line(k);""",
    """        html += line(k).replace(/^<p/, '<p data-src="' + k + '"' + (k % 12 === 0 ? ' data-p="' + k + '"' : ''));""")

# themes are not rendered on this page
sub("""$('#themes').innerHTML = DATA.themes.map(t => {""",
    """if ($('#themes')) $('#themes').innerHTML = DATA.themes.map(t => {""")

# redraw the map whenever the selected consolidation changes
sub("""  document.querySelectorAll('.vchip').forEach(c =>
    c.classList.toggle('sel', c.dataset.v === (date || '')));""",
"""  document.querySelectorAll('.vchip').forEach(c =>
    c.classList.toggle('sel', c.dataset.v === (date || '')));
  drawMap();""")


# ---------------------------------------------------------------- norme: history layer
# The base text of each act carries no amending act; with two histories merged there are
# two of them, so drop by that rather than by position.
sub("const VERS = HIST.versions.slice(1).reverse();  /* newest first, skip the base text */",
    "const VERS = HIST.versions.filter(v => v.act).reverse();  /* newest first, bases have no act */")

# every norme paragraph needs its index so the history layer can find it
sub("""        html += (k % 24 === 0) ? lineN(k).replace(/^<p/, '<p data-np="' + k + '"') : lineN(k);""",
    """        html += (k % 24 === 0)
          ? lineN(k).replace(/^<p/, '<p data-np="' + k + '" data-n="' + k + '"')
          : lineN(k).replace(/^<p/, '<p data-n="' + k + '"');""")

sub("""  const L = key.startsWith('a1:') ? HIST.layers1[key.slice(3)] : HIST.layers[key];""",
    """  const L = key.startsWith('a1:') ? HIST.layers1[key.slice(3)]
          : key.startsWith('n:')  ? HIST.layersN[key.slice(2)]
          : HIST.layers[key];""")

sub("""  const nodes = doccol.querySelectorAll('[data-src],[data-a1]');
  nodes.forEach(el => {
    const L = el.dataset.a1 !== undefined ? (HIST.layers1 || {})[el.dataset.a1]
                                          : HIST.layers[el.dataset.src];
    if (!L) return;
    el.dataset.hsrc = el.dataset.a1 !== undefined ? 'a1:' + el.dataset.a1 : el.dataset.src;""",
    """  const nodes = doccol.querySelectorAll('[data-src],[data-a1],[data-n]');
  nodes.forEach(el => {
    const L = el.dataset.a1 !== undefined ? (HIST.layers1 || {})[el.dataset.a1]
            : el.dataset.n  !== undefined ? (HIST.layersN || {})[el.dataset.n]
            : HIST.layers[el.dataset.src];
    if (!L) return;
    el.dataset.hsrc = el.dataset.a1 !== undefined ? 'a1:' + el.dataset.a1
                    : el.dataset.n  !== undefined ? 'n:' + el.dataset.n
                    : el.dataset.src;""")

sub("""Object.values(HIST.layers1 || {}).forEach(L => L.forEach(r => { counts[r.v] = (counts[r.v] || 0) + 1; }));""",
    """Object.values(HIST.layers1 || {}).forEach(L => L.forEach(r => { counts[r.v] = (counts[r.v] || 0) + 1; }));
Object.values(HIST.layersN || {}).forEach(L => L.forEach(r => { counts[r.v] = (counts[r.v] || 0) + 1; }));""")

sub("""    const L = k0.startsWith('a1:') ? HIST.layers1[k0.slice(3)] : LAYERS[k0];""",
    """    const L = k0.startsWith('a1:') ? HIST.layers1[k0.slice(3)]
            : k0.startsWith('n:')  ? HIST.layersN[k0.slice(2)]
            : LAYERS[k0];""")


OUT = os.path.expanduser("~/Projects/contract-cadru-74-miscari")

def write(name, data, hist):
    page = tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    page = page.replace("__HIST__", json.dumps(hist, ensure_ascii=False, separators=(",", ":")))
    p = os.path.join(OUT, name)
    open(p, "w", encoding="utf-8").write(page)
    return os.path.getsize(p)

con = json.load(open("story2.json", encoding="utf-8"))
con["MODE"], con["PAGE"] = "contract", "istoric"
hc = json.load(open("istoric.json", encoding="utf-8"))
n1 = write("istoric.html", con, hc)

nor = json.load(open("norme.json", encoding="utf-8"))
ref = json.load(open("referat.json", encoding="utf-8"))
nrm = {"MODE": "norme", "PAGE": "istoric",
       "PN": nor["P"], "KN": nor["K"], "NCH": nor["changes"], "REF": ref["byChange"]}
hn = json.load(open("norme_istoric.json", encoding="utf-8"))
n2 = write("norme-istoric.html", nrm, hn)

print(f"istoric.html       {n1:>9,}  | {len(hc['layers'])} paragrafe marcate, "
      f"{len([v for v in hc['versions'] if v.get('act')])} consolidări")
print(f"norme-istoric.html {n2:>9,}  | {len(hn['layersN'])} paragrafe marcate, "
      f"{len([v for v in hn['versions'] if v.get('act')])} consolidări")
