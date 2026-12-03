# -*- coding: utf-8 -*-
"""Bouwstenen om CODESYS/Machine Expert visualisaties uit code te genereren.

Werkt op de native export (`export_native` / `import_native`). Zie de skill
Team-Codesys--visu voor het formaat en de valkuilen; deze module is
de praktische kant ervan.

Draait op Python 3 BUITEN Machine Expert. Het inbrengen zelf gebeurt met een
klein RunScript-je in ME (zie plaats_visu.py).

Minimale gang van zaken:

    import visu_lib as V

    skel = open('Visu_Main.xml', encoding='utf-8').read()      # bestaande export
    kop, oude_elementen, staart = V.splits_lijst(skel)

    b = V.Bouwer(V.owner_van(skel))
    b.el(20, 20, 200, 40, text='Hallo')
    b.navbar(1140, 1912, 'Visu_Main',
             [('Bediening', 'Visu_Main'), ('Data', 'Visu_Data')])

    uit = V.zet_uniqueid(kop + b.xml() + staart, b.n + 10)
    open('nieuw.xml', 'w', encoding='utf-8', newline='').write(uit)

Let op: schrijf ZONDER BOM (`encoding='utf-8'`, niet `utf-8-sig`), anders doet
`import_native` er stilzwijgend niets mee.
"""
import re
import uuid

# ---------------------------------------------------------------- property-id's
# Elke property is een (Id, Value)-paar met Id een numerieke hash van de naam.
# Deze lijst is uitgelezen uit bestaande visualisaties en op de machine bevestigd.
P_X, P_Y = 1649127785, 357335551
P_W, P_H = 2422045748, 2134141914
P_CX, P_CY = 550940142, 1473355128          # middelpunt; moet meebewegen met x/y/w/h
P_FILL, P_FRAME = 2812299069, 494569607
P_AFILL, P_AFRAME = 493260384, 135947015    # kleuren in de alarmtoestand
P_LINE = 2678395525                          # lijndikte
P_SHAPE = 564465120                          # VISU_ST_RECTANGLE / _ROUNDRECT / _CIRCLE
P_TEXT = 390574330                           # tekst, mag %s / %5.1f / %d bevatten
P_TEXTVAR = 2477733581                       # variabele voor die tekst
P_COLORTOG = 1999528970                      # BOOL: waar = alarmkleuren gebruiken
P_TAP = 1186196937                           # toggle/tap-variabele van een knop
P_COLORVAR = 2167032090                      # vulkleur ALS variabele (DWORD, ARGB)
P_INVIS = 2880254039                         # expressie die het element verbergt
P_HAL, P_VAL = 2340015797, 2565699834        # HCENTER/LEFT/RIGHT, VCENTER/TOP/BOTTOM
P_FONTSIZE, P_FONTNAME, P_FONTCOLOR = 4253639993, 1603690730, 3488306084

ELEM_GUID = 'f86c2928-8614-4cca-824b-e819ac4d58c4'      # VisuFbElemSimple
MEMBER_GUID = 'c694e3a2-5c0b-4177-ab35-cb06bd5a6a02'

EMPTY_ACTIONS = ('<Dictionary Type="System.Collections.Hashtable" '
                 'Name="VisualElementInputActions" />')
EMPTY_INPUTS = ('<Array Name="ConfiguredComplexInputs" '
                'Type="{1de566f6-72a7-494c-9353-9a418172c96e}" />')


# ---------------------------------------------------------------- kleuren
def argb(hexrgb):
    """'#12467a' -> uint 0xAARRGGBB. LET OP: ARGB, niet ABGR."""
    r = int(hexrgb[1:3], 16)
    g = int(hexrgb[3:5], 16)
    b = int(hexrgb[5:7], 16)
    return 4278190080 + (r << 16) + (g << 8) + b


WIT = 4294967295
ZWART = 4278190080


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def member(pid, typ, val):
    return ('<Single Type="{%s}" Method="IArchivable">'
            '<Single Name="Id" Type="long">%s</Single>'
            '<Single Name="Value" Type="%s">%s</Single></Single>'
            % (MEMBER_GUID, pid, typ, val))


# ---------------------------------------------------------------- invoerhandlers
def toggle_input(var, tap=False):
    """De EIGENLIJKE klikafhandeling van een knop.

    De variabele onder P_TAP alleen is niet genoeg: zonder deze ingang in
    ConfiguredComplexInputs maakt CODESYS geen handler aan. In de editor ziet
    alles er dan correct uit en gebeurt er bij het klikken niets.

    toggle = bit blijft staan tot de volgende klik.
    tap    = bit staat aan zolang je drukt.
    """
    sig, naam, oms = (('Visu_TapInput', 'Tap',
                       'Configure the tapping of a Boolean variable') if tap else
                      ('Visu_ToggleInput', 'Toggle',
                       'Configure the toggling of a Boolean variable'))
    return ('<Array Name="ConfiguredComplexInputs" Type="{1de566f6-72a7-494c-9353-9a418172c96e}">'
            '<Single Type="{1de566f6-72a7-494c-9353-9a418172c96e}" Method="IArchivable">'
            '<Null Name="DescriptionTree" />'
            '<Single Name="VisualElemMemberList" Type="{17e26cd1-bb9b-47fe-a3d5-18fcd63b9c96}" Method="IArchivable">'
            '<List Name="VisualElemMemberList" Type="{a4b83bea-3742-489c-9fe8-d96d68dba7ab}">'
            + member(P_TAP, 'string', esc(var)) +
            '</List></Single>'
            '<Single Name="SignatureName" Type="string">%s</Single>'
            '<Single Name="Name" Type="string">%s</Single>'
            '<Single Name="Description" Type="string">%s</Single>'
            '</Single></Array>' % (sig, naam, oms))


def switch_action(doelvisu):
    """OnMouseDown die naar een andere visualisatie springt (navigatieknop)."""
    return ('<Dictionary Type="System.Collections.Hashtable" Name="VisualElementInputActions">'
            '<Entry><Key><Single Type="string">OnMouseDown</Single></Key><Value>'
            '<Array Type="{69265815-ba9d-4bec-bfcb-427fb9172844}">'
            '<Single Type="{b4c3a27b-74e5-4a67-bfa9-12f8c8cda31f}" Method="IArchivable">'
            '<Single Name="AssignExpr" Type="string"></Single>'
            '<Null Name="Assign" />'
            '<Single Name="Assign33" Type="string">%s</Single>'
            '<Single Name="Type" Type="{a418300c-fdec-47d4-86a4-53b5a5f941fa}">Assignment</Single>'
            '</Single></Array></Value></Entry></Dictionary>' % esc(doelvisu))


def edit_action(minimum='', maximum='', titel=''):
    """OnMouseClick die een invoerdialoog opent en naar de TEKSTvariabele schrijft.

    Werkt samen met een element dat P_TEXT ('%5.1f') en P_TEXTVAR gezet heeft;
    UseTextOutputVariable stuurt de invoer naar die variabele.
    """
    return ('<Dictionary Type="System.Collections.Hashtable" Name="VisualElementInputActions">'
            '<Entry><Key><Single Type="string">OnMouseClick</Single></Key><Value>'
            '<Array Type="{69265815-ba9d-4bec-bfcb-427fb9172844}">'
            '<Single Type="{e8e7e747-f76f-4dee-ab1c-b9637e41ac26}" Method="IArchivable">'
            '<Single Name="InputBoxVariable" Type="string"></Single>'
            '<Single Name="InputType" Type="string">Edit</Single>'
            '<Single Name="InputBoxMin" Type="string">%s</Single>'
            '<Single Name="InputBoxMax" Type="string">%s</Single>'
            '<Single Name="InputBoxDialogTitle" Type="string">%s</Single>'
            '<Single Name="Password" Type="bool">False</Single>'
            '<Single Name="UseTextOutputVariable" Type="bool">True</Single>'
            '<Single Name="TextOutputVariableInitialized" Type="bool">True</Single>'
            '<Single Name="OtherVarConversion" Type="string"></Single>'
            '<Single Name="Format" Type="string"></Single>'
            '<Single Name="DialogPosition" Type="{16f3f59a-37ad-4991-a1af-cc2926974e08}">UseGlobalSetting</Single>'
            '<Single Name="DialogXPos" Type="string"></Single>'
            '<Single Name="DialogYPos" Type="string"></Single>'
            '</Single></Array></Value></Entry></Dictionary>'
            % (esc(str(minimum)), esc(str(maximum)), esc(titel)))


# ---------------------------------------------------------------- standaardkleuren
class Stijl(object):
    """Neutrale huisstijl. Overschrijf wat je anders wil."""
    paneel = argb('#eef1f5')
    rand = argb('#9aa7b4')
    kop = argb('#cfe0f0')
    veld = argb('#ffffff')
    knop = argb('#dfe6ee')
    knop_aan = argb('#7fc98f')
    lamp_uit = argb('#dde3ea')
    lamp_aan = argb('#4caf50')
    rood = argb('#ef5350')
    balk = argb('#12467a')
    balk_hier = argb('#f0c46a')


# ---------------------------------------------------------------- bouwer
class Bouwer(object):
    """Verzamelt elementen voor EEN visualisatie.

    `owner` is de object-GUID van die visualisatie; elk element moet die als
    VisualElementOwningObjectGuid dragen. Haal hem met owner_van().

    `startid` zet je op hoogste_id(bestaande_elementen) wanneer je elementen
    TOEVOEGT aan een bestaande visu, zodat de id's niet botsen.
    """

    def __init__(self, owner, startid=0, stijl=Stijl):
        self.owner = owner
        self.n = startid
        self.stijl = stijl
        self.E = []

    def el(self, x, y, w, h,
           fill=None, frame=None, alarmfill=None, alarmframe=None,
           shape='VISU_ST_RECTANGLE', text='', textvar=None, togglevar=None,
           kleurvar=None, tapvar=None, tap=False, edit=False,
           actions=None, name='Rectangle', line=1, hal='HCENTER', val='VCENTER',
           fontsize=None, fontcolor=None):
        """Eén rechthoek/afgeronde rechthoek/cirkel.

        tapvar  -> knop; er wordt automatisch een echte klikafhandeling bijgezet.
        edit    -> invoerveld; vraagt ook text ('%5.1f') en textvar.
        kleurvar-> vulkleur uit een DWORD-variabele (ARGB) i.p.v. vast.
        """
        self.n += 1
        n = self.n
        if fill is None:
            fill = self.stijl.veld
        if frame is None:
            frame = self.stijl.rand
        if alarmfill is None:
            alarmfill = fill
        if alarmframe is None:
            alarmframe = frame

        m = [member(P_FILL, 'uint', fill), member(P_FRAME, 'uint', frame),
             member(P_X, 'int', x), member(P_Y, 'int', y),
             member(P_W, 'int', w), member(P_H, 'int', h),
             member(P_CX, 'int', x + w // 2), member(P_CY, 'int', y + h // 2),
             member(P_AFILL, 'uint', alarmfill), member(P_AFRAME, 'uint', alarmframe),
             member(P_LINE, 'uint', line),
             member(P_HAL, 'string', hal), member(P_VAL, 'string', val),
             member(P_SHAPE, 'string', shape),
             member(P_TEXT, 'string', esc(text)),
             member(2597686782, 'bool', 'False')]
        if textvar:
            m.append(member(P_TEXTVAR, 'string', esc(textvar)))
        if togglevar:
            m.append(member(P_COLORTOG, 'string', esc(togglevar)))
        if tapvar:
            m.append(member(P_TAP, 'string', esc(tapvar)))
        if kleurvar:
            m.append(member(P_COLORVAR, 'string', esc(kleurvar)))
        if fontsize is not None:
            m.append(member(P_FONTSIZE, 'short', fontsize))
        if fontcolor is not None:
            m.append(member(P_FONTCOLOR, 'uint', fontcolor))
        m.append(member(3719097617, 'int', 0))

        if actions is None:
            actions = edit_action() if edit else EMPTY_ACTIONS
        inputs = toggle_input(tapvar, tap) if tapvar else EMPTY_INPUTS

        self.E.append(
            '<Single Type="{%s}" Method="IArchivable">' % ELEM_GUID
            + inputs +
            '<List Name="Elements" Type="System.Collections.ArrayList" />'
            '<Null Name="VisualElementDescription" />'
            '<Single Name="VisualElemMemberList" Type="{17e26cd1-bb9b-47fe-a3d5-18fcd63b9c96}" Method="IArchivable">'
            '<List Name="VisualElemMemberList" Type="{a4b83bea-3742-489c-9fe8-d96d68dba7ab}">'
            + ''.join(m) +
            '</List></Single>'
            '<Single Name="VisualElementName" Type="string">' + esc(name) + '</Single>'
            '<Single Name="VisualElementTypeName" Type="string">VisuFbElemSimple</Single>'
            '<Single Name="VisualElementIsRectangle" Type="bool">True</Single>'
            '<Single Name="VisualElementIdentifier" Type="string">GenElemInst_%d</Single>' % n
            + actions +
            '<Single Name="VisualElementIdentification" Type="System.Guid">'
            + str(uuid.uuid4()) + '</Single>'
            '<Single Name="VisualElementOwningObjectGuid" Type="System.Guid">'
            + self.owner + '</Single>'
            '<Array Name="LMGuids" Type="System.Guid" />'
            '<Dictionary Type="System.Collections.Hashtable" Name="SubElements" />'
            '<Single Name="VisualElementId" Type="int">%d</Single>' % n +
            '<List Name="UserManagementAccessRights" Type="System.Collections.ArrayList" />'
            '<Single Name="AnimationDuration" Type="string">0</Single>'
            '<Single Name="BringToForeground" Type="string"></Single>'
            '<Single Name="ElementVersion" Type="byte">0</Single>'
            '<Null Name="TabOrder" />'
            '</Single>')
        return n

    # ------------------------------------------------------------ handige vormen
    def knop(self, x, y, w, h, tekst, var, tap=False, aan=None, uit=None, name=None):
        st = self.stijl
        self.el(x, y, w, h, fill=uit if uit is not None else st.knop,
                alarmfill=aan if aan is not None else st.knop_aan,
                shape='VISU_ST_ROUNDRECT', text=tekst,
                tapvar=var, tap=tap, togglevar=var, name=name or tekst)

    def lamp(self, x, y, d, var, aan=None, name='lamp'):
        st = self.stijl
        self.el(x, y, d, d, fill=st.lamp_uit,
                alarmfill=aan if aan is not None else st.lamp_aan,
                shape='VISU_ST_CIRCLE', togglevar=var, name=name)

    def veld(self, x, y, w, h, tekst, var, invoer=False, name=None):
        self.el(x, y, w, h, text=tekst, textvar=var, edit=invoer,
                name=name or (tekst or 'veld'))

    def label(self, x, y, w, h, tekst, name='label'):
        st = self.stijl
        self.el(x, y, w, h, fill=st.paneel, frame=st.paneel, text=tekst, name=name)

    def paneel(self, x, y, w, h, titel, name, titelvar=None):
        st = self.stijl
        self.el(x, y, w, h, fill=st.paneel, frame=st.rand, name=name + ' kader')
        self.el(x, y, w, 32, fill=st.kop, frame=st.rand, text=titel, textvar=titelvar,
                name=name + ' titel')

    # ------------------------------------------------------------ navigatiebalk
    def navbar(self, y, breedte, hier, paginas, velden=None,
               hoogte=56, knopbreedte=190, tussenruimte=10, marge=12):
        """Balk onderaan met sprongknoppen naar de andere visualisaties.

        paginas : [(label, visunaam), ...] - de knop van `hier` staat gemarkeerd
                  en krijgt geen actie, want je bent er al.
        velden  : [(tekst, variabele, breedte), ...] - kengetallen rechts in de
                  balk, bv. ('output %s /min', 'GVL_Stat.G_diOutput', 240).
                  Laat weg als je alleen wil navigeren.

        Zet hem op ALLE schermen op dezelfde y, anders verspringt hij bij het
        doorklikken. Voor een webvisu van 1280x1024 met BestFit is 1140 een
        bruikbare waarde: het scherm blijft dan onder de 1200 en hoeft niet te
        scrollen.

        De elementen heten 'Navbalk' / 'Nav <label>' / 'Kengetal <...>', zodat
        add_navbar.py een oude balk kan herkennen en vervangen.
        """
        st = self.stijl
        self.el(0, y, breedte, hoogte, fill=st.balk, frame=st.balk, name='Navbalk')

        x = marge
        for label, doel in paginas:
            if doel == hier:
                self.el(x, y + 8, knopbreedte, hoogte - 16,
                        fill=st.balk_hier, frame=st.balk_hier,
                        shape='VISU_ST_ROUNDRECT', text=label, name='Nav ' + label)
            else:
                self.el(x, y + 8, knopbreedte, hoogte - 16,
                        fill=st.knop, frame=st.knop,
                        shape='VISU_ST_ROUNDRECT', text=label,
                        actions=switch_action(doel), name='Nav ' + label)
            x += knopbreedte + tussenruimte

        if not velden:
            return
        totaal = sum(w for _, _, w in velden)
        x = breedte - totaal - marge
        for tekst, var, w in velden:
            self.el(x, y + 8, w - tussenruimte, hoogte - 16,
                    fill=st.veld, frame=st.rand, text=tekst, textvar=var,
                    name='Kengetal ' + tekst.split(' ')[0])
            x += w

    def xml(self):
        return ''.join(self.E)


# ---------------------------------------------------------------- skelet
LIST_OPEN = '<List Name="VisualElementList" Type="{ef9d0b20-c96e-48db-b361-2ded4063150e}">'
LIST_LEEG = '<List Name="VisualElementList" Type="{ef9d0b20-c96e-48db-b361-2ded4063150e}" />'


def splits_lijst(xml):
    """(kop, huidige elementen, staart) rond de VisualElementList.

    Telt geneste <List>-tags mee, want elk element bevat er zelf een paar.
    """
    if LIST_LEEG in xml:
        i = xml.find(LIST_LEEG)
        return xml[:i] + LIST_OPEN, '', '</List>' + xml[i + len(LIST_LEEG):]

    i = xml.find(LIST_OPEN)
    if i < 0:
        raise ValueError('VisualElementList niet gevonden')
    j = i + len(LIST_OPEN)
    diepte = 1
    pat = re.compile(r'<List\b[^>]*?(/?)>|</List>')
    while diepte:
        m = pat.search(xml, j)
        if not m:
            raise ValueError('einde van de VisualElementList niet gevonden')
        if m.group(0).startswith('</'):
            diepte -= 1
        elif m.group(1) != '/':
            diepte += 1
        j = m.end()
    eind = j - len('</List>')
    return xml[:i + len(LIST_OPEN)], xml[i + len(LIST_OPEN):eind], xml[eind:]


def owner_van(xml):
    """Object-GUID van de visualisatie; ook de owner van al haar elementen."""
    m = re.search(r'<Single Name="Guid" Type="System.Guid">([0-9a-f-]{36})</Single>', xml)
    if not m:
        raise ValueError('object-GUID niet gevonden')
    return m.group(1)


def naam_van(xml):
    m = re.search(r'<Single Name="Name" Type="string">([^<]*)</Single>', xml)
    return m.group(1) if m else None


def hoogste_id(elementen):
    ids = [int(x) for x in
           re.findall(r'<Single Name="VisualElementId" Type="int">(\d+)</Single>', elementen)]
    return max(ids) if ids else 0


def zet_uniqueid(xml, waarde):
    """UniqueIdGenerator hoger zetten dan het hoogste element-id."""
    return re.sub(r'(<Single Name="UniqueIdGenerator" Type="string">)\d+(</Single>)',
                  r'\g<1>%d\g<2>' % waarde, xml, count=1)


def nieuw_skelet(bron_xml, naam, guid=None):
    """Leeg skelet voor een NIEUWE visualisatie, afgeleid van een bestaande export.

    Zelfde soort object en zelfde profiel, maar met een eigen naam en GUID.
    Geef `guid` expliciet mee en leg hem vast in je bouwscript: dan houdt de
    visu bij elke herbouw dezelfde objectidentiteit, en blijven verwijzingen
    ernaar (startvisu, sprongknoppen) kloppen.

    Geeft (xml_met_lege_lijst, guid) terug.
    """
    guid = guid or str(uuid.uuid4())
    oude = owner_van(bron_xml)
    oude_naam = naam_van(bron_xml)
    xml = bron_xml.replace(oude, guid)
    if oude_naam:
        xml = xml.replace('<Single Name="Name" Type="string">%s</Single>' % oude_naam,
                          '<Single Name="Name" Type="string">%s</Single>' % naam, 1)
    kop, _, staart = splits_lijst(xml)
    return kop + staart, guid


def verwijder_elementen(elementen, namen_regex):
    """Elementen weghalen op VisualElementName, bv. om een oude balk te vervangen.

    Geeft (overgebleven elementen, aantal verwijderd).
    """
    blokken = re.split(r'(?=<Single Type="\{%s\}" Method="IArchivable">)' % ELEM_GUID,
                       elementen)
    pat = re.compile(r'<Single Name="VisualElementName" Type="string">(%s)' % namen_regex)
    bewaard = [b for b in blokken if not pat.search(b)]
    return ''.join(bewaard), len(blokken) - len(bewaard)
