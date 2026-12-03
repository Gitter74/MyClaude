---
name: Boschert-LaserMachine--csharp-teksten-vertalen
description: Vertaalronde op de C#-kant van Boschert (BoschertCNC2 in BOSHERT_LaserMachine en Boschert_Functions in BOSCHERT_Common) die Claude zelf uitvoert volgens de regels van de vroegere tool AUT_TranslationHelper_C. Zichtbare literals worden UIStrings.<sleutel> (de sleutel komt uit de Engelse tekst, bv. "Actual :" -> Actual__), designerteksten (Text, TextLabel, TextUnit, Title en infoteksten Text_Information) gaan naar TranslateComponent(), $"..." wordt string.Format, en nieuwe teksten komen in UIStrings.resx, UIStrings.zu.resx, UIStrings.de.resx, UIStrings.fr.resx (Duits/Frans, bron AllLanguages.csv, anders eigen vertaling) en UIStrings.Designer.cs. Bevat wat niet vertaald wordt (//NOTRANS, //TRANSMARK=//TRANS, //NOTRANSMARK=//NOTRANS, Translation.xml-filters, Program.Log.Add, ingebakken filters), de sleutelregels (50 tekens, volgnummer), hoe je ResGen gebruikt, wijzigingslog, en hoe talen bij runtime geladen worden (Languages.cs, taalmap met <code>.png en BoschertCNC2.resources.dll, zu). Gebruik bij elke C#-vertaalronde, "tekst in de HMI blijft Engels", een nieuwe melding/knoptekst in C#, een UIStrings-sleutel die ontbreekt of niet compileert, TranslateComponent, Translation.xml, een infotekst (Info-vinkje) die Engels blijft of een taal die niet in de taalkeuze verschijnt.
---

# Teksten vertalen in BoschertCNC (C#)

Kernidee: de HMI vertaalt met **gewone .NET-resources**. Elke zichtbare tekst in de code wordt een property van de gegenereerde klasse `UIStrings`; .NET kiest bij runtime de satellite-DLL van de gekozen taal. **De sleutel is de Engelse tekst zelf** (tot een naam vervormd). Herschrijf je een Engelse zin, dan krijg je een nieuwe sleutel en is de vertaling in alle talen weg.

Vroeger deed de GUI-tool `AUT_TranslationHelper_C` dit. **Nu doet Claude de ronde zelf** en volgt daarbij exact de regels van die tool (hieronder uitgeschreven), zodat het resultaat hetzelfde is als wat de tool zou maken. De andere talen (de, fr, nl, ...) worden daarna gemaakt met TranslationManager, niet in deze ronde → [[Team-Translation--overview]].

## 1. Projectkaart: twee assemblies, twee repo's

| | BoschertCNC2 (HMI) | Boschert_Functions (gedeelde lib) |
|---|---|---|
| Repo / map | `R:\Projects\Boschert\BOSHERT_LaserMachine` | `R:\Projects\Boschert\BOSCHERT_Common` |
| Csproj | `BoschertCNC - WithLib.csproj` | `Boschert_Functions.csproj` |
| Resources | `Resources\Languages\UIStrings.resx`, `UIStrings.zu.resx`, `UIStrings.de.resx`, `UIStrings.fr.resx`, `UIStrings.Designer.cs` | idem, in `BOSCHERT_Common\Resources\Languages\` |
| Namespace / gebruik in code | `BoschertCNC.Resources.Languages.UIStrings.<sleutel>` | `Boschert_Functions.Resources.Languages.UIStrings.<sleutel>` |
| Filters | `Translation.xml` in de projectroot | `Translation.xml` in de projectroot |
| Satellite in een taalmap | `BoschertCNC2.resources.dll` | `Boschert_Functions.resources.dll` |

- Een tekst hoort in de resources van **de assembly waarin de code staat**. LaserMachine-code gebruikt nooit de UIStrings van Boschert_Functions (0 verwijzingen), en omgekeerd.
- Beide resx-bestanden zijn UTF-8 **met BOM** en hebben CRLF-regeleinden; hou dat zo.
- Bovenaan de resx staan in het headercommentaar voorbeeld-items (`Name1`, `Color1`, `Bitmap1`, `Icon1`). Dat zijn geen echte teksten, niet aanraken.
- **Regel van de gebruiker (18/11/2026):** `UIStrings.zu.resx` moet **alle** vertaalde teksten bevatten, en `UIStrings.resx` moet daar gelijk aan zijn. `zu` is de Engelse referentiekolom in TranslationManager: een tekst die in `zu` ontbreekt, krijgt nooit een vertaling. Vul bij elke ronde aan wat in de ene ontbreekt en in de andere staat (in de ronde van 18/11 ontbrak `Write` in Common-zu). Tel na afloop met ResGen ("Read in N resources"): base en zu moeten hetzelfde aantal geven.
- Er bestaat **geen** `UIStrings.zu.Designer.cs`. Maak er geen, want dan staat de klasse `UIStrings` twee keer in het project.
- Restanten die niet meer gebruikt worden: `LaserMachine\Resources\Images\uiStrings*.txt` en `BOSCHERT_Common\Resources\Images2\UIStrings.*.resx`. Lees ze niet als bron.

## 2. Wat wordt vertaald, wat niet

De tool werkt **per regel**. Een regel wordt in deze volgorde beoordeeld; de eerste regel die "niet" zegt, beslist.

### 2.1 Markers in het bestand
De marker staat op de regel **boven de `namespace`**. Pas vanaf de `namespace`-regel worden markers toegepast.

| Bovenaan het bestand | Betekenis | Aantal in LaserMachine (18/11/2026) |
|---|---|---|
| `//NOTRANSMARK=//NOTRANS` | blacklist: alles wordt vertaald, behalve regels die `//NOTRANS` bevatten | 81 bestanden |
| `//TRANSMARK=//TRANS` | whitelist: **alleen** regels met `//TRANS` worden vertaald | 37 bestanden (bv. `BOSCHERT_Common\...\Languages.cs`) |
| geen marker | alles na `namespace` telt mee | de rest |

- Gebruik nooit `//TRANS` en `//NOTRANS` in hetzelfde bestand. Een `//NOTRANS` zonder declaratie bovenaan is een fout (de tool meldde dat). Zet dan de declaratie erbij of vraag het de gebruiker.
- `//TRANSREGION_START` ... `//TRANSREGION_END` met een eigen marker erin geldt alleen binnen die zone. Het project gebruikt dit niet.
- Een **nieuwe** tekst die niet vertaald mag worden: `//NOTRANS` achteraan de regel (in een blacklist-bestand). In een whitelist-bestand moet een te vertalen regel net `//TRANS` krijgen.

### 2.2 Line filters (`Translation.xml`, `<LineFilters>`)
Bevat de codelijn één van deze stukken, dan wordt de hele regel overgeslagen, ook in de designer:

LaserMachine: `Program_Fc.Log.Add`, `Program_Fc.ChangePage`, `.HeaderText`, `.Name`, `Internal error`, `.BackgroundImage`, `.Image`, `(NOTRANS)`.
BOSCHERT_Common: dezelfde, zonder `(NOTRANS)`.

`(NOTRANS)` dient voor designerlabels: een label met de tekst `"Titel(NOTRANS)"` wordt niet vertaald.

### 2.3 Ingebakken filters van de tool (altijd geldig)
Een literal wordt **niet** vertaald als:
- hij leeg is, begint met `\` (escape) of met `.`;
- hij geen twee letters na elkaar bevat (`[a-zA-Z]{2}`): `"12"`, `"{0}"`, `"1)"` vallen weg; `"mm"` niet, die valt pas weg door de text filter;
- hij `AUTOMOTION` bevat (hoofdletterongevoelig);
- de regel (na trimmen) begint met `//` of `[` (attribuut), `Debug.Print` of `Program.Log.Add`;
- hij kort na een van deze stukken staat (hoofdletterongevoelig): `Program.Log.Add(`, `Program.Log.Add(string.Format`, `Program.NewFormName =`, `ShowForm(`, `ToString(`, `Logger?.Add(`, `.Name = `, `.Filter = `, `.WriteLine`, `find`, `replace`, `contains`, `tag ==`. Staat `AdjustControlProperty(` ergens op de regel, dan wordt niets op die regel vertaald.

Gevolg: `Program.Log.Add(...)` (LaserMachine, 28 bestanden) valt weg via de ingebakken filter, `Program_Fc.Log.Add(...)` via de line filter. Logteksten worden dus nooit vertaald, en dat is de bedoeling: een logregel mag niet van taal veranderen.

### 2.4 Text filters (`Translation.xml`, `<Filters>`)
Exacte, hoofdletterongevoelige match op de getrimde tekst. Nu: `bar`, `mV`, `mm`, `ms`, `XML`, `.XML`, `JSON`, `.JSON`, `DAT`, `.DAT`, `dX`, `dY`, `Hz`, `m/min`, `mm/s²`, `sec`, `Line {0}`, `mm/s`, `CW`, `CCW`, `TXT`, `.TOP`, `.TP` (Common ook `MinimumOverlap`). Het bestand is UTF-8 zonder BOM; in een ANSI-editor of in PowerShell `Get-Content` verschijnt `mm/s²` als `mm/sÂ²`, maar de bytes zijn correct.

### 2.5 Uitgesloten bestanden (`<UnselectedDir>`)
LaserMachine: leeg. Common: de `SOMM_*`-communicatieklassen en `CHCNETSDK.cs`, maar met paden onder `...\BOSCHERT_Common_Develop\`. Die paden bestaan niet meer, dus de uitsluiting werkt niet meer. **Sla zelf altijd over**: `8_Communication\**\SOMM_*.cs` (gegenereerd), `CHCNETSDK.cs` (third party), `obj\`, `bin\`, `Resources\Languages\UIStrings*.cs`.

### 2.6 Eigen oordeel (wat de tool niet kon)
De tool vertaalde blind alles wat door de filters kwam. Claude moet daarnaast **niet** vertalen en wel melden in de log: bestandsnamen en -extensies, paden, registry/XML/JSON-sleutels, `Tag`-waarden, namen van enums/properties, G-code en usercodes, tekst die vergeleken of geparsed wordt (`==`, `Equals`, `Split`, `StartsWith`), tekst naar de PLC of in een bestand, en tekst in commentaar achteraan een regel of in `/* */`. De tool herkende die laatste twee niet, Claude moet ze wel overslaan. Twijfel: niet vertalen, `//NOTRANS` voorstellen en in de log zetten.

## 3. De sleutel maken (exact zoals de tool)

1. **Bestaat de tekst al** in `UIStrings.resx` (exacte, hoofdlettergevoelige match op de `<value>`)? Gebruik die sleutel. Dit is het belangrijkste: zo blijven bestaande vertalingen hangen.
2. Anders: neem de **ruwe brontekst zoals hij in de code staat**, dus met escapes als twee tekens (`\r\n` is `\`,`r`,`\`,`n`). Elk teken dat geen `a-z A-Z 0-9` is wordt `_`; tekens buiten ASCII (é, ü, ², °) ook. Zo wordt `"CNC cycle running\r\n"` → `Cnc_cycle_running_r_n` en bestaat er `Load_r_nmachine`.
3. Afkappen op **50 tekens**.
4. Begint het met een cijfer, dan komt er `_` voor.
5. Alles naar kleine letters, daarna alleen de eerste letter hoofdletter.
6. Bestaat die sleutel al (hoofdletterongevoelig) voor een **andere** tekst, dan komt er een volgnummer achter: `…1`, `…2`, ...

Voorbeelden uit het project: `"Actual :"` → `Actual__`; `"clamps to far for skeleton removal"` → `Clamps_to_far_for_skeleton_removal`; `"unreachable items"` → `Unreachable_items`; met volgnummer `Thickness__1`, `Stop1`.

Bestaande sleutels worden **nooit hernoemd**, ook als ze niet aan stap 5 voldoen.

## 4. De code herschrijven

### 4.1 Gewone code (`.cs`)
- `"Start machine"` → `BoschertCNC.Resources.Languages.UIStrings.Start_machine` (de tool schrijft altijd de volledige naam). In Common: `Boschert_Functions.Resources.Languages.UIStrings.…`.
- **Interpolatie is niet vertaalbaar**: `$"Plate {nr} of {total}"` → `string.Format(UIStrings…Plate__0__of__1_, nr, total)`, met de expressies in volgorde als `{0}`, `{1}`. `ToString("…")`-formaten binnen de interpolatie blijven formaat, geen tekst. Een interpolatie in een uitgesloten context (log, `.Name =`) blijft ongemoeid.
- **Samengeplakte zinnen** (`"Clamp " + i + " is open"`) zette de tool niet om; ze werden twee losse sleutels. Claude zet ze om naar één `string.Format`-tekst met `{0}` en meldt dat in de log, want een vertaler moet de woordvolgorde kunnen omdraaien.
- `\'` in een tekst wordt `'` in de resx. Andere escapes (`\n`, `\"`) neem je over als het echte teken in de `<value>`.
- Hoofdletters: de tool verving hoofdletterongevoelig. Twee literals die alleen in hoofdletters verschillen krijgen toch elk hun eigen sleutel (de match in stap 3.1 is hoofdlettergevoelig); hou ze apart.

### 4.2 Designerteksten → `TranslateComponent()`
- Alleen `InitializeComponent()` in de `.Designer.cs` wordt bekeken (of de `.cs` zelf als er geen designer is), en alleen regels van de vorm `this.<control>.<prop> = "…";` met `<prop>` = `Text`, `TextLabel`, `TextUnit`, `Title` of `Text_Information`. `= null;` en `= "";` tellen niet mee.
  - Die vijf staan sinds 18/11/2026 in `<DesignerPropertiesToTranslate>` van `Translation.xml` in **beide** repo's (LaserMachine had de lijst eerst niet; de tool gebruikte dan de eerste vier).
  - **Meerregelige waarden**: de VS-designer knipt lange teksten in stukken van 80 tekens (`"…shift" +` en op de volgende regel `"ed together…";`). Voeg de stukken samen tot één tekst; de sleutel komt uit de samengevoegde ruwe tekst. De oude tool deed dat niet en kapte zulke teksten af.
- **`Text_Information` = de infotekst** van een invoerveld (`UC_ParameterText`, `MyTouchEditBox`, `UC_CheckBox`, `UC_UseStripper`, alles op `UC_BaseControl`). Hij verschijnt in een `MessageBox` als de bediener het Info-vinkje (`chk_Info`) aanzet en dan op het veld tikt. Dat werkt alleen waar `ProgramTools.SetTEB(..., chk_Info, onEditBoxInfoRequest)` gezet is: `UC_BaseParameterLayout` (de instellingenschermen) en `Popup_ToolDetails`. In `Frm_Joblist`, `Frm_PalletInfo` en `Popup_LoaderFunctions` staat dat in commentaar. Tot 18/11/2026 werden infoteksten niet vertaald.
  - Vroeger gebruikte Boschert_Functions **"@codes"** (`Text_Information = "@H1"`) die `Popup_ToolDetails` opzocht in `0_ProgramSettings\Descriptions.cs`. Dat is op 18/11/2026 **verwijderd** (beslissing gebruiker): de designer bevat nu de Engelse tekst. Gebruik geen "@codes" meer. Codes zonder beschrijving (`@PunchingVelocity`, `@TappingSprayPauseTime`, `@TappingRunOut`) zijn `null` geworden en tonen "No info available".
- **De `.Designer.cs` zelf blijft ongewijzigd.** De Engelse tekst blijft daar als default staan.
- In de `.cs` van dezelfde form/UC wordt de body van `TranslateComponent()` **volledig opnieuw opgebouwd**:
  ```csharp
  public override void TranslateComponent()
  {
      this.lbl_reachable.Text = BoschertCNC.Resources.Languages.UIStrings.New_items;
      this.lbl_unreachable.Text = BoschertCNC.Resources.Languages.UIStrings.Unreachable_items;
      base.TranslateComponent();
  }
  ```
  Eén regel per designertekst, in de volgorde van de designer; links de letterlijke linkerkant van de designer-toewijzing. `base.TranslateComponent();` alleen als de signatuur `override` bevat. Handgeschreven regels die er stonden verdwijnen ook bij de tool; zie je er een, meld het dan in plaats van het stil weg te gooien.
- 58 forms/UC's in LaserMachine hebben `public override void TranslateComponent()`, 6 `public void TranslateComponent()`. De basisklassen (`MenuForm_Base`, `PopupForm`, `UC_BaseControl`, `Frm_Maintenance_Base`, ...) staan in Common en implementeren `IF_TranslateComponent`.
- **Regel van de gebruiker (18/11/2026): voeg `TranslateComponent()` toe overal waar hij nodig is.** De oude tool deed dat niet (alleen een melding), zodat zulke forms nooit vertaald werden. Zoek bij elke ronde ook buiten het bereik naar forms/UC's met designerteksten zonder `TranslateComponent()`, en:
  - basisklasse heeft er een (virtual/override) → `public override void TranslateComponent()` met de teksten en `base.TranslateComponent();` op het einde, direct na de constructor (voorbeeld `Frm_Maintenance`);
  - basisklasse is een gewone `UserControl`/`Form` → `IF_TranslateComponent` (`Boschert_Functions._1_Classes.FormsStructure.IF_TranslateComponent`) aan de klasse toevoegen, `public void TranslateComponent()` schrijven en `TranslateComponent();` na `InitializeComponent();` in de constructor aanroepen (voorbeeld `UC_MechanicalSettings`). Zonder de interface roept `TranslateAllControls` hem nooit aan;
  - debug- en ontwikkelvensters (bv. `Popup_Debug`, `0_Machine_Specific\ProgrammingTools\`) niet.
  Indentatie: die van de klasse, met spaties, geen mengeling van spaties en tabs.
- Er bestaan ook dode `TranslateComponent()`-methodes: een `public void TranslateComponent()` in een klasse zonder `IF_TranslateComponent` en zonder aanroep (bv. `UC_Joblist_PalletInfo`). Die worden nooit uitgevoerd. Meld ze in de log; zelf aanpassen alleen op vraag.

### 4.3 Encoding en regeleinden
Behoud per bestand de bestaande encoding en regeleinden. Ze verschillen per bestand: de meeste zijn Latin-1/Windows-1252 met CRLF, maar er zijn er ook met LF (bv. `9_Main\Frm_PalletInfo.cs`). Controleer met `file <pad>` vóór je schrijft en kijk achteraf in `git diff` of alleen de bedoelde regels wijzigen → [[Boschert-LaserMachine--ontwikkelomgeving-valkuilen]].

## 5. De resources bijwerken

1. **`UIStrings.resx`**: per nieuwe sleutel een blok achteraan, vóór `</root>`:
   ```xml
     <data name="Start_machine" xml:space="preserve">
       <value>Start machine</value>
     </data>
   ```
   XML-escapen (`&amp;`, `&lt;`, `&gt;`). Begint een tekst met een spatie, dan blijft die spatie in de `<value>` staan (`xml:space="preserve"`). **Regelovergangen** (`\r\n` in de code) schrijf je als `&#xD;&#xA;` in de `<value>`: een rauwe CRLF in XML wordt bij het lezen een losse LF. Zo geeft de resource exact `\r\n` terug en werkt het op elk control, niet alleen in `Frm_MessageBox`.
   - De oude tool deed dit fout: meerregelige teksten werden na de eerste regel **afgekapt** (bv. `Open_clamps_and_remove_plate__r_n_r_npress_cancel_` = "Open clamps and remove plate.", 14 sleutels met `_r_n` in LaserMachine), en andere staan er met letterlijke `\r\n`-tekens (die `Frm_MessageBox` omzet, zie [[Boschert-LaserMachine--ontwikkelomgeving-valkuilen]]). Pas die oude waarden alleen aan op vraag van de gebruiker.
2. **`UIStrings.zu.resx`**: exact dezelfde blokken erbij.
3. **`UIStrings.Designer.cs` opnieuw genereren** met ResGen, zoals de tool deed. ResGen staat bij de tool:
   ```
   cd R:\Projects\Boschert\BOSHERT_LaserMachine\Resources\Languages
   R:\Tools\AUT_TranslationHelper_C\bin\Debug\temp\ResGen.exe /publicClass UIStrings.resx /str:csharp,BoschertCNC.Resources.Languages,UIStrings,UIStrings.Designer.cs
   ```
   Common: zelfde, met namespace `Boschert_Functions.Resources.Languages`. **`/publicClass` is verplicht**: zonder wordt de klasse `internal`, en Common's `UIStrings.Culture` wordt van buiten de assembly gebruikt. Met `/publicClass` bevat de diff enkel de nieuwe properties en het attribuut (`"4.0.0.0"` in plaats van de VS-versie). De waarschuwing `RG0000 ... base name` is normaal. ResGen maakt daarbij ook een `UIStrings.resources`. Die hoort niet in het project: verwijder hem.
   - Alternatief: het bestand openen en bewaren in Visual Studio (custom tool `PublicResXFileCodeGenerator`). De huidige Designer.cs is zo gemaakt (`StronglyTypedResourceBuilder` "18.0.0.0").
   - Lukt geen van beide, dan voeg je per sleutel een property toe in hetzelfde patroon (`public static string <sleutel> { get { return ResourceManager.GetString("<sleutel>", resourceCulture); } }`) en zeg je dat in het rapport.
4. **Ongebruikte sleutels niet wissen** zonder vraag. Ze kunnen nog vertalingen dragen. Lijst ze alleen op in de log.

## 6. Werkwijze van een ronde

1. **Vooraf**: `git status` in beide repo's. Staat er niet-gecommitteerd werk, zeg dat en stel voor eerst te committen, want de ronde herschrijft veel bestanden en een diff moet nakijkbaar blijven. Werk niet terwijl BoschertCNC2.exe draait als je daarna wil bouwen.
2. **Bereik**: standaard de `.cs`-bestanden die gewijzigd zijn sinds de laatste ronde = de laatste commit die `Resources/Languages/UIStrings.resx` wijzigde (`git log -1 -- Resources/Languages/UIStrings.resx`), plus niet-gecommitteerde wijzigingen. Bij een `.cs` neem je ook zijn `.Designer.cs` mee, en omgekeerd. Volledige ronde alleen op vraag. De laatste ronde was op 18/11/2026 (zie de jongste `Vertaallog_CS_*.md`).
3. **Inventaris** per bestand met de regels van §2: welke literals worden vertaald, met welke sleutel (§3: hergebruikt of nieuw), welke designerteksten, welke twijfelgevallen. **Toon de inventaris aan de gebruiker vóór je schrijft** als er twijfelgevallen of meer dan een handvol nieuwe teksten zijn.
   - Gebruik daarvoor het script `scan.py` naast deze skill (lees en draai het enkel bij een ronde): `python -I scan.py` schrijft per repo `inventory_LM.json` / `inventory_FC.json` in de huidige map (start het vanuit de scratchpad). Het past §2 en §3 toe, markeert twijfelgevallen (`doubt`), `$""` (`kind: interp`) en `+`-concatenatie, en vergelijkt per form de designerteksten met de huidige `TranslateComponent()` (`missing`/`extra`). Het schrijft niets in de projecten. Het oordeel over logteksten (`Logger?.Add`, `IfLogging`, `Logging.AddToLog`, `Program.Log.Add` met een `$""`) doe je zelf: die zijn niet te vertalen, ook als het script ze als `plain` of `interp` geeft.
4. **Herschrijven** (§4) en **resources bijwerken** (§5).
5. **Bouwen** als controle: zie [[Boschert-LaserMachine--ontwikkelomgeving-valkuilen]] voor csproj, commando en foutfilter. Een ontbrekende sleutel geeft `CS0117 'UIStrings' does not contain a definition for …`.
6. **`git diff`** nakijken op ongewenste encoding- of regeleindewijzigingen en op de `string.Format`-omzettingen.
7. **Wijzigingslog** schrijven: `R:\Projects\Boschert\BOSHERT_LaserMachine\bin\Debug\languages\Vertaallog_CS_<jjjjMMdd_HHmm>.md` met per bestand: nieuwe sleutels (sleutel = tekst), hergebruikte sleutels, designerteksten, omgezette `$""`/concatenaties, overgeslagen twijfelgevallen met reden, ongebruikte resx-sleutels, en afwijkingen zoals zu ≠ basis.
8. **Talen bijwerken**: zie §6b. Wijzigde ook de PLC-kant, doe die ronde eerst → [[Boschert-LaserMachine--plc-teksten-vertalen]].

## 6b. Duits en Frans: `UIStrings.de.resx` / `UIStrings.fr.resx` (sinds 18/11/2026)

**Beslissing van de gebruiker (18/11/2026):** Duits en Frans staan als `UIStrings.de.resx` en `UIStrings.fr.resx` in `Resources\Languages\` van **beide** projecten en zijn als `EmbeddedResource` opgenomen in `BoschertCNC - WithLib.csproj` en `Boschert_Functions.csproj`. Elke build maakt daaruit `bin\Debug\de\` en `bin\Debug\fr\` `BoschertCNC2.resources.dll` + `Boschert_Functions.resources.dll`. **De resx is de bron.** Een DLL die TranslationManager in `de\`/`fr\` schrijft, wordt bij de volgende build overschreven. Voor de en fr werk je dus in de resx, niet in TranslationManager.

Na elke vertaalronde (nieuwe sleutels in `UIStrings.resx`):
1. **Elke sleutel** van `UIStrings.resx` moet ook in `UIStrings.de.resx` en `UIStrings.fr.resx` staan. Een ontbrekende sleutel toont gewoon Engels (geen fout), dus controleer het aantal met ResGen ("Read in N resources" gelijk aan de basis).
2. **Bron van de vertaling, in deze volgorde** (opdracht van de gebruiker): (a) `bin\Debug\languages\AllLanguages.csv` (`Default;de;fr`, sleutel = Engelse tekst, UTF-8 met BOM, `;` als scheiding, `\r\n` letterlijk), eerst exacte match, daarna match zonder verschil in spaties/hoofdletters; (b) voor Duits: de vorige Duitse vertaling (backup van de oude DLL in `bin\Debug\languages\old\de_dll_backup_20261118\`, of de huidige `UIStrings.de.resx`); (c) anders vertaalt Claude zelf.
3. **Controle per vertaling**: dezelfde plaatshouders (`{0}`, `{1:0.00}`) als het Engels, anders verwerpen. Leidende en volgende spaties van het Engels overnemen. Regelovergangen als `&#xD;&#xA;`. Een letterlijke `\r\n` in het Engels (voor `Frm_MessageBox`) blijft letterlijk.
4. **Terminologie bij eigen vertalingen**:

   | Engels | Duits | Frans |
   |---|---|---|
   | plate | Tafel/Blech | tôle |
   | clamp | Zange | pince |
   | stamp / die | Stempel / Matrize | poinçon / matrice |
   | skeleton | Restgitter | squelette |
   | homing | Referenzfahrt | prise d'origine |
   | nozzle | Düse | buse |
   | loader / portal | Belader / Portal | chargeur / portique |
   | toolpost | Werkzeugwechsler | porte-outils |
   | stripper | Abstreifer | dévêtisseur |
   | stud welding | Bolzenschweißen | soudage de goujons |
   | PLC | SPS | automate |
   | interlock | Verriegelung | verrouillage |

   Identifiers en debugteksten (`button1`, `label1`, `ErrorText1`, `ActualPosition`, ...) en productnamen (FiberLaser, CombiLaser, Revo3) blijven ongewijzigd.
5. **Kwaliteit van `AllLanguages.csv`**: het Frans (en deels het Duits) is machinevertaling met duidelijke fouten, bv. "Type" → "Taper", "Die down" → "Se calmer", "Homing" → "Retour au bercail", "Stamp" → "Tampon", "Stripper" → "Strip-teaseuse", "Clamps are closed" → "Fehler quittieren {1}". Ze worden toch overgenomen (opdracht van de gebruiker), behalve als de plaatshouders niet kloppen. Een nalezing door een vertaler is nodig. De reviewlijst `bin\Debug\languages\UIStrings_de_fr_review_<datum>.csv` (sleutel; Engels; Duits; bron; Frans; bron) toont waar elke vertaling vandaan komt.
6. **Een taal zichtbaar maken**: de taalmap naast de exe heeft een vlag nodig (`de\de.png`, `fr\fr.png`, gekopieerd uit `old_languages\fr\FR.png`). Die staat niet in git en wordt niet door de build gemaakt.
7. Andere talen (nl, ...) gaan nog via TranslationManager, of op dezelfde manier als een `UIStrings.<code>.resx` + csproj-regel als de gebruiker dat vraagt.

## 7. Hoe de vertalingen bij runtime geladen worden

Bron: `BOSCHERT_Common\1_Classes\Settings\Languages.cs`, `ProgramTools_Translation.cs`, `9_Main\Popup\Popup_Languages.cs`.

- **Een taal bestaat** als er naast de exe een submap is met `BoschertCNC2.resources.dll` **en** een `.png` of `.jpg` (de vlag). Zonder afbeelding verschijnt de taal niet in de keuzelijst. De mapnaam is de taalcode (`de`, `fr`, ...).
- `SetLanguage(code)` zet `Thread.CurrentThread.CurrentUICulture`. Leeg of `EN` zonder `EN`-map → cultuur `EN` → geen satellite → de Engelse teksten uit de hoofd-assembly. `zu` wordt bij runtime dus niet gebruikt. Het is alleen de referentie voor TranslationManager.
- Na een taalwissel loopt `TranslateAllControls(control)` recursief alle controls af en roept `TranslateComponent()` aan op alles wat `IF_TranslateComponent` implementeert. Teksten die in gewone code gezet zijn (`lbl.Text = UIStrings.X` buiten `TranslateComponent`) worden pas opnieuw vertaald als die code opnieuw loopt.
- Dezelfde taalmappen bevatten de PLC-tekstbestanden (`Fiber.plc.txt`, `Common.plc.txt`, `Combi.plc.txt`, `CU.plc.txt`). `TransferLanguagesToPlc` uploadt die via FTP naar `Languages/<CODE>/` op de controller. Alleen `.plc.txt` wordt geüpload, geen `.plc.wtxt`.
- Toestand `bin\Debug` op 18/11/2026: `zu\` (referentie), `de\` en `fr\` (DLL's uit de resx, met vlag; de PLC-bestanden in `de\` staan er alleen als `.plc.wtxt` en worden dus niet geüpload; `fr\` heeft nog geen PLC-bestanden). `languages\` is de werkmap van de vertaalrondes en `old_languages\` een oud restant; geen van beide wordt door het programma gelezen.
- Satellites testen kan niet met `Assembly.LoadFile` + `ResourceManager` in PowerShell (die zoekt satellites naast `powershell.exe` en geeft Engels terug). Lees de satellite-DLL zelf met `ResourceReader` op `GetManifestResourceStream`.

## 8. Valkuilen

- **Engelse tekst herformuleren** = nieuwe sleutel = vertaling weg in alle talen. Een tikfout verbeteren ("to far" → "too far") kost dus een hervertaling. Doe het alleen bewust en zet het in de log.
- **Lange teksten** die pas na 50 tekens verschillen krijgen een volgnummer. Controleer bij een nieuwe lange tekst of de stam al bestaat.
- **Eén tekst = één sleutel** in de hele assembly. Dezelfde zin op twee plaatsen deelt de vertaling.
- **Nooit met de hand in `TranslateComponent()` schrijven** buiten een ronde; bij de volgende ronde verdwijnt het.
- **`Translation.xml` niet verbouwen** zonder vraag. Het bestand blijft bruikbaar voor wie toch nog de GUI-tool draait.
- De oude tool las `.Designer.cs` als UTF-7: umlauten, `°` of een `+` in designerteksten kunnen in oudere resx-items verminkt staan, en er bestaan dubbele sleutels voor dezelfde tekst (`_90__row_1`/`_90__row_11`, `N__of_plates__`). **Staat er voor een designercontrol al een regel in `TranslateComponent()` met een sleutel waarvan de tekst overeenkomt (niet-ASCII-tekens buiten beschouwing), behoud die sleutel.** Maak geen nieuwe.
- Een bestaande sleutel met dezelfde tekst in andere hoofdletters telt niet als dezelfde tekst ("Clamps to far …" krijgt `Clamps_to_far_for_skeleton_removal1` naast de bestaande in kleine letters).
- Bij het herbouwen van `TranslateComponent()` verdwijnen soms regels. Dat is juist als het control niet meer in de designer staat of als de regel een duplicaat was (bv. `cmd_CheckOPC_Certificates` stond er twee keer). Controleer in de designer dat dat zo is voor je het aanvaardt.
- Sommige designerbestanden heten `.designer.cs` (kleine d, bv. `Frm_Maintenance.designer.cs`) en git volgt sommige bestanden onder twee schrijfwijzen van de map (`ToolDetails/` en `Tooldetails/` in Common). Op Windows is dat één bestand: verwerk het maar één keer en verwacht het dubbel in `git diff --stat`.
- `git -c core.autocrlf=false diff` toont elk bestand als volledig gewijzigd (de repo bewaart LF, de werkmap CRLF). Gebruik gewoon `git diff`.

## 9. Waar zoeken bij een concrete vraag

| Vraag | Kijk |
|---|---|
| tekst blijft Engels | staat hij als literal in de code (§2 filter?), staat de sleutel in de satellite van die taal (TranslationManager), loopt `TranslateComponent()` voor die control (§7)? |
| infotekst (Info-vinkje) blijft Engels | staat de `Text_Information`-regel in `TranslateComponent()` van die form/UC (§4.2)? |
| taal niet in de keuzelijst | ontbreekt `<code>.png` of `BoschertCNC2.resources.dll` in de taalmap (§7) |
| `CS0117 … UIStrings` | sleutel staat in de code maar niet in `UIStrings.Designer.cs` → §5 stap 3 |
| welke sleutel krijgt deze tekst | §3 |
| mag deze tekst vertaald worden | §2, bij twijfel niet |

## Geanalyseerd (18/11/2026)

- Tool `R:\Tools\AUT_TranslationHelper_C` v1.0.0.3: `ProjectAnalyser\Filter.cs` (`IsFilter`, `CheckContext`), `GetAllStrings.cs` (`GetTextCs`, `GetTextDesigner`, `MakeCsUIstrings`, `CheckUINames`), `ReplaceStringToUIString.cs`, `Replace_ToString_StringFormat.cs`, `CreateUIstringsTXT.cs`.
- LaserMachine: `Translation.xml`, `Resources\Languages\UIStrings.resx` / `.zu.resx` / `.Designer.cs`, `BoschertCNC - WithLib.csproj`, `9_Main\Popup\Cycle\Popup_Clamps.cs` (voorbeeld `TranslateComponent`).
- BOSCHERT_Common: `Translation.xml`, `Resources\Languages\UIStrings.*`, `1_Classes\Settings\Languages.cs`, `1_Classes\Static\ProgramTools_Translation.cs`, `9_Main\Popup\Popup_Languages.cs`.
- Infoteksten: `2_UserControls\NewControls\UC_ParameterText.cs`, `UC_BaseControl.cs` (`checkInfoRequest`), `2_UserControls\Adjusted controls\MyTouchEditBox.cs` (`onOpenKeyboard`), `1_Classes\Static\ProgramTools.cs` (`SetTEB`), `2_UserControls\BaseParameterFormLayout\UC_BaseParameterLayout.cs` en `9_Main\Popup\Popup_ToolDetails.cs` (`onEditBoxInfoRequest`).
