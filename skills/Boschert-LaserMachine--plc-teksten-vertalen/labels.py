"""'Label : {1}' -> enkel 'Label' vertalen, sjabloon in code; daarna normaliseren (dubbels samen, gaten vullen).
python -I labels.py <export.json> <outdir>
FC_MakeText_EXT1(FC_Trans(n,'Label : {1}'),x) -> FC_MakeText_EXT2('{1} : {2}'(*NOTRANS*),FC_Trans(n,'Label'),x)
Enkel als de aanroep het sjabloon (1e arg) van FC_MakeText_EXT1 is; andere gevallen worden gemeld.
Normaliseren: zelfde tekst -> laagste nummer; gaten in 1..max gevuld door de hoogste nummers te verschuiven.
Schrijft writecode.json, Fiber/Common/Loader.plc.txt (uit de code) en norm.json.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vertaalronde as V
export, outdir = sys.argv[1:3]
LAB = re.compile(r"^([^{}:]*?\S)(\s*:\s*)\{1\}\s*$")
d, secs = V.load_sections(export)
secs = [s for s in secs if not any(s.path.endswith(b) for b in V.SKIP_BLOCKS)]
changed, skipped = {}, []


def setsrc(sec, new):
    if new != sec.src:
        sec.__init__(sec.blk, sec.sec, new); changed[id(sec)] = sec


ES = "FC_Trans(742,'Error sercosIII')"
PRE = [  # (pad-einde, oud, nieuw) - vaste vervangingen (gebruikersvraag)
    ('PRG_Main;Output_Action', "FC_Trans(737,'Sercos error')", ES),
    ('PRG_Main;Output_Action', "FC_Trans(742,'Error sercosIII. Reset errors to continue')",
     "FC_MakeText_EXT2('{1}. {2}'(*NOTRANS*),%s,FC_Trans(0,'Reset errors to continue'))" % ES),
    ('PRG_Main;Output_Action', "FC_Trans(743,'Error sercosIII. Resetting errors... (Please wait)')",
     "FC_MakeText_EXT3('{1}. {2} ({3})'(*NOTRANS*),%s,FC_Trans(743,'Resetting errors...'),FC_Trans(0,'Please wait'))" % ES),
]
for p, o, n in PRE:
    hit = [s for s in secs if s.path.endswith(p) and o in s.src]
    assert len(hit) == 1, (p, o)
    setsrc(hit[0], hit[0].src.replace(o, n))

for sec in secs:
    edits = []
    for c in V.find_calls(sec):
        if c['kind'] != 'lit': continue
        m = LAB.match(c['text'])
        if not m: continue
        before = sec.src[:c['s']].rstrip()
        mm = re.search(r'FC_MakeText_EXT1\s*\($', before, re.I)
        after = sec.src[c['e']:].lstrip()
        if not mm or not after.startswith(','):
            skipped.append((sec.path, sec.line(c['s']), c['text'])); continue
        s = mm.start(); e = sec.match_paren(mm.end() - 1) + 1
        label, sep = m.group(1), m.group(2)
        call = sec.src[c['s']:c['arg_s']] + "'" + label + "'" + sec.src[c['arg_e']:c['e']]
        rest = sec.src[c['e']:e - 1]                     # ',x'
        new = "FC_MakeText_EXT2('{1}%s{2}'(*NOTRANS*),%s%s)" % (sep, call, rest)
        edits.append((s, e, new))
    if edits:
        out, pos = '', 0
        for s, e, n in sorted(edits):
            out += sec.src[pos:s] + n; pos = e
        setsrc(sec, out + sec.src[pos:])

# ---- normaliseren
ids = {a: {} for a in V.FILES}
for sec in secs:
    for c in V.find_calls(sec):
        if c['kind'] == 'lit':
            ids[V.area(sec.path)].setdefault(int(c['num']), set()).add(c['text'])
remap, final = {}, {}
for a in V.FILES:
    for n, ts in ids[a].items():
        assert n == 0 or len(ts) == 1, (a, n, ts)
    t2n = {}
    for n in sorted(ids[a]):
        if n == 0: continue
        t2n.setdefault(next(iter(ids[a][n])), n)
    nxt = max(t2n.values()) + 1
    for t in sorted(ids[a].get(0, ())):          # nieuwe teksten (nummer 0)
        if t not in t2n: t2n[t] = nxt; nxt += 1
    fin = {n: t for t, n in t2n.items()}
    holes = sorted(set(range(1, max(fin) + 1)) - set(fin))
    while holes and max(fin) > holes[0]:
        hi = max(fin); h = holes.pop(0)
        fin[h] = fin.pop(hi)
    final[a] = fin
    t2f = {t: n for n, t in fin.items()}
    for n, ts in ids[a].items():
        for t in ts:
            if t2f[t] != n: remap.setdefault(a, {})['%d:%s' % (n, t[:40])] = t2f[t]
    final[a + 't2f'] = t2f
for sec in secs:
    a = V.area(sec.path); t2f = final[a + 't2f']
    out, pos = '', 0
    for c in V.find_calls(sec):
        if c['kind'] == 'lit' and t2f[c['text']] != int(c['num']):
            out += sec.src[pos:c['num_s']] + str(t2f[c['text']]); pos = c['num_e']
    if pos: setsrc(sec, out + sec.src[pos:])
os.makedirs(outdir, exist_ok=True)
blocks = {}
for sec in changed.values():
    b = sec.blk
    blocks.setdefault(id(b), {'Name': b['Name'], 'Path': b['Path'], 'Type': b.get('Type')})[sec.sec] = sec.src
json.dump(list(blocks.values()), open(os.path.join(outdir, 'writecode.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for a, fn in V.FILES.items():
    with open(os.path.join(outdir, fn), 'w', encoding='cp1252', newline='') as f:
        for n in sorted(final[a]): f.write('%d;%s\r\n' % (n, final[a][n]))
json.dump(dict(remap={V.FILES[a]: v for a, v in remap.items()}, skipped=skipped,
               max={V.FILES[a]: max(final[a]) for a in V.FILES}),
          open(os.path.join(outdir, 'norm.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('blokken', len(blocks), 'max', {V.FILES[a]: max(final[a]) for a in V.FILES})
print('remap', {V.FILES[a]: v for a, v in remap.items()})
for s in skipped: print('overgeslagen', s[0].split(';')[-1], s[1], s[2])
