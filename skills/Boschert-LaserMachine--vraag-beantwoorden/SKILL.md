---
name: Boschert-LaserMachine--vraag-beantwoorden
description: Standaardaanpak voor ELKE vraag of storing rond het Boschert-project (FiberLaser/CombiLaser/MPL4020, BoschertCNC + PLC) - foutmelding of activeError ("GCode file: X<minimum", "Position X to low", "Illegal ... parameter"), machine stopt/wacht/weigert te starten, programma of exportbestand gedraagt zich vreemd, "waarom doet de machine dit", "wat moet de klant doen". Legt vast hoe je de oorzaak opzoekt, wat vast staat (job, machine-instellingen, posities, maxima) en wat de klant wel kan wijzigen (klemposities in de popup, tool- en snij-instellingen), en hoe je het antwoord formuleert: eenvoudig, zonder interne uitleg, met een duidelijke actie voor de klant. Machine-instellingen wijzigen is de laatste redmiddel. Verwijst voor G-code naar Boschert-LaserMachine--gcode-file-analysis.
---

# Boschert - een vraag of storing beantwoorden voor de klant

Gebruik deze skill **eerst** bij elke vraag over het Boschert-project. Het antwoord is voor de **klant/bediener**, niet voor een programmeur.

## Stap 0 - Kan je online meekijken? Zeg het METEEN

Bij elke vraag over een live waarde of de actuele toestand (`PCComm.Stat.sError`, een variabele, "wat is er nu mis", "wat staat er in ...") controleer je **als allereerste** of je online mee kan kijken: `mcp__CodesysServer__ListInstances` + een geslaagde `GetOnlineState`/`ReadVariables`, en voor de PC-kant `mcp__boschert__GetState`.

- **Lukt dat niet** (geen instantie, `GetOnlineState`/`ReadVariables` geeft een fout, `boschert`-MCP `ECONNREFUSED`, PLC niet ingelogd): zeg dat **in je eerste zin** - "Ik kan niet online meekijken, daarom kan ik de actuele waarde van X niet geven" - en zeg wat er nodig is (inloggen, verbinding herstellen). Doe dat vóór je code of DiagViewer doorzoekt.
- Wat je daarna uit code of DiagViewer-historiek haalt, noem je **achteraf-/bronanalyse**, nooit "de waarde". Geef geen afgeleide of waarschijnlijke waarde van een live variabele als antwoord, en geen giswerk over wat "waarschijnlijk" de oorzaak was.
- Een code- of DiagViewer-analyse doe je alleen als de gebruiker die wil (of na je melding), en je vermeldt er telkens bij wat je niet kon bevestigen.

## "Wat is er gebeurd?" - kijk naar de DiagViewer-data van VANDAAG

Vraagt de gebruiker wat er gebeurd is / mis ging (zonder tijdstip), dan bedoelt hij het **meest recente** incident. Ga zo te werk:

1. Neem als venster **vandaag** (gebruik de datum uit de context; tijdstippen in de API zijn UTC, lokaal = +2 u in de zomer, +1 u in de winter). Bron: `m4020` (of wat de gebruiker opgeeft).
2. Zit er vandaag niets in (0 records), zeg dat meteen en neem dan de **laatst beschikbare dag** - maar vermeld uitdrukkelijk de datum en het tijdstip van het laatste record, zodat de gebruiker ziet dat het niet van vandaag is. Neem **niet** stilzwijgend een brede periode of oudere incidenten.
3. Zoek binnen dat venster het **laatste** incident (laatste `APP_ERROR`/foutrecords, laatste onderbroken cyclus) en lees de records errond. Geef dat incident als antwoord, niet een overzicht van alles wat de dagen daarvoor misging.
4. Combineer het met de live-waarde uit Stap 0 (bv. `PCComm.Stat.sError`) als je online kan meekijken.
5. Een tijdstip dat de gebruiker noemt gaat altijd voor op "vandaag".
6. **Afwezigheid bewijs je nooit met een vrije-tekstzoekopdracht** (bv. `error`): die gaf op 2026-10-08 een onvolledige set (de `APP_ERROR 251:33 <170>Error homing …`-regels ontbraken). Wil je aantonen dat een fout NIET in de lijst staat, filter dan op `header:APP_ERROR` (en/of `header:ErrorList`) in een smal venster rond het moment, en zeg welke query je gebruikte.

## Stap 1 - De werkelijke oorzaak vaststellen

Raad niet; lees wat de machine zelf meldt en zoek daarna de oorzaak.

1. **Machinestatus**: roep `mcp__boschert__GetState` aan (indien beschikbaar). Let op `errorActive`, `activeError`, `activeWarning`, `chosenBolt`, `loaderActive`, `stStatus.stGCode` (figuur-/punt-/regelnummer) en de statusvlaggen (`xSercosOk`, `xDoorClosed`, `xClampsClosed`, ...).
2. **Gaat het over een G-code-/exportbestand** (foutmelding noemt een regel `N....`, een figuur, een usercode)? Open dan [[Boschert-LaserMachine--gcode-file-analysis]] en volg de verwijzing daarin naar de juiste diepteskill. Het bestand staat in `exportFile`/`gcodeFile` uit `GetState` (zie "Waar je aan data geraakt") en is rechtstreeks leesbaar.
3. **Gaat het over een PLC-gedrag** (cyclus blijft hangen, stopt, wacht)? Gebruik de CODESYS MCP-tools (`mcp__CodesysServer__*`; eerst `ListInstances`). Zonder verbonden instantie: zeg dat tegen de gebruiker en probeer niet langs het bestandssysteem. Lees live waarden **één variabele per `ReadVariables`-aanroep** als een gebundelde aanroep "Ambiguous match" geeft.
4. **Gaat het over een instelling** (snijparameters, tools, machine-instellingen)? Zoek ze op via de settingsskills: [[Boschert-LaserMachine--plc-settings]] (wegwijzer PLC-instellingen), [[Boschert-LaserMachine--settings-cuttingsettings]], [[Boschert-LaserMachine--settings-toolsettings]], [[Boschert-LaserMachine--settings-programsettings]], [[Boschert-LaserMachine--settings-files]].
5. **Zoek de volledige oorzaak**, niet alleen de plaats waar het misgaat. Een foutmelding op regel N1620 is vaak het eerste moment waarop iets wordt gecontroleerd, niet de reden. Rekening met cijfers: toets het getal in de melding aan de bron (job, instelling, limiet) tot het klopt.

## Waar je aan data geraakt (rechtstreeks leesbaar)

`mcp__boschert__GetState` geeft naast de status vier gegevens waarmee je **alle data van het draaiende programma rechtstreeks kan lezen** - vraag de gebruiker dus niet om bestanden of waarden door te geven:

| Veld in `GetState` | Wat het is | Wat je ermee doet |
|---|---|---|
| `machineType` | Het actuele machinetype (bv. `MPL4020`) | Bepaalt welke formules/instellingen gelden (bv. de `refposX`-formule per machinetype). Gebruik nooit een type uit een voorbeeld of eerdere sessie. |
| `settingsDirectory` | Map met **alle settings van het programma** (bv. `Settings.xml`, `Cutting.xml`, `Tools.json`, `ToolPost.json`, `StudWelding.xml`, `Plates.xml`, `PLC_*.json`, `Persistent.xml`, `UI.xml`, `Backup.*.zip`) | Lees de bestanden rechtstreeks met de leestool. Wat welk bestand bevat: [[Boschert-LaserMachine--settings-files]]; per bestand de velden: de settings-skills uit stap 1.4. |
| `exportFile` | Pad naar het huidige exportbestand (usercodes + G0/G1/G2/G3-regels) dat naar de PLC gaat | Lees de regel uit de foutmelding (bv. `N1620`) en de regels errond. Betekenis: [[Boschert-LaserMachine--gcode-file-analysis]]. |
| `gcodeFile` | Pad naar het huidige G-code-bronbestand | Idem; vergelijk met het exportbestand om te zien wat de executionlist eraan toevoegde of verplaatste. |

Regels:
- Gebruik **de paden uit `GetState`**, niet een gok. Het pad kan op een andere machine of na een herstart anders zijn (hier: `R:\Projects\Boschert\BOSHERT_LaserMachine\bin\Debug\...`, 2026-10-01).
- In `settingsDirectory` staan ook een eigen, **oude** `export.txt` en `gcode.txt` (klein, andere datum). Dat zijn niet de actuele bestanden: lees die van `exportFile`/`gcodeFile`.
- `ExecList.json`, `LastExport.txt` en `LastCuttingList.txt` in `settingsDirectory` zijn de laatst opgebouwde executionlist/export/snijlijst; handig om te zien wat de laatste cyclusstart opleverde (afgeleid uit bestandsnamen en tijdstempels, niet zelf doorgelezen).
- Alleen lezen. Wijzig geen settingsbestand terwijl het programma draait; stel een wijziging voor en laat de gebruiker ze doen (zie groepen in stap 2).
- Is `GetState` niet beschikbaar, zeg dat en vraag de paden aan de gebruiker.

## Stap 2 - Wat staat vast, wat kan de klant wijzigen?

Zet elk betrokken gegeven in één van deze groepen. Zoek eerst een oplossing in groep A, dan B; groep C is de laatste redmiddel.

| Groep | Wat | Voorbeelden | Mag de klant dit wijzigen? |
|---|---|---|---|
| **Vast (job)** | Wat de klant zelf aanlevert als opdracht | plaatafmetingen en -dikte (`G204`), tekening/figuren, materiaal | Nee - dit is de opdracht. De oplossing moet hiermee kloppen. |
| **Vast (machine)** | Fysieke en ingestelde machinegegevens | referentiepositie van Bolt1/Bolt2, asmaxima en -minima, loaderkant (`etLoaderConfig`), welke bolt bij loader hoort (loader = Bolt2 = linkerkant, zonder loader = Bolt1 = rechterkant; de bediener kan het bolt-icoon omwisselen als er geen cyclus loopt) | Nee, behalve als laatste redmiddel (zie groep C). |
| **A - Wijzigbaar door de klant** | Keuzes die de bediener tijdens het werk maakt | klemposities/grijperposities in de klemmenpopup, bolt-icoon omwisselen (geen cyclus actief), plaat anders leggen/draaien/flippen, herstart met Recover | Ja |
| **B - Wijzigbaar door de klant** | Gereedschaps- en snij-instellingen | snijparameters per materiaal/gas/dikte, tool-instellingen (pons-, wiel-, lasbouttools, lasboutprogramma's) | Ja - dit zijn de instellingen waar de klant normaal aan mag. |
| **C - Laatste redmiddel** | Machine-instellingen: posities, maxima, referenties, veiligheidsafstanden | `G_stMachine.stSettings`, `G_stMachineCombi.stSettings`, `G_stMachineLoader.stSettings` | Meestal komt de klant er niet aan. Stel het alleen voor als er geen oplossing in A of B bestaat, en zeg erbij dat het met de machinebouwer/service moet afgesproken worden. |

Onbekend/niet bevestigd: of de **programma-instellingen** (`ProgramSettings`, bv. blending, flycut, afvalbak) voor de klant wijzigbaar zijn. Vraag het de gebruiker voor je zo'n instelling als klantactie voorstelt.

## Stap 3 - Het antwoord formuleren

Schrijf in de taal van de vrager, in gewone woorden. **Kort en direct**: begin met de oorzaak, meteen gevolgd door de remedie. Geen C#/CODESYS-jargon, **geen G-codes of usercodes (G310, G01, ...), geen regelnummers (N1620), geen bestandsnamen**, geen uitleg over hoe het programma intern werkt - de klant begrijpt die niet. Bouw het antwoord zo op:

1. **Oorzaak** (1-2 zinnen): wat er mis is, met de cijfers die ertoe doen (bv. "de laatste grijperpositie is te klein: 2406 mm, het moet minstens 2790 mm zijn"). Gebruik het minimum als vaste, ronde waarde die de klant kan invoeren.
2. **Wat staat vast?** (1 zin, alleen als nuttig): wat de klant niet kan wijzigen (plaatbreedte, positie van de bolt), zodat hij niet zoekt in de verkeerde richting.
3. **Wat moet de klant doen?** Een kort genummerd stappenplan (welk scherm, welke waarde, welke knop). Eerst wat de klant zelf kan (groep A of B). Alleen als dat niet volstaat: één regel laatste redmiddel (groep C): contact met de service.
4. **Is er niets te doen?** Zeg dan "dit is normaal gedrag, geen actie nodig" of "dit moet door de service opgelost worden".

Laat weg: marges en tips ("voor de zekerheid iets verder"), controles die de klant niet hoeft te doen (wat er in het exportbestand moet staan), en opmerkingen over wat je zelf nog nagekeken hebt of nog zou kunnen nakijken. Die interne bevindingen hou je voor jezelf, tenzij de gebruiker erom vraagt.

Regels:
- Maximaal één oorzaak per antwoord; bij meerdere mogelijke oorzaken zeg je welke je gecontroleerd hebt en welke niet.
- Noem alleen waarden die je gelezen hebt (uit de status, het bestand of de PLC). Een afgeleid cijfer markeer je als berekend.
- Kan je de oorzaak niet vaststellen (geen verbinding met de PLC, bestand niet beschikbaar), zeg dat **meteen als eerste zin** (zie Stap 0) en vraag wat nodig is - geen gok.
- Wil de gebruiker zelf wel de interne uitleg (programmeurstaal), geef die dan op uitdrukkelijk verzoek, apart van het klantantwoord.

## Voorbeeld (echt geval, ter illustratie van de toon)

Machine meldt: `GCode file: X<minimum (-1869,00<-1486,01) on 'N1620  G01 X-1868.995 Y100.005'`. Loader actief, Bolt2, plaat 3000 mm breed, grijperposities `546 1194 1794 2406`.

Oorzaak (gecontroleerd): de laatste grijper staat te ver links op de plaat. Bij deze plaat en Bolt2 moet hij minstens op 2789 mm staan; nu staat hij op 2406 mm (383 mm te ver).

Vast: de plaatbreedte (opdracht) en de positie van Bolt2 (machine).

Antwoord aan de klant (zo kort moet het zijn):
> De laatste grijperpositie is te klein (2406 mm). Voor deze plaat moet de laatste grijper minstens op 2790 mm staan.
> 1. Open de klemmenpopup bij het starten van de cyclus.
> 2. Zet de laatste grijper op 2790 mm of verder.
> 3. Start de cyclus opnieuw.
> Lukt dat niet, neem dan contact op met de service.

## Aandachtspunten

- De minimumpositie 2790 in het voorbeeld hoort bij dit geval (MPL4020, Bolt2, plaat 3000 mm; berekend 2789, afgerond naar boven op 2790 als in te voeren waarde). Bereken ze opnieuw voor een andere plaat of machine; neem het getal niet over.
- De indeling in groepen hierboven is door de gebruiker vastgelegd (job en machine-instellingen vast, posities en maxima laatste redmiddel, tool- en snij-instellingen wijzigbaar). Vul de tabel enkel aan na overleg.
- Bij elke twijfel of iets door de klant te wijzigen is: vraag het de gebruiker.

## Geanalyseerd / afgeleid van

- Live-sessie op project `CombiLaser4020_ME2.2.2_V2.23.0.2_temp` (poort 52301), 2026-10-01: `mcp__boschert__GetState`, PLC-variabelen `G_stMachine.stSettings.stOptions.etLoaderConfig`, `CONFIG[1].stMotion.lrMinPosition`/`lrMaxPosition`, `G_stMachine.stSettings.stMechanics.stPlateReference_Bolt1/2.lrX`.
- BoschertCNC `PathExecution_ExecuteList.cs` (`ClampsPositionClass`-tak, MPL4020-formule `refposX`).
- Regenereer het voorbeeld als de MPL4020-formule of de limietcontrole wijzigt.
