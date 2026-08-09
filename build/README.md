# Pipeline

Rebuild `../index.html` from the two source .docx files:

1. `extract_tabel.py`   — unzips the comparison table docx, keeps run-level colour/shading
                          (`#C8102E` headers, `#F2F2F2` nota rows) → `tabel.json`
2. `build_story.py`     — splits the 149-row table into 74 change records → `changes.json`
                          (also emits the older, fully-inlined `story.json`)
3. `classify.py`        — labels each change add / mod / cut → `changes2.json`
4. `extract_contract.py`— unzips the Contract-cadru docx → `contract_paras.json` (2 648 paragraphs)
5. `build_story2.py`    — compact payload: one shared paragraph array + index ranges,
                          pinpoints the exact alineat/literă each change lands on → `story2.json`
6. `build.py`           — substitutes `story2.json` into `template.html` → `../index.html`

Steps 1–4 need the two .docx files in place; step 5 only needs the intermediate JSON.

`template.html` is the page. `__DATA__` is the single substitution point.

## Istoricul consolidărilor (istoric.html)

7. `curl` the eleven consolidations from legislatie.just.ro into `istoric/<id>.html`
   (ids in `build_istoric.py`; the server 502s under load — retry with a delay)
8. `build_istoric.py`  — extracts paragraphs from each version → `istoric_versions.json`
9. `build_istoric3.py` — diffs consecutive versions, maps each changed paragraph onto the
                         current sintact text (exact → containment → similarity ≥ .62) and,
                         for rewrites, diffs the old wording against the current one word by
                         word → `istoric.json` (date + kind + ready-made redline HTML).
                         `build_istoric2.py` is the earlier date-only version, kept for reference.
                         Strip just.ro's own "(la DD-MM-YYYY, …)" notes and carry the paragraph
                         marker across before diffing, or both read as edits.
10. `build_istoric_page.py` — regenerates `../istoric.html` from `template.html`, so the
                         two pages never drift apart

Roughly half the changed paragraphs do not map: just.ro carries the whole act (all
annexes plus the HG body) while the sintact export is anexa nr. 2 only. Two
consolidations (01.01.2024, 12.04.2024) touch nothing inside anexa 2 at all — their
chips are shown dimmed rather than hidden.

## Normele metodologice (Ordinul nr. 1.857/441/2023)

Textul normelor **nu** se află pe pagina ordinului (270914): acolo stă doar ordinul.
Corpul lor — cele 51 de anexe — este un document separat, `300095`, cu propriul istoric
de **17 consolidări** (02.07.2023 – 01.01.2026). Fiecare versiune are ~10 MB de HTML și
~24 000 de paragrafe, de douăsprezece ori contractul.

11. `dl_norme.sh` — descarcă cele 17 consolidări în `norme/<id>.html` (retry la 502)
12. `build_norme_changes.py` — citește `~/Downloads/merged2.pdf` (154 pagini) și extrage
    cele **139 de puncte** ale ordinului de modificare → `norme_changes.json`
13. `build_norme.py` — extrage textul în vigoare (305902), localizează fiecare punct în el
    și produce diferența pe cuvinte → `norme.json`
14. `build_norme_istoric.py` — diferența între consolidări, pe index → `norme_istoric.json`

### Capcane, toate întâlnite pe viu

- **Extragerea PDF.** `pypdf` implicit rupe cuvintele cu spații parazite („măsura rea",
  „ur mătoarelor"). `extraction_mode="layout"` le păstrează întregi; indentarea largă pe
  care o introduce cere `^\s*` în regexul de titlu, altfel se pierd 18 puncte din 139.
- **Numărul paginii** ajunge în mijlocul textului citat („să elibereze **46**
  medicamentele"). Se elimină pe pagină, comparând cu numărul pe care îl poartă chiar
  acea pagină — o regulă generală „linie cu un singur număr" ar mânca prețurile din tabele.
- **Ghilimelele** sunt inconsecvente: majoritatea punctelor deschid cu `,,` sau `„`, dar
  20, 121, 128 și 132 deschid cu `”`. Se ia primul semn, se închide la **ultimul** `”`
  (textul citat conține el însuși ghilimele: accesoriul ”mască”).
- **Anexele cu literă** se scriu detașat („anexa nr. 11 A"), iar două poartă și un sufix
  roman („Anexa nr. 23B II").
- **Aceeași numerotare sub litera A și sub litera B.** În anexa nr. 1 a normelor, punctele
  1.1.4.2 – 1.2.9 există identic sub A (neasigurați) și sub B (asigurați): punctele 1–5 ale
  ordinului le vizează pe primele, 6–10 pe celelalte. Fără parcurgerea drumului de diviziuni
  toate zece cad pe același text. Diviziunea se recunoaște după titlul **cu majuscule**
  („B. PACHETUL DE SERVICII…"), nu după literă — „B. Evaluarea periodică…" e alt lucru — și
  se închide la următorul titlu tot cu majuscule.
- **Drumul e preferință, nu limită.** Prima variantă mărginea căutarea la diviziune și
  pierdea ținta cu totul (22 de puncte nelocalizate). Acum diviziunile doar ordonează
  candidații găsiți în toată anexa.
- **Potrivire pe marker întreg:** „1.1.4." nu are voie să prindă „1.1.4.2.".
- **Inserările** („după punctul 63 se introduce pct. 64") se ancorează pe provizia pe care
  o urmează — markerul nou încă nu există în text. Superscriptele vin inconsecvent: „80^1"
  păstrează caret-ul, „95^1" ajunge „951".
- **Ancoră slabă.** Dacă paragraful găsit nu seamănă deloc cu textul nou *și* s-ar bara
  4+ paragrafe, nu se barează nimic: se arată doar textul nou, marcat „poziție aproximativă".
  Altfel un punct despre o notă de subsol ar fi barat 62 de paragrafe de tabel. 16 puncte
  din 139 ajung aici; 59 au diferență pe cuvinte, 5 cad pe blocul clasic.

### Patru pagini

Contractul și normele sunt acte distincte, modificate de acte distincte, la date parțial
diferite — deci pagini distincte, două pentru fiecare:

| | Schimbări propuse | Istoric consolidări |
|---|---|---|
| **Contract-cadru** | `index.html` (1,0 MB) | `istoric.html` (1,1 MB) |
| **Norme metodologice** | `norme.html` (2,6 MB) | `norme-istoric.html` (4,8 MB) |

Toate patru ies din același `template.html`, care randează corpul pe care îl primește:
`DATA.MODE` („contract" / „norme") alege corpul, `DATA.PAGE` („schimbari" / „istoric")
alege lectura. În interior, tot ce urmează citește documentul prin `DP`/`DK`/`DCH`, ca
restul paginii să nu știe despre care act e vorba. `build.py` scrie primele două,
`build_istoric_page.py` pe celelalte două.

Capcană: pe pagina normelor segmentul „Anexa 1|2" se scoate din panglică, iar `setAnex`
cădea pe butoanele dispărute — o excepție acolo oprea tot scriptul de după ea (indexul,
lista de anexe, harta). Orice element pe care nu-l au toate cele patru pagini se atinge
prin `set(sel, prop, val)`, care verifică întâi că există.

### În pagină

Cele 24 244 de paragrafe ar bloca randarea, așa că fiecare anexă e o `<section class="nx">`
cu `content-visibility:auto`. Atenție: o secțiune nerandată raportează înălțime zero, deci
toate cele 79 de anexe ar cădea pe același offset și orice salt ar ajunge în același loc —
de aceea fiecare secțiune primește un `contain-intrinsic-size` calculat din propriul text.

Pe pagina normelor caseta de număr caută **anexa** (1…51, 11A, 23B II), fiindcă numărul
de articol s-ar repeta în toate cele 79; pe pagina contractului rămâne segmentul Anexa 1|2
și caută articolul, respectiv punctul. Coloana din dreapta a ecranului de deschidere ține
39 de anexe, prea multe pentru o listă — de aceea `.tlist.agrid`, o grilă de plachete.

Fiecare pagină de istoric are bara ei de versiuni: 11 consolidări pentru contract
(18.09.2023 – 16.01.2026), 15 pentru norme (22.09.2023 – 01.01.2026).

### Referatul de aprobare

Ultimele ~73 000 de caractere din `merged2.pdf` sunt referatul de aprobare
(`build_referat.py` → `referat.json`). Spre deosebire de tabelul comparativ al
contractului, unde fiecare rând avea nota lui de fundamentare, referatul e proză grupată
pe domenii de asistență („În asistența medicală primară", „…spitalicească", „Alte
reglementări") și **nu numește niciun punct**. Legătura se face deci pe conținut.

- **Titlurile de secțiune purtau un bullet Wingdings** care iese din PDF ca un codepoint
  din zona de uz privat (`\uf0b7`). Până la eliminarea lui se vedea o singură secțiune
  din șapte, restul fiind înghițite ca text obișnuit.
- Referatul își **renumerotează paginile de la 1**, deci regula „numărul paginii curente"
  folosită pentru ordin nu se aplică aici; se scot liniile formate dintr-un singur număr.
- Un paragraf începe pe o linie indentată, continuările sunt aliniate la stânga.
- Potrivirea e **cosinus peste ponderi IDF**, calculate pe cele 139 de puncte. Normalizarea
  doar după punct (nu simetrică) lăsa paragrafele lungi ale referatului să se lipească de
  provizii cu care nu aveau legătură. Se cere și un avans de 25% față de următorul candidat.
- Pragul e **0,32**, ales citind potrivirile de la margine: sub el încep să câștige cuvinte
  obișnuite („medicii", „clinice", „contractuală"). Rezultat: **47 din 139** de puncte au
  motivare, 28 de paragrafe folosite din 130. Restul rămân fără — referatul argumentează
  schimbările de fond, nu pe cele de redactare, iar o motivare greșită e mai rea decât una
  lipsă. O încercare de a cere „măcar un termen rar comun" a tăiat potriviri bune (HPV) fără
  să o elimine pe cea greșită (punctul 138), deci a fost abandonată.

Nota din margine arată motivarea acolo unde există, altfel textul ordinului; instrucțiunea
ordinului rămâne oricum accesibilă, pe `title`-ul plachetei cu numărul punctului.

### Contorul din panglică

Blocul care actualizează `n / total` era condiționat de `stops.length` — lista schimbărilor
contractului, goală pe pagina normelor —, așa că acolo contorul rămânea la valoarea din
markup. Se testează acum lista activă (`activeStops()`). Tot de aici: cursorul hărții se
raporta la `P.length`, nu la corpul paginii curente.

## Verificare față de proiectul de act (august 2026)

`Proiect-HG_521_2023-3.pdf` este **proiectul de hotărâre însuși**; tabelul comparativ al
CNAS e doar un ajutor de lectură. `check_hg.py` compară punct cu punct:

- **74 de puncte în proiect, 74 în pagină**, în aceeași ordine — 4 la anexa nr. 1, 70 la
  anexa nr. 2. **Zero nepotriviri** la provizia vizată (anexă / articol / alineat / literă
  / punct), deci ancorele erau corecte.
- **Operațiunea diferea la 4 puncte** (6, 36, 53, 70): tabelul le prezenta ca eliminări,
  proiectul le formulează ca modificări — provizia se rescrie, iar efectul e că dispare o
  teză. Clasificarea urmează acum actul: **38 adăugiri, 36 înlocuiri, 0 eliminări**, iar
  ștergerea se vede oricum, roșu, în diferența pe cuvinte.
- **Textul propus diferea la 45 din 74.** Celula „forma propusă" a tabelului amestecă un
  rezumat cu un citat parțial („Se extinde categoria de personal…: «(…) să fie acoperit
  de…»"), pe când proiectul dă textul integral. `build_story2.py` preia acum textul și
  operațiunea din `proiect_hg.json` pentru toate cele 74.

Efectul în pagină: **32 de diferențe pe cuvinte** în locul a 25, o singură cădere pe forma
bloc, și dispar elipsele `(…)` care forțau euristica KEEPRUN.

Două capcane la schimbarea sursei:

- Funcția `redline()` căuta textul nou **între ghilimelele „…"** puse de tabel. Proiectul
  nu pune ghilimele, deci întregul câmp e textul nou — altfel toate cele 74 cădeau pe
  forma bloc (și au căzut, la prima încercare).
- Româna se scrie cu două seturi incompatibile de diacritice: contractul consolidat cu
  virgulă dedesubt (ș, ț), proiectul cu sedilă (ş, ţ). Fără normalizare în cheia de
  comparație, **fiecare cuvânt cu diacritice apărea șters și reinserat** și diferența
  devenea zgomot. Se normalizează doar cheia; cuvintele afișate rămân cele originale.

`build_story2.py` reface `story2.json` de la zero, deci trebuie să **reatașeze el anexa
nr. 1** (`anexa1.json` + cele patru ancore 368/370/399/447) — altfel pagina pornește
direct cu anexa nr. 2 și cele patru schimbări rămân fără text.

## Colțuri

Nimic nu are colțuri rotunjite. Cele 23 de declarații `border-radius:2px` au fost scoase
din `template.html` și din CSS-ul injectat de `build_istoric_page.py`, iar o singură regulă
la începutul foii — `*,*::before,*::after,input,button,select,textarea{border-radius:0}` —
prinde și rotunjirile pe care browserul le dă implicit butoanelor și casetelor de text.
Verificat: 0 elemente rotunjite din 4 660 pe pagina contractului.

Capcană la navigația din colț: rândurile ei folosesc `grid-template-columns:subgrid`, iar
subgrid **moștenește și `gap`-ul părintelui**, deci cei 5px dintre rânduri apăreau și
*între* celule, ca o dungă albă lângă celula colorată. Se pune `column-gap:0` și se ține
doar `row-gap:5px`; separatorul de 1px dintre celule a fost scos, culoarea celulei active
fiind ea însăși despărțitura.
