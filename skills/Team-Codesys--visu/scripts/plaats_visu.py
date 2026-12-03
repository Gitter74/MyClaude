# -*- coding: utf-8 -*-
"""Draait IN Machine Expert via RunScript: gegenereerde visualisaties inbrengen.

Past het vaste ritueel toe - oude eruit, importeren, terugzetten in de map -
en logt het resultaat naar een bestand, want RunScript geeft geen output terug.

Pas BASE, DOEL_MAP en VISUS aan en voer uit met:

    mcp__CodesysServer__RunScript(script='execfile(r"...\\plaats_visu.py")')

Voorwaarden:
  * Machine Expert moet OFFLINE zijn - objecten aanmaken of verwijderen kan niet
    terwijl je ingelogd bent op de PLC.
  * Het editorvenster van de visu moet dicht zijn, anders faalt de remove met
    "Object reference not set to an instance of an object."
"""
import System

BASE = r'C:\pad\naar\gegenereerde\xml'
DOEL_MAP = '8_Visualisations'
LOG = BASE + r'\plaats_visu.log'

# (objectnaam, bestandsnaam)
VISUS = [
    ('Visu_Main', 'visu_main.xml'),
    ('Visu_Data', 'visu_data.xml'),
]

p = projects.primary
log = []


def nm(o):
    try:
        return o.get_name()
    except:
        return '<project>'


def zoek(naam):
    return [o for o in p.get_children(True) if nm(o) == naam]


doel = zoek(DOEL_MAP)[0]

for naam, bestand in VISUS:
    # Eerst de oude weg. import_native geeft een NIEUWE GUID zolang er nog een
    # gelijknamig object staat; is het weg, dan neemt het de GUID uit het bestand
    # over en blijven verwijzingen (startvisu, sprongknoppen) kloppen.
    for o in zoek(naam):
        o.remove()
        log.append('%s: oude versie verwijderd' % naam)

    p.import_native(BASE + '\\' + bestand)

    # Het geimporteerde object landt in de project-ROOT, niet in de map.
    verplaatst = False
    for o in p.get_children(False):
        if nm(o) == naam:
            o.move(doel)
            log.append('%s: geplaatst in %s, guid=%s' % (naam, DOEL_MAP, o.guid))
            verplaatst = True
    if not verplaatst:
        gevonden = zoek(naam)
        log.append('%s: %s' % (naam,
                               ('stond al goed, guid=%s' % gevonden[0].guid) if gevonden
                               else 'NIET GEVONDEN na import'))

log.append('in %s: %s' % (DOEL_MAP, ', '.join(sorted(nm(o) for o in doel.get_children(False)))))
System.IO.File.WriteAllText(LOG, chr(10).join(log))
