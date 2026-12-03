# Som2Modbus — opties, libraries en commandoregel

Naslag bij de SKILL.md van [[Team-Som2Modbus--conversion]].

## Rasterweergave van Variables to Convert

Met het vinkje **grid** wissel je tussen de tekstweergave en een raster met kolommen
(Variable / Type / Address / UnitID + een optiepaneel per rij). Beide kanten schrijven naar
dezelfde lijst — het raster genereert de tekstregels opnieuw wanneer je terugschakelt.

## Opties per uitvoertype

| Optie | Bij | Doet |
|---|---|---|
| **Convert Only @** | alle | enkel structuurleden waarvan het commentaar met `//@` begint gaan mee |
| **Use dataTypes** | VJD | schrijft naast de CSV ook een `.VJDDataTypes`-bestand met de structuren als échte VJD-datatypes; de variabelen krijgen dan `naam.lid[i]` in plaats van vlakke `naam_lid_i_`-namen |
| **Default scangroup** | VJD/EOTE | de scangroep voor elke regel die zelf geen `Group=` heeft |
| **Object name** | C# | de naam van de hoofdklasse (standaard `PCComm`) |
| **Name space** | C# | wordt `SOMM.<wat je invult>`; leeg = `SOMM.Communication` |
| **Create interface** | C# | genereert `ITF_*`-interfaces plus een `<Objectname>.itfxml` in plaats van de klassen |
| **Implement interface :** | C# | laadt zo'n `.itfxml` en laat de gegenereerde klassen die interfaces implementeren |
| **JSON serializable** | C# | zet `[JsonProperty]`/`[JsonIgnore]` op de leden zodat een structuur offline als JSON bewaard kan worden (vraagt `Newtonsoft.Json.dll`) |
| **Empty directory first** | C# code | wist eerst alle bestanden in de uitvoermap |

De gegenereerde DLL/broncode heeft **`ControllerComm.dll`** nodig; bij *C# library* wordt die
gezocht naast het Som2Modbus-exe. Wat je daarna in je PC-programma krijgt (klassenamen,
`BaseAddress`, `ReadType`/`WriteType`, indexers, `PLCInfo`) staat in
[generated-csharp.md](generated-csharp.md).

De kolomindeling van de VJD-CSV, het `.VJDDataTypes`-XML en het EOTE-tabbestand:
[export-formats.md](export-formats.md).

## Libraries (`.SoM2MLib`)

Structuren die niet in het geëxporteerde programma zelf zitten maar in een **library**, staan
niet in de export. Daarvoor bestaat een tweede exportronde:

1. Open het **library-project** in ME, exporteer het, en converteer die export met uitvoertype
   **Library**.
2. *File → Save Library* schrijft een `.SoM2MLib` in `<exe-map>\Libraries`. Vul in het
   Library-kader de **Namespace** in — die wordt bij elk type opgeslagen zodat het later ook
   als `Namespace.TypeNaam` gevonden wordt.
3. Bij elke gewone conversie loopt Som2Modbus de libraryreferenties van de export af en zoekt
   per referentie het bestand `<exe-map>\Libraries\<Naam>.<Versie>.SoM2MLib`. Ontbreekt het,
   dan komt er `Could not find …` in het log en blijven de types van die library onbekend.

De **globale parameters** van een library (de constanten die je in de library manager per
project instelt) worden uit de export gelezen en overschrijven de bijhorende constanten —
zo klopt bijvoorbeeld een `STRING(GPL.StringLength)` met de waarde die dít project gebruikt.

Systeemlibraries worden overgeslagen.

## Instellingen en commandoregel

Som2Modbus kan volledig aangestuurd worden vanuit een script (o.a. vanuit de
Machine-Expert-scriptingtool):

| Argument | Betekenis |
|---|---|
| `/LOAD:<bestand.xml>` | laad dit instellingenbestand (bestaat het niet, dan start hij leeg) |
| `/EXPORTFILE:<bestand.export>` | overschrijf het exportbestand uit die instellingen |
| `/PATH:<map>` | startmap voor de bestandsdialogen |
| `/C` | voer de conversie meteen uit en sluit af |
| `/N` | niet automatisch afsluiten na `/C` |
| `/EXPERT` | toon ook *C# code*, *Analyse*, *Load Library* en het View-menu |
| `/CODESYS` | CODESYS V2.4-modus: uitlijnen op 8 bit in plaats van op de itemgrootte |

> ⚠️ De argumenten worden **naar hoofdletters** omgezet vóór ze verwerkt worden, dus ook de
> paden die je meegeeft. Op Windows maakt dat voor bestandsnamen niet uit, maar reken er niet
> op dat een pad letterlijk terugkomt.

> ⚠️ **Start hem niet vanuit Git Bash.** MSYS zet elk argument dat met `/` begint om naar een
> Windows-pad, dus `/C` en `/EXPERT` komen als `C:/…` binnen en worden nooit herkend: het
> venster gaat open, doet niets en sluit niet. Dat lijkt op een licentieprobleem maar is het
> niet. Gebruik PowerShell/cmd (`Start-Process … -ArgumentList "/EXPERT","/C"`), of zet
> `MSYS_NO_PATHCONV=1`. Of hij echt geconverteerd heeft zie je aan de tijdstempel van
> `Som2Modbus.xml` naast het exe — `DoConvert` schrijft die als eerste stap weg.
