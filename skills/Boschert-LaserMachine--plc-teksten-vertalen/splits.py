"""Ronde 2: $R$N-teksten opsplitsen, genummerde varianten -> {1}, X/Z NOTRANS.
Gebruik: python -I splits.py <export.json> <langdir> <outdir>
Nieuwe teksten krijgen eerst nummer 0, daarna: bestaande tekst -> bestaand nummer, anders vrijgekomen nummer, anders max+1.
Overblijvende gaten worden opgevuld door de hoogste nummers naar beneden te schuiven (compact, geen gaten).
"""
import json, re, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vertaalronde as V

export, langdir, outdir = sys.argv[1:4]
NT = '(*NOTRANS*)'


def T(text, fn='FC_Trans'):
    return "%s(0,'%s')" % (fn, text)


def tmpl(t):
    return "'%s'%s" % (t, NT)


def ext(template, *args):
    return 'FC_MakeText_EXT%d(%s,%s)' % (len(args), template, ','.join(args))


# (pad-einde, sectie, oud, nieuw) -- letterlijke vervanging (alle voorkomens in die sectie)
LIT = []
def lit(p, old, new, sec='Code'): LIT.append((p, sec, old, new))

UC = 'FB_UserCode;ExecuteCode'
nop = ext(tmpl('{1}$R$N{2}'), T('No plate on the machine detected.'), T('Can the loader get a new one?'))
lit(UC, "FC_TRANS(77,'No plate on the machine detected.$R$NCan the loader get a new one? ')", nop)
lit(UC, "FC_Trans(180,'Please open clamps for clamp repositioning$r$n$r$nPress continue')",
    ext(tmpl('{1}$R$N$R$N{2}'), T('Please open clamps for clamp repositioning'), T('Press continue')))
for f in ('FC_TRANS', 'FC_Trans'):
    lit(UC, "%s(209,'Clamps are closed$r$n$r$nPress continue')" % f,
        ext(tmpl('{1}$R$N$R$N{2}'), T('Clamps are closed'), T('Press continue')))
lit(UC, "FC_TRANS(213,'Please close clamps$r$n$r$nand press continue')",
    ext(tmpl('{1}$R$N$R$N{2}'), T('Please close clamps'), T('and press continue')))
lit('FB_UserCode;ExecuteCode_BIN',
    "FC_MakeText_EXT1(FC_Trans(308,'Waste bin line could not completely be executed : $R$N$R$N{1}$R$N$R$NPress $'Continue$' to continu cycle, or $'Cancel$' to stop execution.'),sBinMessage)",
    ext(tmpl('{1}$R$N$R$N{2}$R$N$R$N{3}'), T('Waste bin line could not completely be executed :'), 'sBinMessage',
        T("Press $'Continue$' to continu cycle, or $'Cancel$' to stop execution.")))
lit('ManualMode;PRG_ManualSearchClamps', "FC_TRANS(488,'Please open clamps for manual clamp detection$r$n$r$nPress continue')",
    ext(tmpl('{1}$R$N$R$N{2}'), T('Please open clamps for manual clamp detection'), T('Press continue')))
lit('Homing;PRG_Homing', "FC_Trans(500,'Please open clamps for homing$r$n(or continue without searching clamps)$r$n$r$nPress continue')",
    ext(tmpl('{1}$R$N{2}$R$N$R$N{3}'), T('Please open clamps for homing'), T('(or continue without searching clamps)'), T('Press continue')))
lit('Homing;PRG_Homing', "FC_Trans(511,'Is the tool completely in the stamp/die head?$R$N$R$NIf yes, the stamp will close and take the tool with it during homing.')",
    ext(tmpl('{1}$R$N$R$N{2}'), T('Is the tool completely in the stamp/die head?'), T('If yes, the stamp will close and take the tool with it during homing.')))
PC = 'PC_PLC_COMM;PRG_PC_Commands'
lit(PC, "FC_Trans(622,'Waste bin is not closed!$r$n$r$nRetry?')",
    ext(tmpl('{1}$R$N$R$N{2}'), T('Waste bin is not closed!'), T('Retry?')))
for n, fn in ((624, 'AssistGasControl'), (625, 'HeightSensingUnit'), (626, 'LaserGenerator'), (627, 'ProcutterLaserHead')):
    lit(PC, "FC_Trans(%d,'The %s function is in manual mode!$r$n$r$nSwitch to automatic and continue?')" % (n, fn),
        ext(tmpl('{1}$R$N$R$N{2}'), ext(T('The {1} function is in manual mode!'), tmpl(fn)), T('Switch to automatic and continue?')))
lit(PC, "FC_MakeText1(FC_Trans(631,'Allow new certificates?$R$N{1}'),G_stOPC.stSTAT.sNewCertificate)",
    ext(tmpl('{1}$R$N{2}'), T('Allow new certificates?'), 'G_stOPC.stSTAT.sNewCertificate'))
P = 'FC_TransP'
lit('Cycle;Pick_Plate_2000',
    "FC_MakeText_EXT2(FC_TRANSP(120,'Wrong thickness measured : $R$NExpected : {1}$R$NMeasured : {2}$R$N$R$NTo continue with this plate, press Retry'),str(pstCmd^.stPick.lrPlateThickness,2),str(lrThickness,2))",
    ext(tmpl('{1}$R$N{2}$R$N{3}$R$N$R$N{4}'), T('Wrong thickness measured :', P),
        ext(T('Expected : {1}', P), 'str(pstCmd^.stPick.lrPlateThickness,2)'),
        ext(T('Measured : {1}', P), 'str(lrThickness,2)'),
        T('To continue with this plate, press Retry', P)))

# genummerde varianten (regex over alle secties, enkel in de juiste map)
RX = []
def rx(area, pattern, build): RX.append((area, re.compile(pattern, re.I), build))
num1 = lambda fn, t: (lambda m: ext(T(t, fn), tmpl(m.group(1))))
rx('', r"FC_TRANS\(\s*\d+\s*,\s*'Door(\d)'\)", num1('FC_Trans', 'Door{1}'))
rx('', r"FC_TRANS\(\s*\d+\s*,\s*'Suction(\d)'\)", num1('FC_Trans', 'Suction{1}'))
rx('', r"FC_TRANS\(\s*\d+\s*,\s*'Wait for bolt(\d) down'\)", num1('FC_Trans', 'Wait for bolt{1} down'))
rx('', r"FC_TRANS\(\s*\d+\s*,\s*'Inpos (\d)'\)", num1('FC_Trans', 'Inpos {1}'))
rx('', r"FC_TRANS\(\s*\d+\s*,\s*'Light color (\d)'\)", num1('FC_Trans', 'Light color {1}'))
rx('', r"FC_TRANS\(\s*\d+\s*,\s*'([XZ])'\)", lambda m: tmpl(m.group(1)))
rx('C', r"FC_TRANSC\(\s*\d+\s*,\s*'Calibration Error (\d+)mm'\)", num1('FC_TransC', 'Calibration Error {1}mm'))
rx('C', r"FC_TRANSC\(\s*\d+\s*,\s*'error moving to (\d+)mm'\)", num1('FC_TransC', 'error moving to {1}mm'))
rx('C', r"FC_TRANSC\(\s*\d+\s*,\s*'POS(\d) - POS(\d) must be >= ([\d.]+) mm'\)",
   lambda m: ext(T('POS{1} - POS{2} must be >= {3} mm', 'FC_TransC'), tmpl(m.group(1)), tmpl(m.group(2)), tmpl(m.group(3))))

d, secs = V.load_sections(export)
log_code, used_lit = [], collections.Counter()
changed = {}


def set_src(sec, new):
    if new == sec.src: return
    ol, nl = sec.src.split('\n'), new.split('\n')
    assert len(ol) == len(nl), sec.path
    for i, (a, b) in enumerate(zip(ol, nl), 1):
        if a != b: log_code.append([sec.path, sec.sec, i, a.strip(), b.strip()])
    sec.__init__(sec.blk, sec.sec, new)
    changed[id(sec)] = sec


for sec in secs:
    if any(sec.path.endswith(b) for b in V.SKIP_BLOCKS): continue
    src = sec.src
    for p, s, old, new in LIT:
        if sec.path.endswith(p) and sec.sec == s and old in src:
            used_lit[(p, old)] += src.count(old); src = src.replace(old, new)
    a = V.area(sec.path)
    for ar, r, b in RX:
        if ar != a: continue
        tmp = V.Section(sec.blk, sec.sec, src)   # commentaarmasker op de HUIDIGE tekst
        def sub(m, tmp=tmp, b=b):
            return b(m) if tmp.code_at(m.start()) else m.group(0)
        src2 = r.sub(sub, src)
        if src2 != src: used_lit[r.pattern] += 1
        src = src2
    set_src(sec, src)

missing = [(p, o[:60]) for p, s, o, n in LIT if (p, o) not in used_lit]
print('niet gevonden:', missing)
# ---- nummers
files = {}
for a, fn in V.FILES.items():
    files[a] = {}
    for L in open(os.path.join(langdir, fn), encoding='cp1252', errors='replace', newline='').read().split('\r\n'):
        if L: n, t = L.split(';', 1); files[a][int(n)] = t
allcalls = []
for sec in secs:
    if any(sec.path.endswith(b) for b in V.SKIP_BLOCKS): continue
    for c in V.find_calls(sec):
        if c['kind'] == 'lit': allcalls.append((sec, c))
ref = {a: {} for a in V.FILES}      # nr -> tekst (huidig, zonder 0)
for sec, c in allcalls:
    a = V.area(sec.path); n = int(c['num'])
    if n: ref[a][n] = c['text']
remap = {a: {} for a in V.FILES}
newids = {a: {} for a in V.FILES}   # tekst -> nr voor nummer-0-aanroepen
for a in V.FILES:
    by_text = {t: n for n, t in ref[a].items()}
    free = sorted(set(files[a]) - set(ref[a]))
    nxt = max(files[a]) + 1
    for sec, c in allcalls:
        if V.area(sec.path) != a or int(c['num']) != 0: continue
        t = c['text']
        if t in by_text or t in newids[a]: continue
        if free: newids[a][t] = free.pop(0)
        else: newids[a][t] = nxt; nxt += 1
    final = dict(ref[a]); final.update({n: t for t, n in newids[a].items()})
    holes = sorted(set(range(1, max(final) + 1)) - set(final))
    while holes and max(final) > holes[0]:
        hi = max(final); h = holes.pop(0)
        remap[a][hi] = h; final[h] = final.pop(hi)
    for t in list(newids[a]):
        newids[a][t] = remap[a].get(newids[a][t], newids[a][t])
    by_text = {t: n for n, t in ref[a].items()}
    files[a] = dict(final)
    files[a + '_bytext'] = by_text
# toepassen op alle secties
for sec in secs:
    if any(sec.path.endswith(b) for b in V.SKIP_BLOCKS): continue
    a = V.area(sec.path)
    out, pos = '', 0
    for c in V.find_calls(sec):
        if c['kind'] != 'lit': continue
        n = int(c['num'])
        if n == 0:
            nn = files[a + '_bytext'].get(c['text'])
            nn = remap[a].get(nn, nn) if nn else newids[a][c['text']]
        else:
            nn = remap[a].get(n, n)
        if nn != n:
            out += sec.src[pos:c['num_s']] + str(nn); pos = c['num_e']
    if pos:
        set_src(sec, out + sec.src[pos:])

os.makedirs(outdir, exist_ok=True)
blocks = {}
for sec in changed.values():
    b = sec.blk
    e = blocks.setdefault(id(b), {'Name': b['Name'], 'Path': b['Path'], 'Type': b.get('Type')})
    e[sec.sec] = sec.src
json.dump(list(blocks.values()), open(os.path.join(outdir, 'writecode.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# samenvoegen van logregels per (pad, sectie, lijn): eerste origineel, laatste nieuw
merged = collections.OrderedDict()
for p, s, i, o, n in log_code:
    k = (p, s, i)
    if k in merged: merged[k][4] = n
    else: merged[k] = [p, s, i, o, n]
for a, fn in V.FILES.items():
    with open(os.path.join(outdir, fn), 'w', encoding='cp1252', newline='') as f:
        for n in sorted(files[a]): f.write('%d;%s\r\n' % (n, files[a][n]))
json.dump(dict(code=list(merged.values()), remap={V.FILES[a]: remap[a] for a in remap},
               new={V.FILES[a]: newids[a] for a in newids}, max={V.FILES[a]: max(files[a]) for a in V.FILES}),
          open(os.path.join(outdir, 'log2.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('blokken', len(blocks), 'lijnen', len(merged))
print('nieuw', {k: len(v) for k, v in newids.items()}, 'verschoven', remap)
print('max', {V.FILES[a]: max(files[a]) for a in V.FILES})
