"""Volledige log door twee exports te vergelijken + tekstbestanden vervangen.
python -I difflog.py <export_voor.json> <export_na.json> <outdir met .plc.txt> <taalmap> <log.md> <titel>
"""
import json, os, sys, shutil, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vertaalronde as V
a, b, out, langdir, logpath, title = sys.argv[1:7]


def secs(p):
    r = {}
    for blk in json.load(open(p, encoding='utf-8')):
        for x in V.walk(blk):
            for s in ('Variables', 'Code'):
                r[(V.full_path(x), s)] = (x.get(s) or '').split('\n')
    return r


A, B = secs(a), secs(b)
cell = lambda s: str(s).replace('|', '\\|').replace('\t', '    ')
short = lambda p: ';'.join(p.split(';')[1:]) if not p.startswith('Application') else p
code = []
for k in B:
    o, n = A.get(k, []), B[k]
    if o == n: continue
    if len(o) != len(n):
        code.append((k[0], k[1], '*', '(aantal lijnen gewijzigd %d -> %d)' % (len(o), len(n)), '')); continue
    for i, (x, y) in enumerate(zip(o, n), 1):
        if x != y: code.append((k[0], k[1], i, x.strip(), y.strip()))
files = []
for fn in ('Fiber.plc.txt', 'Common.plc.txt', 'Loader.plc.txt'):
    op = os.path.join(langdir, fn)
    old = open(op, encoding='cp1252', newline='').read().split('\r\n')
    new = open(os.path.join(out, fn), encoding='cp1252', newline='').read().split('\r\n')
    for x in (old, new):
        while x and x[-1] == '': x.pop()
    for i in range(max(len(old), len(new))):
        o = old[i] if i < len(old) else '(geen)'; n = new[i] if i < len(new) else '(verwijderd)'
        if o != n: files.append((fn, i + 1, o, n))
    shutil.copyfile(os.path.join(out, fn), op)
w = ['# Vertaallog PLC %s - %s\n' % (title, datetime.datetime.now().strftime('%d/%m/%Y %H:%M')),
     'Lijnnummers = lijn in de sectie van het object.\n', '## Samenvatting\n', '| | |\n|---|---|',
     '| gewijzigde codelijnen | %d |' % len(code), '| gewijzigde lijnen tekstbestanden | %d |\n' % len(files),
     '## Codewijzigingen\n', '| Plaats | Sectie | Lijn | Origineel | Nieuw |\n|---|---|---|---|---|']
for p, s, i, o, n in code: w.append('| %s | %s | %s | `%s` | `%s` |' % (cell(short(p)), s, i, cell(o), cell(n)))
w += ['\n## Tekstbestanden (%s)\n' % langdir, '| Bestand | Lijn | Origineel | Nieuw |\n|---|---|---|---|']
for fn, i, o, n in files: w.append('| %s | %d | %s | %s |' % (fn, i, cell(o), cell(n)))
open(logpath, 'w', encoding='utf-8').write('\n'.join(w) + '\n')
print('code', len(code), 'files', len(files))
