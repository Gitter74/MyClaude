---
name: Boschert-LaserMachine--gcode-file-analysis
description: Gebruik deze skill wanneer iemand een concrete vraag stelt over EEN gcode-/exportbestand van de Boschert-lasermachine (bv. "waarom doet figuur 4 dit", "waarom staat deze regel erin", "waarom stopt/faalt het programma bij N1234", "wat betekent deze G-code-regel") en het antwoord voor een machinebediener moet zijn, niet voor een programmeur. Wijst de weg naar de juiste diepteskill (ProcessFigures / CreateExportFile / executeExecutionList / usercodes-tabel / settings-bestanden) en legt vast hoe het antwoord opgebouwd moet zijn: welk figuur/commando, waarom de data zo is, en wat de bediener eronomiddellijk mee kan.
---

# BoschertCNC - een GCode-/exportbestand analyseren voor een bediener

## Hoe een antwoord opgebouwd moet zijn

Bij elke vraag over een gcode-/exportbestand — ongeacht of de vraag zelf technisch geformuleerd is — moet het antwoord altijd drie dingen bevatten, in gewone-mensen-taal (geen C#/CODESYS-jargon tenzij de vrager daar expliciet om vraagt):

1. **Over welk figuur of commando gaat dit?** Noem het figuurnummer (`ID=`, zichtbaar als `G201;ID=<n>` vóór het betrokken commando) en/of het regelnummer (`N<nnnn>`) uit het bestand, en zeg in normale taal wat er op dat moment gebeurt (bv. "dit is figuur 4, een ponsbewerking met matrijs", niet enkel "G505").
2. **Waarom staat de data zo?** Herleid dit naar de instelling/keuze die dit veroorzaakt — een materiaalparameter, een klempositie-keuze uit de popup, een tool-selectie, een instelling in een settingsbestand, een expliciete keuze van de operator zelf tijdens het opstarten. Gebruik de dieptere skills hieronder om de echte oorzaak te vinden, niet enkel de code te parafraseren.
3. **Wat kan de bediener eraan doen?** Elk antwoord moet eindigen met een concreet, uitvoerbaar vervolg — welke instelling aanpassen, welk scherm openen, welke knop indrukken, of "dit is normaal gedrag, geen actie nodig." Een antwoord dat enkel verklaart maar niets aanreikt is onvolledig.

Voorbeeld van de juiste toon: *"Dit is figuur 3 (ponsfiguur, tool 'Ø8mm rond'). De machine ponst hier met de actieve matrijs (G505) in plaats van met de stamp, omdat deze tool in de toolinstellingen als 'actieve matrijs'-type staat. Als je wil dat dit gat met de stamp geponst wordt, wijzig je het toolttype in het gereedschapsscherm (Tools) en genereer je het programma opnieuw."* — niet enkel *"G505 = ponsen met actieve matrijs."*

## De pijplijn (overzicht — zie de diepteskills voor details)

```
1_Classes/Data/clsData.GetAllOriginalFigures()   ruwe tekening/DXF/CadCam/GCode-readback → ProcessedFigures
        │
        ▼
[[Boschert-LaserMachine--process-figures]]        ProcessMotionClass.ProcessFigures()
        │  → Data.Execution.Figures (figuren, genummerd, elk met snijtype/pons-/lasboutpunt/loader-info)
        ▼
[[Boschert-LaserMachine--create-exportfile]]      ProcessMotionClass.CreateExportFile()
        │  → klemmenpopup-wizard (Popup_Clamps) → ExecutionClass.List (typed stappen: klemmen/rotatie/flip/figuurgroepen)
        ▼
[[Boschert-LaserMachine--executionlist-to-exportfile]]   ProcessMotionClass.executeExecutionList()
        │  → het letterlijke exportbestand: usercodes (>100) + ruwe G0/G1/G2/G3-bewegingsregels
        ▼
ProcessMotionClass.CheckGCodeFile (GCodeDataCheck.cs)     valideert het geschreven bestand (niet diepgaand onderzocht)
        │
        ▼
FB_UserCode.CheckCode / ExecuteCode (CODESYS PLC)         zie [[Personal-Boschert-LaserMachine--usercodes]]
```

Kort: elke regel in het exportbestand is óf een kale bewegingscode (`G0/G1/G2/G3`, rechtstreeks gekopieerd uit een tijdelijk DXF-bestand per figuur) óf een **usercode** (getal >100, bv. `313;BOLT2;x=0`) waarvan de volledige parametertabel al in [[Personal-Boschert-LaserMachine--usercodes]] staat. Deze skill zelf documenteert geen usercode-parameters opnieuw — enkel *wélke stap in de pijplijn* elke regel produceert, zodat je van "deze regel klopt niet" naar "dit is de plek in de C#-code die dat besliste" kan navigeren.

## Welke diepteskill voor welke vraag

| Vraagtype | Skill |
|---|---|
| Figuurnummer/-volgorde klopt niet, verkeerd snijtype/marking/filmburning op een figuur, flycut-figuren zien er anders uit dan verwacht | [[Boschert-LaserMachine--process-figures]] |
| Klemmenpopup verschijnt (niet) zoals verwacht, figuur geweigerd als "onbereikbaar", verschil Restart/nieuwe-start/Recover, waar de executionlist/exportbestand op schijf staat | [[Boschert-LaserMachine--create-exportfile]] |
| Een concrete regel/usercode in het exportbestand verklaren, loader-preload-commando's (G8xx) niet/verkeerd bovenaan, wat er anders is na een tiptouch-/crashherstel | [[Boschert-LaserMachine--executionlist-to-exportfile]] |
| Wat een specifieke usercode/parameter betekent (G200, G304, G502, G810, ...) | [[Personal-Boschert-LaserMachine--usercodes]] |
| Waar een instelling (snijparameters, tools, plaatafmetingen, ...) op schijf staat en wie ze laadt/opslaat | [[Personal-Boschert-LaserMachine--settings-files]] |
| Vraag gaat over het PLC-gedrag zélf (waarom stopt de cyclus, blijft hij hangen, ...) i.p.v. de inhoud van het bestand | gebruik de CODESYS MCP-tools rechtstreeks (zie hieronder) — dit is geen C#-analysevraag meer |

## Het bestand zelf opvragen

- **Het gcode-/exportbestand en het bijhorende executionbestand** kunnen via de Boschert MCP-tools opgevraagd worden wanneer die verbonden zijn (controleer de beschikbare `mcp__Boschert*`/vergelijkbare tools in de sessie — niet aangenomen aanwezig, check eerst). Zonder verbonden MCP: het bestand staat lokaal op de PC waar BoschertCNC draait, pad via `FILES.DefaultExportFile`/`FILES.BackupExportFile` (extern gedefinieerd, zie [[Boschert-LaserMachine--create-exportfile]]).
- **De actuele PLC-status terwijl het bestand uitgevoerd wordt** (welke usercode nu actief is, welk figuurnummer, foutmeldingen) lees je via de CODESYS Server MCP-tools (`mcp__CodesysServer__ReadVariables` op `G_fbUserCodes.q_stFeedback.*`, `stExecuteUserGCodes[...]`, ...) op de live PLC-instantie — zie [[Personal-Boschert-LaserMachine--usercodes]] voor de struct-velden. Dit combineert goed met bovenstaande: het exportbestand zegt wat er *zou moeten* gebeuren, de PLC-status zegt wat er *nu echt* gebeurt.
- Voor historische/gelogde gebeurtenissen (wat er tijdens een eerdere cyclus gebeurde) kan de DiagViewer-skill (`Team-Diagviewer--queries`) relevant zijn.

## Aandachtspunten

- De pijplijnnamen in de C#-code zijn **misleidend geordend**: `CreateExportFile()` schrijft zelf geen bestand (dat doet `executeExecutionList()`), en `ProcessFigures()` — niet een aparte "CreateExecutionList"-methode — is wat de auteur zelf "de executionlist" noemt. Verifieer dus altijd de diepteskill zelf i.p.v. op de methodenaam alleen af te gaan.
- Elke diepteskill hierboven heeft een eigen "Methods/files geanalyseerd"-sectie — als je twijfelt of de skill nog actueel is, vergelijk die lijst met de huidige broncode (`R:\Projects\Boschert\BOSHERT_LaserMachine`) en regenereer indien nodig.
- Deze 4 skills dekken samen enkel het pad van plaatdata tot exportbestand. `clsData.GetAllOriginalFigures()` (ruwe tekening → ProcessedFigures, vóór `ProcessFigures()`) en `GCodeDataCheck.CheckGCodeFile` (validatie ná het schrijven) zijn bewust niet diepgaand onderzocht — vraag hier gericht naar als nodig.

## Methods/files geanalyseerd voor deze skill

- `_ReadMe\ReadMe.txt` (`R:\Projects\Boschert\BOSHERT_LaserMachine`, volledig, 46 regels) — de pijplijnkaart van de auteur zelf, brontekst voor het overzicht hierboven.
- Deze skill zelf voegt geen nieuwe code-analyse toe — ze verwijst enkel door naar [[Boschert-LaserMachine--process-figures]], [[Boschert-LaserMachine--create-exportfile]], [[Boschert-LaserMachine--executionlist-to-exportfile]], [[Personal-Boschert-LaserMachine--usercodes]] en [[Personal-Boschert-LaserMachine--settings-files]]. Regenereer haar enkel als de **pijplijnvolgorde zelf** wijzigt (nieuwe/andere stappen), niet bij detailwijzigingen binnen één stap.
