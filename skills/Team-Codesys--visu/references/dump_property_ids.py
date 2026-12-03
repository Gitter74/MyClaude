# -*- coding: utf-8 -*-
# IronPython 2.7 - via de CodesysServer MCP-tool RunScript.
#
# Dumpt voor een visu-elementtype de volledige memberboom zoals Machine Expert hem kent:
# het IEC-pad van elke eigenschap en het Id waaronder die eigenschap in de native export
# staat. Dat Id is gewoon de CRC32 van het pad (bv. zlib.crc32(b'm_StaticPosition.iX')
# = 1649127785 = Left), maar met deze dump hoef je het pad niet te raden.
#
# RunScript geeft _mcp_out niet terug (zie Feedback/CodesysMCP/open-runscript-output-not-
# returned.md), dus het resultaat gaat naar een bestand. Pas UIT en TYPES aan.
#
# Bevestigd op Machine Expert 2.2.2 (VisuElems 3.5.16.30), 2026-09-24.

import System
BF = System.Reflection.BindingFlags

UIT   = r'C:\Temp\visu_property_ids.txt'
TYPES = ['VisuFbElemSimple']   # 'VisuFbFrame', 'VisuFbElemLine', 'VisuFbElemPolygon', ...

repo = None
for asm in System.AppDomain.CurrentDomain.GetAssemblies():
    if asm.GetName().Name == 'VisualElem.plugin':
        t = asm.GetType('_3S.CoDeSys.VisualElem.APEnvironment')
        repo = t.GetProperty('VisualElementRepository',
                             BF.Static | BF.Public | BF.NonPublic).GetValue(None, None)

out = []
# alle geinstalleerde elementtypes, handig om de juiste TypeName te vinden
out.append('TYPES: ' + ', '.join(sorted([str(i.TypeName) for i in repo.AllInstalledElements])))

def dump(node, diepte):
    out.append('  ' * diepte + '%s | %s' % (node.CompletePath, node.CRCIdNumber))
    for i in range(node.ChildCount):
        dump(node[i], diepte + 1)

for tn in TYPES:
    ident = repo.FindInstalledElement(tn)
    out.append('#### %s  (%s)' % (tn, ident.Name))
    for n in ident.GenericElementTree.TypeNodes:
        dump(n, 0)

f = open(UIT, 'w')
f.write('\n'.join(out))
f.close()
