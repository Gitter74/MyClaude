"""
Herbruikbare helpers om CODESYS/Machine Expert-visualisatie-elementen te bouwen
via de native export-XML (zoals geleverd door mcp__CodesysServer__GetVisualisationContent
en geconsumeerd door RunScript's `projects.primary.import_native(pad)`).

Zie de skill Team-Codesys--visu (SKILL.md) voor de volledige uitleg,
de property-ID-kaart en de complete workflow (import -> move -> save -> HEROPENEN
-> verifieren). Dit script is een STARTPUNT, geen kant-en-klare tool: de exacte
`assert`-tellingen in make_frame_element() horen bij het SPECIFIEKE voorbeeld-frame
waarvan dit script ooit een template trok (een plaatsing van VIS_ModuleSelectionButton
in VIS_ModuleSelection, met interface-variabele iq_stModuleSelectionData). KlP: aan
voor je eigen situatie - andere template = andere aantallen/andere te vervangen namen.

Gebruik in het kort:
  1. Haal met GetVisualisationContent een bestaand, werkend element op dat lijkt op
     wat je nodig hebt (een tekstveld met TextVariable-binding voor tekst_tpl, een
     VisuFbFrame-plaatsing voor frame_tpl). Sla de "Content"-XML lokaal op.
  2. Isoleer het ENE element dat je nodig hebt (zoek het via een unieke Id/Value in
     zijn VisualElemMemberList) en schrijf het weg als los XML-bestand -- zie
     "TEMPLATE ISOLEREN" hieronder.
  3. Vul TEXT_TEMPLATE_PATH / FRAME_TEMPLATE_PATH / SKELETON_PATH in.
  4. Schrijf je eigen build_elements_fn (zie het voorbeeld onderaan) en roep
     build_visu() aan.
  5. Importeer via RunScript (import_native), verplaats met .move(), SaveProject,
     en HEROPEN het project voor de MCP het nieuwe/gewijzigde object herkent.
"""

import xml.etree.ElementTree as ET
import copy
import uuid
import re

# ---------------------------------------------------------------------------
# Vul deze paden in voor je eigen sessie (lokale bestanden, bv. in je scratchpad)
# ---------------------------------------------------------------------------
SKELETON_PATH = r'<pad-naar-een-GetVisualisationContent-export-van-een-scherm-met-1-top-level-element>.xml'
TEXT_TEMPLATE_PATH = r'<pad-naar-een-geisoleerd-tekst/rechthoek-element>.xml'
FRAME_TEMPLATE_PATH = r'<pad-naar-een-geisoleerde-VisuFbFrame-plaatsing>.xml'


# ---------------------------------------------------------------------------
# Generieke XML-navigatie
# ---------------------------------------------------------------------------

def get_entry(tree):
    """Het root-'entry'-element van een GetVisualisationContent-export (1 scherm)."""
    root = tree.getroot()
    sv = root.find('StructuredView')
    top = sv.find('Single')
    return top.find('List2[@Name="EntryList"]/Single')


def get_memberlist(wrapper):
    """De platte (Id, Value)-paren-lijst van 1 element (Rectangle/Text/Frame/...)."""
    return wrapper.find('./Single[@Name="VisualElemMemberList"]/List[@Name="VisualElemMemberList"]')


def set_pair(memberlist, id_str, new_text):
    """Zet de Value van een bestaand (Id, Value)-paar. Faalt luid als het Id ontbreekt --
    dat betekent meestal dat je template een ander element-type is dan gedacht."""
    for pair in memberlist:
        idel = pair.find('Single[@Name="Id"]')
        if idel is not None and idel.text == id_str:
            valel = pair.find('Single[@Name="Value"]')
            valel.text = new_text
            return True
    raise KeyError("id not found: " + id_str)


def set_field(wrapper, name, new_text):
    """Zet een top-level genoemd veld van het element (VisualElementName, VisualElementId, ...)."""
    el = wrapper.find('Single[@Name="%s"]' % name)
    el.text = new_text


def replace_text_everywhere(root, old_value, new_value):
    """Vervang ELKE tekstknoop met exact old_value -- gebruikt om stale schema-echo's
    (doelschermnaam, interfacevariabele-naam, structtype-naam) op te ruimen na het
    klonen van een frame-plaatsing. Geeft het aantal vervangingen terug zodat je met
    een assert kan bevestigen dat je structuur is wat je verwacht."""
    n = 0
    for el in root.iter():
        if el.text == old_value:
            el.text = new_value
            n += 1
    return n


# ---------------------------------------------------------------------------
# Bevestigde property-Id's (zie SKILL.md voor de volledige kaart + onderbouwing)
# ---------------------------------------------------------------------------
ID_LEFT = '1649127785'
ID_TOP = '357335551'
ID_WIDTH = '2422045748'
ID_HEIGHT = '2134141914'
ID_CENTER_X = '550940142'   # = round(Left + Width/2) -- NIET de 'native size' van iets
ID_CENTER_Y = '1473355128'  # = round(Top + Height/2)
ID_HALIGN = '2340015797'    # 'HCENTER' | 'LEFT' | 'RIGHT'
ID_VALIGN = '2565699834'    # 'VCENTER' | 'TOP' | 'BOTTOM'
ID_TEXT_VARIABLE = '2477733581'  # dynamische ST-expressie
ID_TEXT = '390574330'            # statische tekst-template; MOET '%s' zijn als TextVariable gezet is


def make_text_element(text_tpl, elem_id, name, left, top, width, height, halign,
                       content_expr, owning_guid_placeholder, elem_guid_placeholder):
    """Kloon een tekst-/rechthoek-element (VisuFbElemSimple) op een nieuwe positie.

    content_expr: de ST-expressie voor TextVariable, of '' voor een puur statisch label
    (in dat geval wordt de meegegeven `name`-parameter NIET als caption gebruikt -- zet
    zelf de gewenste statische tekst via een losse set_pair(ml, ID_TEXT, '...') erna,
    of geef static_caption door zoals in het voorbeeld onderaan).
    """
    w = copy.deepcopy(text_tpl)
    ml = get_memberlist(w)
    set_pair(ml, ID_LEFT, str(left))
    set_pair(ml, ID_TOP, str(top))
    set_pair(ml, ID_WIDTH, str(width))
    set_pair(ml, ID_HEIGHT, str(height))
    # Center MOET meebewegen -- anders waaiert de content van de bevattende visu
    # ver buiten elk element zijn eigen rechthoek uit.
    set_pair(ml, ID_CENTER_X, str(round(left + width / 2)))
    set_pair(ml, ID_CENTER_Y, str(round(top + height / 2)))
    set_pair(ml, ID_HALIGN, halign)
    set_pair(ml, ID_TEXT_VARIABLE, content_expr)
    # Text moet '%s' zijn zodra er een TextVariable is; anders blijft het veld leeg.
    set_pair(ml, ID_TEXT, '%s' if content_expr else '')
    set_field(w, 'VisualElementName', name)
    set_field(w, 'VisualElementIdentifier', 'GenElemInst_%d' % elem_id)
    w.find('Single[@Name="VisualElementIdentification"]').text = elem_guid_placeholder
    w.find('Single[@Name="VisualElementOwningObjectGuid"]').text = owning_guid_placeholder
    set_field(w, 'VisualElementId', str(elem_id))
    return w


def make_static_text_element(text_tpl, elem_id, name, left, top, width, height, halign,
                              literal_text, owning_guid_placeholder, elem_guid_placeholder):
    """Zelfde als make_text_element maar voor een zuiver statisch label (geen TextVariable)."""
    w = make_text_element(text_tpl, elem_id, name, left, top, width, height, halign,
                           content_expr='', owning_guid_placeholder=owning_guid_placeholder,
                           elem_guid_placeholder=elem_guid_placeholder)
    set_pair(get_memberlist(w), ID_TEXT, literal_text)
    return w


def make_frame_element(frame_tpl, elem_id, target_visu_name, target_iface_var, target_iface_type,
                        left, top, width, height, interface_binding_expr,
                        owning_guid_placeholder, elem_guid_placeholder,
                        old_target_visu_name, old_iface_var, old_iface_type,
                        old_binding_sample_value):
    """Kloon een frame-plaatsing (VisuFbFrame) naar een NIEUW doelscherm.

    `old_*`-argumenten zijn de letterlijke waarden die in frame_tpl nog naar het
    OORSPRONKELIJKE doel verwijzen (haal ze op door frame_tpl handmatig te inspecteren --
    zoek naar ContainedVisualizations33, VisNodeRefs33, en de TypeNodeName/QualifiedName
    van de interface-variabele/het structtype in de meegekopieerde schema-boom). Zonder
    deze vervanging blijft het frame in de IDE naar het OUDE scherm wijzen, ook al is
    ContainedVisualizations33 zelf al correct.
    """
    w = copy.deepcopy(frame_tpl)
    ml = get_memberlist(w)
    set_pair(ml, ID_LEFT, str(left))
    set_pair(ml, ID_TOP, str(top))
    set_pair(ml, ID_WIDTH, str(width))
    set_pair(ml, ID_HEIGHT, str(height))
    set_pair(ml, ID_CENTER_X, str(round(left + width / 2)))
    set_pair(ml, ID_CENTER_Y, str(round(top + height / 2)))
    # Deze Id bond in ons voorbeeld de enige VAR_IN_OUT-interfacevariabele van het
    # doelscherm -- NIET bevestigd als universele constante (zie SKILL.md). Verifieer
    # dit voor je eigen doelscherm/interfacevariabele.
    set_pair(ml, '1379344399', interface_binding_expr)

    cv = w.find('.//Array[@Name="ContainedVisualizations33"]/Single')
    cv.text = target_visu_name

    n1 = replace_text_everywhere(w, old_target_visu_name, target_visu_name)
    n2 = replace_text_everywhere(w, old_iface_var, target_iface_var)
    n3 = replace_text_everywhere(w, old_iface_type, target_iface_type)
    n4 = replace_text_everywhere(w, old_binding_sample_value, interface_binding_expr)
    # Geen harde assert-waarden hier: tel zelf hoeveel treffers je verwacht voor JOUW
    # template (print n1..n4 de eerste keer en zet er dan een assert op).

    set_field(w, 'VisualElementName', 'Frame')
    set_field(w, 'VisualElementIdentifier', 'GenElemInst_%d' % elem_id)
    w.find('Single[@Name="VisualElementIdentification"]').text = elem_guid_placeholder
    w.find('Single[@Name="VisualElementOwningObjectGuid"]').text = owning_guid_placeholder
    set_field(w, 'VisualElementId', str(elem_id))
    return w, (n1, n2, n3, n4)


def check_visu(path, canvas=None):
    """Structurele controle op een gebouwd scherm, VOOR de import.

    Vangt de fouten die anders pas na een volledige import+heropen-ronde opvallen:
      - dubbele VisualElementIdentifier -> "Element nr. N already has the name <GenElemInst_M>"
      - dubbele VisualElementId / VisualElementIdentification
      - een TextVariable zonder %-patroon in Text (veld blijft leeg, compileert wel)
      - CenterX/CenterY die niet bij Left/Top/Width/Height passen
      - elementen die buiten het canvas vallen (canvas=(breedte, hoogte))
    Gooit AssertionError bij de eerste fout; geeft het aantal elementen terug.
    """
    IDS = {1649127785: 'L', 357335551: 'T', 2422045748: 'W', 2134141914: 'H',
           550940142: 'CX', 1473355128: 'CY', 2477733581: 'TV', 390574330: 'TX'}
    root = ET.parse(path).getroot()
    vel = [e for e in root.iter()
           if e.tag == 'List' and e.get('Name') == 'VisualElementList'][0]

    for veld in ('VisualElementIdentifier', 'VisualElementId', 'VisualElementIdentification'):
        v = [(g.text or '').strip() for c in vel for g in c.iter() if g.get('Name') == veld]
        dubbel = set(x for x in v if v.count(x) > 1)
        assert not dubbel, '%s bevat dubbels: %s' % (veld, sorted(dubbel)[:5])

    for c in vel:
        d = {}
        for g in c.iter():
            if g.get('Name') == 'VisualElementName':
                d.setdefault('name', (g.text or '').strip())
            if g.get('Method') == 'IArchivable':
                kid = {k.get('Name'): (k.text or '') for k in g}
                if 'Id' in kid and 'Value' in kid and kid['Id'].strip().isdigit():
                    i = int(kid['Id'].strip())
                    if i in IDS:
                        d.setdefault(IDS[i], kid['Value'].strip())
        nm = d.get('name', '?')
        if d.get('TV'):
            assert '%' in d.get('TX', ''), 'TextVariable zonder %%-patroon in Text: %s' % nm
        if 'L' in d:
            l, t, w, h = (int(d[k]) for k in ('L', 'T', 'W', 'H'))
            assert int(d['CX']) == l + w // 2, 'CenterX fout op %s' % nm
            assert int(d['CY']) == t + h // 2, 'CenterY fout op %s' % nm
            if canvas:
                assert 0 <= l and 0 <= t and l + w <= canvas[0] and t + h <= canvas[1],                     'buiten canvas: %s' % nm
    return len(list(vel))


def build_visu(skeleton_path, new_name, size_x, size_y, build_elements_fn, out_path,
               var_in_out_decl=None):
    """Bouw een compleet nieuw/vervangend scherm vanaf een skeleton-export.

    build_elements_fn(owning_guid_placeholder) -> list[Element] geeft de elementen die
    in VisualElementList komen; owning_guid_placeholder moet je doorgeven aan elk
    make_*_element()-aanroep als owning_guid_placeholder (consistente remap achteraf).

    var_in_out_decl: optionele letterlijke IEC-tekst, bv.
      'VAR_IN_OUT\\r\\n\\tiq_stData\\t\\t\\t\\t: ST_Data_DetectionBuffer;\\r\\nEND_VAR'
    om dit scherm zelf een interfacevariabele te geven (voor gebruik als frame-doel).
    """
    tree = ET.parse(skeleton_path)
    entry = get_entry(tree)
    meta = entry.find('Single[@Name="MetaObject"]')
    meta.find('Single[@Name="Name"]').text = new_name
    old_meta_guid = meta.find('Single[@Name="Guid"]').text

    props = meta.find('Dictionary[@Name="Properties"]')
    for entryel in props.findall('Entry'):
        if entryel.find('Key/Single').text == '477d844b-9b2a-407e-90a4-d36fd6dde2fc':
            sizeval = entryel.find('Value/Single')
            sizeval.find('Single[@Name="SizeX"]').text = str(size_x)
            sizeval.find('Single[@Name="SizeY"]').text = str(size_y)

    obj = entry.find('Single[@Name="Object"]')
    vislist = obj.find('Single[@Name="VisualElemList"]/List[@Name="VisualElementList"]')
    for c in list(vislist):
        vislist.remove(c)
    for e in build_elements_fn(old_meta_guid):
        vislist.append(e)

    uid_el = obj.find('Single[@Name="UniqueIdGenerator"]')
    if uid_el is not None:
        uid_el.text = '5000'

    if var_in_out_decl is not None:
        # TextDocument hangt onder Object, NIET rechtstreeks onder entry.
        blob = obj.find('Single[@Name="TextDocument"]/Single[@Name="TextBlobForSerialisation"]')
        if blob is None:
            td = ET.Element('Single')
            td.set('Name', 'TextDocument')
            td.set('Type', '{f3878285-8e4f-490b-bb1b-9acbb7eb04db}')
            td.set('Method', 'IArchivable')
            blob = ET.SubElement(td, 'Single')
            blob.set('Name', 'TextBlobForSerialisation')
            blob.set('Type', 'string')
            lip = ET.SubElement(td, 'Null')
            lip.set('Name', 'LineInfoPersistence')
            obj.append(td)
        blob.text = var_in_out_decl

    xml_str = ET.tostring(tree.getroot(), encoding='unicode')

    # --- GUID-classificatie & remap (zie SKILL.md) ---
    pat_a = set(re.findall(r'Type="System.Guid">([0-9a-fA-F-]{36})<', xml_str))
    pat_b = set(re.findall(r'<StructuredView Guid="\{([0-9a-fA-F-]{36})\}"', xml_str))
    all_ids = pat_a | pat_b
    schema = {g for g in all_ids if ('Type="{%s}"' % g) in xml_str}
    parent_guid_el = meta.find('Single[@Name="ParentGuid"]')
    external_parent = parent_guid_el.text if parent_guid_el is not None else None
    instance = all_ids - schema - ({external_parent} if external_parent else set())
    mapping = {g: str(uuid.uuid4()) for g in instance}
    guid_pattern = re.compile(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}')
    xml_str = guid_pattern.sub(lambda m: mapping.get(m.group(0), m.group(0)), xml_str)

    with open(out_path, 'w', encoding='utf-8', newline='') as f:
        f.write(xml_str)
    print("wrote", out_path, len(xml_str), "chars; remapped", len(instance),
          "instance guids; external parent kept:", external_parent)


# ---------------------------------------------------------------------------
# VOORBEELD (zoals gebruikt om VIS_Frame_DetectionBufferRow + VIS_DetectionBuffer_2
# te bouwen) -- laat als commentaar staan, pas aan en de-comment voor eigen gebruik.
# ---------------------------------------------------------------------------
"""
text_tpl = ET.parse(TEXT_TEMPLATE_PATH).getroot()
frame_tpl = ET.parse(FRAME_TEMPLATE_PATH).getroot()

FIELDS = [
    # (naam, left, width, halign, TextVariable-expressie-of-None)
    ('IdxLbl', 0, 40, 'HCENTER', None),
    ('ScrapId', 45, 95, 'LEFT', 'iq_stData.stPiece.liScrapId'),
    ('State', 875, 125, 'LEFT', 'iq_stData.etBufferState'),
]

def row_frame_elements(owning_guid):
    els, eid = [], 1
    for name, left, width, halign, expr in FIELDS:
        els.append(make_text_element(
            text_tpl, eid, name, left, 0, width, 24, halign,
            content_expr=expr or '',
            owning_guid_placeholder=owning_guid,
            elem_guid_placeholder=str(uuid.uuid4()),
        ))
        eid += 1
    return els

build_visu(SKELETON_PATH, 'VIS_Frame_DetectionBufferRow', 1000, 26,
           row_frame_elements, r'.\VIS_Frame_DetectionBufferRow.xml',
           var_in_out_decl='VAR_IN_OUT\r\n\tiq_stData\t\t\t\t: ST_Data_DetectionBuffer;\r\nEND_VAR')

NUM_ROWS, ROW_HEIGHT, TOP_MARGIN = 20, 26, 40

def main_elements(owning_guid):
    els = [make_static_text_element(
        text_tpl, 1, 'TxtTitle', 10, 8, 500, 24, 'LEFT',
        'Detection Buffer - rijen 1..%d' % NUM_ROWS,
        owning_guid, str(uuid.uuid4()))]
    for row in range(1, NUM_ROWS + 1):
        binding = ('GVL_EQ_MultiPicker.fbEQ_MultiPicker.fbDetectionBuffer.'
                   'q_apstProductDataViewList[%d]^' % row)
        fe, counts = make_frame_element(
            frame_tpl, 1 + row, 'VIS_Frame_DetectionBufferRow', 'iq_stData', 'ST_Data_DetectionBuffer',
            10, TOP_MARGIN + (row - 1) * ROW_HEIGHT, 1000, ROW_HEIGHT,
            binding, owning_guid, str(uuid.uuid4()),
            old_target_visu_name='VIS_ModuleSelectionButton',
            old_iface_var='iq_stModuleSelectionData',
            old_iface_type='ST_VIS_ModuleSelectionData',
            old_binding_sample_value='PRG_TemplateVisualisation.q_aastModules[1,1]',
        )
        assert counts == (2, 2, 4, 1), counts  # pas aan voor jouw template
        els.append(fe)
    return els

build_visu(SKELETON_PATH, 'VIS_DetectionBuffer_2', 1024, TOP_MARGIN + NUM_ROWS * ROW_HEIGHT + 20,
           main_elements, r'.\VIS_DetectionBuffer_2.xml')
"""
