# Grafische talen (LD, FBD, CFC, SFC) lezen en schrijven

`GetCode`/`FindInCode` zien van LD, FBD en CFC enkel de declaratie (`"Code": ""`); van SFC een
alleen-lezen tekstweergave. Tot de MCP dat zelf kan, gaat lezen en schrijven via **PLCopen-XML**
(RunScript `export_xml` / `import_xml`) of, voor LD2, via de **native export**. Alles hieronder is
getest op ME V2.6 (plugin 1.8.0.3); de SFC-structuur ook op exports van SoMachine Motion 4.41.

## Welke implementatie heeft een POU?

Er bestaan per taal soms twee editors naast elkaar. `ExportNativeObject` → het `Type` van
`<Single Name="Implementation" …>`:

| Implementation type-GUID | Taal | Native opslag |
|---|---|---|
| `25e509de-33d4-4447-93f8-c9e4ea381c8b` | klassiek **FBD / LD / IL** (één editor, `DefaultViewMode` = `Fbd`/`Ld`) | `NetworkList` met archief-objecten |
| `f0fda5b8-8c48-4377-bbd5-c49444e4d26e` | **LD2** (nieuwe ladder-editor) | `ModelJson`: het hele schema als JSON |
| `32d3375e-c010-41e2-9e43-b2fbf4f2b374` | **CFC** | archief-objecten (`KindOfCall`, `RoutingPathTable`) |
| `30124a67-851d-45eb-873a-0374fa1cfa68` | **CFC paginagericht** | idem, met pagina's |
| `74f81948-1328-492c-b6c1-a9ea72048b28` | **SFC** | geneste `ElementList` met attributen per GUID |

In PLCopen staat het bij LD als `<!--ObjectVersion: LD1-->` of `LD2`.

- `create_pou(name, type, ImplementationLanguages.ladder)` maakt **klassieke** LD, geen LD2.
  Ook `.fbd`, `.cfc`, `.page_oriented_cfc`, `.sfc` bestaan. Een **PLCopen-import van een `<LD>`-body
  geeft altijd LD2.** Met `<!--ObjectVersion: LD1-->` erin kiest ME de klassieke importer, maar die crasht in
  V2.6 altijd (ook op een eigen, lege LD1-export): `Could not load type 'CODESYS.PLCopenXMLCommon.IsNotTerminalHandler'`.
- Buiten LD2 is de native opslag te zwaar om te bewerken: gebruik PLCopen.

## Lezen

| Taal | Route |
|---|---|
| LD2 | `ExportNativeObject` → `ModelJson` (HTML-escaped string) → `json.loads`. Leest direct als boom (hieronder). |
| FBD, LD1, CFC (verbindingen via `<connector>`, zie schrijven) | RunScript `proj.export_xml([obj] + list(obj.get_children(True)), pad)` → PLCopen. |
| SFC | `GetCode` geeft stappen/transities/sprongen en IEC-**actieblokken**. Acties die **in de stap zelf** zitten (main/entry/exit, zoals in het PacDrive-template) ontbreken daar → PLCopen-export. |

`export_xml` geeft acties van een POU mee als `<actions><action name="…">` met hun eigen body
(ST, FBD, …). Een `.st`/`.txt` per actie uitpakken leest prettiger dan het hele bestand.

### LD2-model (`ModelJson`)

```
LadderDataModel { Networks: [ Network { Id, Title, Comment, Sequence } ] }
Sequence        { Elements: [...] }                       -- serie (AND)
ParallelClosed  { Branches: [Sequence, ...] }             -- OF-tak die terugkomt
ParallelOpen    { Branches: [Sequence, ...] }             -- tak naar meerdere uitgangen
Contact / Coil  { Operand }
Operand         { Expression: "xA", Modifier?: { Negation: true | Storage: 1 (Set) / 2 (Reset) | Edge: 1 (P) / 2 (N) } }
Block           { BlockType: "TON", Instance: Operand, CallType?: 2 (FB),
                  En?: true, Eno?: true,                                 -- operator/functie met EN/ENO
                  Inputs:  [ Input  { Pin{Name}, Sequence } ],          -- 1e ingang = stroomlijn (of EN)
                  Outputs: [ Output { Pin{Name}, OutVariable? } ] }      -- extra uitgang: OutVariable{Operand}
InVariable / OutVariable { Operand }
Jump   { Target: "L_Skip" }                                      -- laatste element van een Sequence
Return { }                                                       -- idem
Network.Label: "L_Skip"                                          -- het label hoort bij het netwerk, niet in de Sequence
```

- Pinnen van operatoren (`MOVE`, `GT`, `ADD`) hebben **geen naam** (`Pin {}`), enkel `EN`/`ENO` wel.
- Met `En/Eno` is **ENO de stroomlijn**: het resultaat (`Out`) moet een `OutVariable` zijn. Een coil achter `Out`
  terwijl `ENO` onverbonden blijft, geeft `Block has too many outputs` (+ `C0046 __<POU>__ImpVar…`).
  Een vergelijker (`GT`) schrijf je dus als `EN` = rail, `Out` → `xBig`, `ENO` → rail.

### PLCopen-FBD (export van ME)

- **Netwerknummer** = `localId // 10000000000` (`20000000005` hoort bij netwerk 2). Commentaar en titel
  staan als `<comment>` en `<vendorElement>` met `ElementType networktitle` in dat netwerk.
- **Type aanroep** in `addData …/fbdcalltype`: `operator`, `function`, `functionblock`, `program`, `execute`
  (CFC: `…/cfccalltype`).
- **Extra uitgang van een box**: `<variable formalParameter="ET"><connectionPointOut><expression>tElapsed</expression>…`
  op de pin zelf, niet als losse `outVariable`.
- **EXECUTE-box** (ST in een FBD-box): de code staat in `addData …/stcode` → `<STCode>`.
- **Negatie** als `negated="true"` op een `inVariable` of een box-ingang; **set/reset-uitgang** als
  `storage="set|reset"` op `outVariable`.
- Een **programma- of actie-aanroep** is een `block` zonder `instanceName` met calltype `program`.

### SFC: in de stap ingebedde acties

In de PLCopen-export staan ze als stap-attributen in `addData …/plcopenxml/sfc/element`:

| Attribuut-GUID | Betekenis |
|---|---|
| `38391c6d-6d4a-42f8-8ee7-9f45e5adafa8` | naam van het element |
| `700a583f-b4d4-43e4-8c14-629c7cd3bec8` | **main**-actie (bv. `<Stap>_Action`, `<Stap>_active`) |
| `a6b08bd8-b696-47e3-9cbf-7408b61c9ff8` | **entry**-actie (`<Stap>_Entry`) |
| `a2621e18-7de3-4ea6-ae6d-89e9e0b7befd` | **exit**-actie (`<Stap>_exit`) |
| `6844a48e-46c2-4cc8-a185-a478f3b99cc0` | beginstap (`TRUE` alleen bij de initiële stap) |

Schrijven werkt met dezelfde attributen: zet ze in `<step><addData><data name="http://www.3s-software.com/plcopenxml/sfc/element"><attributes xmlns="">`
en neem de acties op in `<actions>`. Een verwijzing naar een actie die niet bestaat, geeft **geen** importfout;
de compiler meldt ze wel (`C0046`). Vertakkingen lees je uit de `connection refLocalId`'s van
`simultaneousDivergence/Convergence` en `selectionDivergence/Convergence`. De volgorde van parallelle
takken (= uitvoeringsvolgorde binnen een cyclus) volgt de `localId`'s van links naar rechts.

## Schrijven

### Route 1: PLCopen + `import_xml` (LD → LD2, FBD, SFC)

```python
class H(ImportReporter):
    def __init__(self): self.msgs = []
    def error(self, m): self.msgs.append('ERR ' + str(m))
    def warning(self, m): self.msgs.append('WARN ' + str(m))
    def resolve_conflict(self, obj): return ConflictResolve.Replace
    def added(self, obj): self.msgs.append('+' + obj.get_name())
    def replaced(self, obj): self.msgs.append('replaced ' + obj.get_name())
    def skipped(self, obj): self.msgs.append('skipped ' + str(obj))
    @property
    def aborting(self): return False
h = H()
doel.import_xml(h, 'D:/pad/pou.xml')     # doel = application of een map (wordt de parent)
_mcp_out = ' '.join(h.msgs)
```

- ME **valideert tegen het PLCopen-schema** en geeft de exacte fout terug (bv. "invalid child element
  'position' … expected 'relPosition'"). Een import met fout komt als exception, niet als `ERR`.
- **Coördinaten** mogen overal `0,0` zijn bij LD en FBD; ME legt zelf uit.
- **Declaraties** in `<interface>`: FB-types als `<derived name="TON"/>`, niet `<TON/>`;
  `STRING(80)` als `<string length="80"/>`; beginwaarde via `<initialValue><simpleValue value="TRUE"/>`.
- **Netwerken** (LD, FBD): per netwerk een `comment` + `vendorElement` met `ElementType networktitle`
  (titel in `alternativeText`), gevolgd door de elementen.
- **LD**: `contact`/`coil` met `connectionPointIn → refLocalId` van de vorige; een OF-tak = meerdere
  `connection`s op één `connectionPointIn`; `negated`, `storage="set|reset"`.
- **CFC**: body in `<ST><xhtml/></ST><addData><data name="http://www.3s-software.com/plcopenxml/cfc"><CFC>…</CFC>`.
  Een verbinding loopt **altijd via een `<connector name="">`** (het lijnobject); een rechtstreekse
  `refLocalId` van doelpin naar bron wordt stil weggegooid:
  ```xml
  <inVariable localId="1"><position x="2" y="2"/><connectionPointOut><expression/></connectionPointOut><expression>xA</expression></inVariable>
  <connector localId="4" name=""><position x="0" y="0"/>
    <connectionPointIn><connection refLocalId="1" formalParameter="xA"/></connectionPointIn></connector>
  <block localId="3" executionOrderId="1" typeName="AND"><position x="10" y="2"/><inputVariables>
    <variable formalParameter="In1"><connectionPointIn><relPosition x="0" y="0"/><connection refLocalId="4"/></connectionPointIn></variable>…
  ```
  - `formalParameter` op de connector = de **expressie** van een invoervariabele (`"xA"`, `"1"`), `""` vanaf
    de enige uitgang van een operator, of de **pinnaam** vanaf een FB-uitgang (`"Q"`, `"ET"`). Meerdere
    uitgangen van één FB verbinden = één connector per uitgang.
  - FB-box: `typeName="TON" instanceName="fbTonA"`, calltype `functionblock`; de instantie moet in `<interface>`
    staan (de editor maakt zelf `TON_0 : ton` aan als je tekent).
  - Genegeerde uitgang: `negated="true"` op de `<variable>` in `outputVariables`.
  - Elke pin heeft een `relPosition` (ingang *n* op `y="n"`); uitgangen van operatoren heten `Out1`.
  - Terugkoppeling: een connector vanaf de uitgang van een blok naar een ingang van datzelfde blok werkt.
  - `executionOrderId` bepaalt de volgorde. De export telt vanaf 1, de editor toont vanaf 0. Schrijf
    oplopend vanaf 1; ME nummert desnoods zelf door.
  - Elementen krijgen bij de import een nieuw `localId`; vergelijk na terugexport op inhoud, niet op id.
  - **Verbindingsmarkering** (verbinding zonder lijn, op naam): twee `vendorElement`s met dezelfde naam in
    `alternativeText` en `addData …/cfcelementtype`:
    - `sourceConnectionMark`: `<inputVariables><variable formalParameter="M1">` met de bron via een connector;
    - `sinkConnectionMark`: `<outputVariables><variable formalParameter="M1">`; verder via een connector met
      `formalParameter="M1"`.
    In de XML zijn bron en doel niet verbonden; ze horen samen door de naam.
  - **Jump / Label / Return**: `<jump label="L1" executionOrderId="…">` en `<return executionOrderId="…">` met de
    voorwaarde via een connector; `<label label="L1" executionOrderId="…"/>` zonder verbindingen (de plaats in
    de volgorde telt).
- **Box**: geef het calltype altijd mee (zie lezen). Zonder raadt ME (waarschuwing "call type … will be
  guessed"); in FBD gaat dat meestal goed, in CFC niet.
- **SFC**: acties als `<actions>` in de `pou` (ze worden mee aangemaakt). Een IEC-actieblok:
  `<actionBlock><connectionPointIn → stap>` met `<action qualifier="N"><relPosition …/><reference name="…"/>`
  (**`relPosition`, niet `position`**). In de stap ingebedde acties: neem de `<step>`-elementen met hun
  `addData`-attributen over (een `<SFC>`-body uit een export kan letterlijk terug); alle genoemde acties
  moeten in `<actions>` staan.
- **Methodes** en **mappen** in een POU kunnen niet mee: achteraf `CreateCode` (METHOD, FOLDER) en
  `obj.move(map)`.
- Bij `ConflictResolve.Replace` worden ook de child-acties opnieuw aangemaakt (komen als `+`-regels terug).

### Route 1b: klassieke LD1 = FBD importeren + weergave omzetten

Klassieke FBD en LD1 zijn één implementatie (`25e509de-…`); alleen `DefaultViewMode` verschilt.
1. Schrijf het schema als **PLCopen-FBD** en importeer (route 1).
2. `ExportNativeObject`, vervang `<Single Name="DefaultViewMode" Type="string">Fbd</Single>` door `…>Ld</Single>`
   (precies één keer), `ImportNativeObject(replace=true)`.
3. `export_xml` geeft daarna `<!--ObjectVersion: LD1-->` met echte `contact`/`coil`-elementen, `block`, `jump`,
   `label` en `return`; compileert.

Hoe FBD naar LD1 vertaalt:

| PLCopen-FBD | wordt in LD1 |
|---|---|
| `inVariable` → `outVariable` | contact → coil |
| `inVariable edge="rising"` / `"falling"` | P-contact / N-contact |
| `outVariable negated="true"` | genegeerde coil |
| `outVariable storage="set"` / `"reset"` | set-/reset-coil |
| `block`, `jump`, `label`, `return` | idem |

- Een flank op een `inVariable` die naar de **EN van een blok** gaat, valt stil weg; ME hernoemt daarbij ook de
  pinnen (`In2`/`In3`, `Out2`) → `C0032`. Zet de flank op een aparte variabele of gebruik `R_TRIG`.
- Native (klassieke implementatie) staan modificatoren als bitmasker in `Flags` van de operand:
  1 = negatie, 4 = sprong, 8 = return, 16 = stijgende flank (uit een getekend netwerk afgeleid).
  Een in de editor getekende LD1 exporteert in PLCopen identiek aan LD2 (`contact edge="rising"`, `coil negated="true"`).

### Route 2: LD2-JSON bewerken + `ImportNativeObject`

`ExportNativeObject` → `ModelJson` uitpakken, aanpassen, opnieuw XML-escapen (`&`, `<`, `>`) en
`ImportNativeObject(path, file, replace=true)` (GUID blijft). Regels:

- Sommeer in een `Block` **enkel verbonden uitgangen**; een onverbonden extra uitgang → `Block has too many outputs`.
- Een extra uitgang verbind je met `Output.OutVariable`; een `Sequence` op een `Output` wordt stil genegeerd.
- Schrijf UTF-8 zonder BOM, `newline=''`.

### Route 3: kleine wijziging in een SFC via de native export (transitie, stapnaam)

Voor één transitievoorwaarde is een PLCopen-import te grof: *replace* maakt de POU opnieuw aan, en
methodes en mappen komen niet mee. Gericht en veilig:

1. `ExportNativeObject` van de SFC-POU (alle descendants mee).
2. Een transitie heeft `<Single Name="VariableName" Type="string"><Van>__to__<Naar></Single>`; daaronder
   staat de voorwaarde als tekst in het attribuut `38391c6d-…`:
   `<Single Name="Value" Type="string">NOT xActPrepare</Single>`. Controleer dat de oude tekst **precies één keer**
   voorkomt (anders binnen het juiste `__to__`-blok vervangen) en vervang alleen die waarde.
3. `ImportNativeObject(path, file, replace=true)`: acties, methodes, mappen en de taak-aanroep blijven.
4. `GetCode` toont de nieuwe transitie; rebuild + tegenproef (een onbestaande variabele geeft `C0004`/`C0077`
   op de POU, met de voorwaarde zoals de compiler ze leest, bv. `(NOT(xActPrepare) AND …)`).

## Controleren

1. **Terugexporteren** en vergelijken met wat je bedoelde: ME laat onbegrepen delen stil vallen
   (bv. CFC-verbindingen, een `Sequence` op een LD2-`Output`).
2. **Echte aanroep** vanuit een POU in een taak, dan `Compile(rebuild=true)`. (`includeUnreferenced=true`
   compileert ook grafische POU's.)
3. **Tegenproef**: een onbestaande variabele in het schema → de compiler moet `C0046` melden. Het
   "regelnummer" in de melding is het **netwerknummer** (`POU(3)` = netwerk 3).

## Wat bewezen is en wat niet

Getest op ME V2.6 met een rebuild, een tegenproef en online gedrag in simulatie (`ReadVariables`/`WriteVariables`).

| Taal | Werkt (schrijven, compileren, online) | Niet ondersteund / niet getest |
|---|---|---|
| LD2 | Contact/coil, negatie, set/reset, P/N-contact, OF-tak, parallelle tak rond een box, FB-box (TON) met extra uitgang, MOVE/GT/ADD met EN/ENO, sprong/label, RETURN | — |
| Klassieke LD1 | Via route 1b: contact/coil, P/N-contact, genegeerde coil, set/reset-coil, box met EN/ENO, sprong/label, RETURN | Rechtstreekse PLCopen-LD1-import (crasht, ME-bug). Flank op een variabele naar EN van een box. Native `NetworkList` bewerken. |
| FBD | Operatoren, FB-box met meerdere uitgangen, negatie, set/reset, flank op een variabele, EN/ENO, sprong/label, RETURN | EXECUTE-box en programma-aanroep: enkel gelezen, niet geschreven. |
| CFC | Operatoren, FB's met meerdere uitgangen, negatie, terugkoppeling, volgorde, verbindingsmarkeringen, jump/label, return | Paginagerichte CFC (een lege export bevat een `vendorElement` `page` met `…/cfcpage`-attributen). |
| SFC | Stappen, transities, simultane en selectievertakking, IEC-actieblokken (N/S/R), in de stap ingebedde main/entry/exit-acties, kleine wijziging via route 3. Stapvlaggen lees je online als `<POU>.<Stap>.x`. | Methodes en mappen in een POU gaan niet mee met PLCopen (achteraf aanmaken). |

Wishlists voor echte MCP-tools: `Feedback\CodesysMCP\wishlist-ladder-ld-read-write.md`,
`wishlist-graphical-fbd-cfc-sfc-read-write.md`, `wishlist-sfc-action-associations-not-visible.md`,
`open-plcopen-ld1-import-crash.md`.
