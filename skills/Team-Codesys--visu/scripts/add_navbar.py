# -*- coding: utf-8 -*-
"""Zet een navigatiebalk onderaan een BESTAANDE visualisatie.

Werkt op de native export en laat alles wat er al in staat ongemoeid, dus ook
schermen die handmatig in de IDE gemaakt zijn. Een balk die er al staat wordt
eerst weggehaald, zodat herhaald draaien geen stapel oplevert.

    python add_navbar.py Visu_Data.xml Visu_Data uit.xml --paginas paginas.json

paginas.json:

    {
      "y": 1140,
      "breedte": 1912,
      "paginas": [["Bediening", "Visu_Main"],
                  ["Vakkenlijn", "Visu_VakkenLijn"],
                  ["Data",       "Visu_Data"]],
      "velden":  [["output %s /min", "GVL_Stat.G_diOutput", 240],
                  ["gevuld %4.1f%%", "GVL_Stat.G_lrGevuld", 240]]
    }

`velden` mag weg als je alleen wil navigeren. Zet `y` op ALLE schermen gelijk,
anders verspringt de balk bij het doorklikken.
"""
import argparse
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import visu_lib as V


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('bron', help='native export van de visualisatie')
    ap.add_argument('naam', help='naam van DEZE visualisatie (die knop wordt gemarkeerd)')
    ap.add_argument('doel', help='weg te schrijven bestand')
    ap.add_argument('--paginas', required=True, help='json met y/breedte/paginas/velden')
    args = ap.parse_args()

    cfg = json.load(io.open(args.paginas, encoding='utf-8'))
    xml = io.open(args.bron, encoding='utf-8').read()

    kop, elementen, staart = V.splits_lijst(xml)
    elementen, weg = V.verwijder_elementen(elementen, r'Navbalk|Nav |Kengetal ')

    b = V.Bouwer(V.owner_van(xml), V.hoogste_id(elementen))
    b.navbar(cfg['y'], cfg['breedte'], args.naam,
             [tuple(p) for p in cfg['paginas']],
             [tuple(v) for v in cfg.get('velden', [])])

    uit = V.zet_uniqueid(kop + elementen + b.xml() + staart, b.n + 10)
    # zonder BOM, anders negeert import_native het bestand
    io.open(args.doel, 'w', encoding='utf-8', newline='').write(uit)
    print('%s: %d oude balkelementen weg, %d nieuwe erbij -> %s'
          % (args.naam, weg, len(b.E), args.doel))


if __name__ == '__main__':
    main()
