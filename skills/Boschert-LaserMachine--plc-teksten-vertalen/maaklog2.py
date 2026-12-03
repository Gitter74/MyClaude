"""Log voor ronde 2 (splits.py) en bestanden kopieren. python -I maaklog2.py <outdir> <langdir> <log.md>"""
import json, os, sys, shutil, datetime
out, langdir, logpath = sys.argv[1:4]
L = json.load(open(os.path.join(out, 'log2.json'), encoding='utf-8'))
cell = lambda s: str(s).replace('|', '\\|').replace('\t', '    ')
short = lambda p: ';'.join(p.split(';')[1:]) if not p.startswith('Application') else p
files_log = []
for fn in ('Fiber.plc.txt', 'Common.plc.txt', 'Loader.plc.txt'):
    op = os.path.join(langdir, fn)
    old = open(op, encoding='cp1252', errors='replace', newline='').read().split('\r\n')
    new = open(os.path.join(out, fn), encoding='cp1252', newline='').read().split('\r\n')
    for x in (old, new):
        while x and x[-1] == '': x.pop()
    for i in range(max(len(old), len(new))):
        o = old[i] if i < len(old) else '(geen)'; n = new[i] if i < len(new) else '(verwijderd)'
        if o != n: files_log.append((fn, i + 1, o, n))
    shutil.copyfile(os.path.join(out, fn), op)
tot = sum(L['max'].values())
w = ['# Vertaallog PLC ronde 2 - %s\n' % datetime.datetime.now().strftime('%d/%m/%Y %H:%M'),
     'Teksten met $R$N opgesplitst, genummerde varianten naar {1}, X/Z niet meer vertaald (NOTRANS). '
     'Lijnnummers = lijn in de sectie van het object.\n',
     '## Samenvatting\n', '| | |\n|---|---|',
     '| gewijzigde codelijnen | %d |' % len(L['code']),
     '| gewijzigde lijnen tekstbestanden | %d |' % len(files_log)]
for k, v in L['max'].items(): w.append('| hoogste nummer %s | %d |' % (k, v))
w.append('\nTabelgrootte: %d geladen ID\'s, dus `AUT_TRANS.Gp_uiMaxNrOfLanguageFileLines` >= **%d** nodig.\n' % (tot, tot + 1))
w.append('## Verschoven nummers (gaten opgevuld)\n')
for k, v in L['remap'].items():
    if v: w.append('- %s: %s' % (k, ', '.join('%s -> %s' % kv for kv in v.items())))
w.append('\n## Codewijzigingen\n')
w.append('| Plaats | Sectie | Lijn | Origineel | Nieuw |\n|---|---|---|---|---|')
for p, s, i, o, n in L['code']:
    w.append('| %s | %s | %s | `%s` | `%s` |' % (cell(short(p)), s, i, cell(o), cell(n)))
w.append('\n## Tekstbestanden (%s)\n' % langdir)
w.append('| Bestand | Lijn | Origineel | Nieuw |\n|---|---|---|---|')
for fn, i, o, n in files_log: w.append('| %s | %d | %s | %s |' % (fn, i, cell(o), cell(n)))
open(logpath, 'w', encoding='utf-8').write('\n'.join(w) + '\n')
print('code', len(L['code']), 'files', len(files_log))
