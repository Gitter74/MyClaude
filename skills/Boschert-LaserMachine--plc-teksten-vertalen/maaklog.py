"""Schrijft de 3 tekstbestanden naar de taalmap en maakt de volledige log (markdown).

Gebruik: python -I maaklog.py <outdir van 'vertaalronde.py apply'> <taalmap> <export.json NA WriteCode> <log.md> [manual.json]
  manual.json = optionele lijst [pad-einde, sectie, zoektekst, origineel] voor handmatige codewijzigingen buiten het script.
  Omgevingsvariabele PROJECT = projectnaam voor de titel.
De oude bestanden in de taalmap worden gelezen VOOR ze overschreven worden; de kolom Origineel in de log is daarvan de kopie.
"""
import json, os, sys, shutil, datetime

out, langdir, export, logpath = sys.argv[1:5]
PROJECT = os.environ.get('PROJECT', 'CombiLaser4020_ME2.2.2_V2.29.0.1_Temp')
L = json.load(open(os.path.join(out, 'log.json'), encoding='utf-8'))


def short(p):
    parts = p.split(';')
    return ';'.join(parts[1:]) if parts[0] != 'Application' else p


def cell(s):
    return str(s).replace('|', '\\|').replace('\r', '').replace('\n', '<br>').replace('\t', '    ')


def walk(b):
    yield b
    for k in ('Methods', 'Actions', 'Properties'):
        for c in (b.get(k) or []): yield from walk(c)


# lijnnummers van de handmatige wijzigingen (stap 1) opzoeken in de nieuwe export
d = json.load(open(export, encoding='utf-8'))
blocks = {}
for b in d:
    for x in walk(b):
        blocks[x['Path'] + ';' + x['Name']] = x


def find(pathend, sec, needle):
    for p, x in blocks.items():
        if p.endswith(pathend):
            for i, ln in enumerate((x.get(sec) or '').split('\n'), 1):
                if needle in ln: return p, i, ln
    return pathend, '?', needle


manual = []
def m(pathend, sec, needle, orig):
    p, i, ln = find(pathend, sec, needle)
    manual.append((p, sec, i, orig, ln.strip()))

if len(sys.argv) > 5:   # optioneel: JSON-lijst [pad-einde, sectie, zoektekst, origineel] van handmatige wijzigingen
    for e in json.load(open(sys.argv[5], encoding='utf-8')):
        m(*e)

# tekstbestanden: oud lezen, nieuw schrijven
files_log = []
for fn in ('Fiber.plc.txt', 'Common.plc.txt', 'Loader.plc.txt'):
    old_p = os.path.join(langdir, fn)
    old = open(old_p, encoding='cp1252', newline='').read().split('\r\n') if os.path.exists(old_p) else []
    while old and old[-1] == '': old.pop()
    new = open(os.path.join(out, fn), encoding='cp1252', newline='').read().split('\r\n')
    while new and new[-1] == '': new.pop()
    for i in range(max(len(old), len(new))):
        o = old[i] if i < len(old) else '(geen)'
        n = new[i] if i < len(new) else '(verwijderd)'
        if o != n: files_log.append((fn, i + 1, o, n))
    shutil.copyfile(os.path.join(out, fn), old_p)

rep = L['report']
total = sum(L['max'].values())
now = datetime.datetime.now().strftime('%d/%m/%Y %H:%M')
w = []
w.append('# Vertaallog PLC %s - %s\n' % (PROJECT, now))
w.append('Project `%s`. Lijnnummers' % PROJECT + ' = lijn in de sectie (Variables/Code) van het object, zoals in de editor.\n')
w.append('## Samenvatting\n')
w.append('| | |\n|---|---|')
for k, v in L['stats'].items(): w.append('| %s | %d |' % (cell(k), v))
for k, v in L['max'].items(): w.append('| teksten in %s | %d |' % (k, v))
w.append('| gewijzigde lijnen code (script) | %d |' % len(L['code']))
w.append('| gewijzigde lijnen code (handmatig, stap 1) | %d |' % len(manual))
w.append('| gewijzigde lijnen tekstbestanden | %d |\n' % len(files_log))
w.append('## Tabelgrootte\n')
w.append('Nodig: hoogste ID Fiber + Common + Loader = %d + %d + %d = **%d** geladen ID\'s; door de off-by-one moet `AUT_TRANS.Gp_uiMaxNrOfLanguageFileLines` **>= %d** zijn. '
         'Vergelijk met de waarde van die library-parameter (AUT_Translation in de Library Manager). Is ze kleiner: MELDEN. Het PLC-programma geeft dan bij het laden de fout `Translation_table_too_small` en de teksten erboven blijven Engels.\n'
         % (L['max']['Fiber.plc.txt'], L['max']['Common.plc.txt'], L['max']['Loader.plc.txt'], total, total + 1))
w.append('## Conflicten\n')
w.append('| Plaats | Sectie | Lijn | Conflict | Code |\n|---|---|---|---|---|')
for p, s, ln, what, code in rep.get('conflict', []):
    w.append('| %s | %s | %s | %s | `%s` |' % (cell(short(p)), s, ln, cell(what), cell(code)))
for k in ('merge_niet_omgezet', 'teken_buiten_cp1252', 'lange_tekst'):
    w.append('\n%s: %d' % (k, len(rep.get(k, []))))
    for r in rep.get(k, []): w.append('- ' + cell(r))
w.append('\n## Codewijzigingen - handmatig (buiten het script)\n')
w.append('| Plaats | Sectie | Lijn | Origineel | Nieuw |\n|---|---|---|---|---|')
for p, s, ln, o, n in manual:
    w.append('| %s | %s | %s | `%s` | `%s` |' % (cell(short(p)), s, ln, cell(o), cell(n)))
w.append('\n## Codewijzigingen - vertaalronde\n')
w.append('| Plaats | Sectie | Lijn | Soort | Origineel | Nieuw |\n|---|---|---|---|---|---|')
for p, s, ln, o, n, k in L['code']:
    w.append('| %s | %s | %s | %s | `%s` | `%s` |' % (cell(short(p)), s, ln, cell(k), cell(o.strip()), cell(n.strip())))
w.append('\n## Tekstbestanden (%s)\n' % langdir)
w.append('| Bestand | Lijn | Origineel | Nieuw |\n|---|---|---|---|')
for fn, i, o, n in files_log:
    w.append('| %s | %d | %s | %s |' % (fn, i, cell(o), cell(n)))
open(logpath, 'w', encoding='utf-8').write('\n'.join(w) + '\n')
print('log', logpath, 'manual', len(manual), 'files', len(files_log))
for x in manual: print(x[1], x[2], short(x[0])[-60:])
