"""Teksten volledig tussen () : haakjes naar het programma, enkel de tekst in de vertaallijst.
python -I parens.py <export.json> <langdir> <outdir>
FC_Trans(n,'(tekst)')                     -> FC_MakeText_EXT1('({1})'(*NOTRANS*),FC_Trans(n,'tekst'))
FC_MakeText_EXTk(FC_Trans(n,'(..{1}..)'),a) -> FC_MakeText_EXT1('({1})'(*NOTRANS*),FC_MakeText_EXTk(FC_Trans(n,'..{1}..'),a))
Nummer blijft; de lijn in het tekstbestand krijgt de tekst zonder haakjes.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vertaalronde as V
export, langdir, outdir = sys.argv[1:4]
PAR = re.compile(r"^\(([^()]*)\)$")
WRAP = "FC_MakeText_EXT1('({1})'(*NOTRANS*),%s)"
d, secs = V.load_sections(export)
log, blocks, filechg = [], {}, {}
for sec in secs:
    if any(sec.path.endswith(b) for b in V.SKIP_BLOCKS): continue
    a = V.area(sec.path)
    edits = []
    for c in V.find_calls(sec):
        if c['kind'] != 'lit': continue
        m = PAR.match(c['text'].strip())
        if not m: continue
        inner = m.group(1)
        filechg[(a, int(c['num']))] = (c['text'], inner)
        # staat de aanroep als sjabloon (1e arg) in FC_MakeText_EXTk( ... ) ?
        before = sec.src[:c['s']].rstrip()
        mm = re.search(r'FC_MakeText_EXT\d\s*\($', before, re.I)
        if mm:
            s = mm.start(); e = sec.match_paren(mm.end() - 1) + 1
        else:
            s, e = c['s'], c['e']
        edits.append((s, e, c['arg_s'], c['arg_e'], inner))
    if not edits: continue
    src, out, pos = sec.src, '', 0
    for s, e, as_, ae, inner in sorted(edits):
        inner_call = src[s:as_] + "'" + inner + "'" + src[ae:e]
        out += src[pos:s] + WRAP % inner_call; pos = e
    out += src[pos:]
    ol, nl = src.split('\n'), out.split('\n')
    for i, (x, y) in enumerate(zip(ol, nl), 1):
        if x != y: log.append([sec.path, sec.sec, i, x.strip(), y.strip()])
    b = sec.blk
    blocks.setdefault(id(b), {'Name': b['Name'], 'Path': b['Path'], 'Type': b.get('Type')})[sec.sec] = out
os.makedirs(outdir, exist_ok=True)
json.dump(list(blocks.values()), open(os.path.join(outdir, 'writecode.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
flog = []
for a, fn in V.FILES.items():
    p = os.path.join(langdir, fn)
    rows = open(p, encoding='cp1252', newline='').read().split('\r\n')
    for i, r in enumerate(rows):
        if not r: continue
        n, t = r.split(';', 1)
        if (a, int(n)) in filechg:
            old, inner = filechg[(a, int(n))]
            assert t == old, (fn, n, t)
            rows[i] = '%s;%s' % (n, inner); flog.append((fn, i + 1, r, rows[i]))
    open(os.path.join(outdir, fn), 'w', encoding='cp1252', newline='').write('\r\n'.join(rows))
json.dump(dict(code=log, files=flog), open(os.path.join(outdir, 'log3.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for r in log: print(r[0].split(';')[-1], r[2], '+', r[4][:220])
for r in flog: print(r)
