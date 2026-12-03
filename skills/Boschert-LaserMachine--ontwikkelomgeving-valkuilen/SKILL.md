---
name: Boschert-LaserMachine--ontwikkelomgeving-valkuilen
description: Praktische valkuilen bij het ontwikkelen aan BoschertCNC (R:\Projects\Boschert\BOSHERT_LaserMachine) - welk csproj bouwt, build-commando en foutfilter, exe/dll vergrendeld door draaiend proces, twee git-repos (LaserMachine en BOSCHERT_Common), bestandsencodering/regeleinden van .cs en Designer.cs (Latin-1, CRLF), literal \r\n in .resx-teksten en de Frm_MessageBox-oplossing, commit-trailers, en dat de PLC (CODESYS) buiten de C#-repo staat. Gebruik voor je C#-code van dit project wijzigt, bouwt of commit, bij "project build niet", gewijzigde regeleinden in een diff, of een melding die \r\n letterlijk toont.
---

# Ontwikkelomgeving BoschertCNC - valkuilen

Verwant: [[Boschert-LaserMachine--simulatie-testen-via-mcp]], [[Boschert-LaserMachine--joblist-automatisch-doorlopen]].

## Build
- Het gebouwde project is **`BoschertCNC - WithLib.csproj`** (niet `BoschertCNC.csproj`: verouderd, bouwt niet). Nieuwe `.cs`-bestanden moeten in het WithLib-csproj staan.
- Commando: `"C:\Program Files\Microsoft Visual Studio\2022\Professional\MSBuild\Current\Bin\MSBuild.exe" "BoschertCNC - WithLib.csproj" -p:Configuration=Debug -v:m -nologo`; controleer `$LASTEXITCODE`. Resultaat: `bin\Debug\BoschertCNC2.exe`.
- **Filter foutmeldingen niet te smal**: `Select-String " error "` miste een `error CS1501`. Gebruik `Select-String -NotMatch warning` op de laatste regels, of `-v:q` en zoek `error`.
- Een draaiend `BoschertCNC2.exe` (ook in Visual Studio/debugger) vergrendelt `bin\Debug\*.exe/dll`: compileren lukt, kopieren faalt (MSB3027/MSB3021). Sluit de app (zie simulatie-skill) voor je opnieuw bouwt. Draait hij in een sessie van de gebruiker, vraag eerst.
- `BoschertCNC - WithLib.csproj` bouwt ook de gedeelde libs (`R:\Libraries\C#\...`, `BOSCHERT_Common`/`Boschert_Functions.dll`).

## Twee git-repos
- `R:\Projects\Boschert\BOSHERT_LaserMachine` (HMI, branch `develop`; `develop_4020_Claude` is gemerged zodat `develop` gelijk is).
- `R:\Projects\Boschert\BOSCHERT_Common` (gedeelde klassen zoals `Frm_MessageBox`, `MenuForm`, `Files`): **aparte repo**, aparte commit. Er bestaan kopieen zoals `Boschert_c\BOSCHERT_Common`, `BOSCHERT_COMMON_Last4020`: niet bewerken, de levende map is `BOSCHERT_Common`.
- De **PLC** (CODESYS-project `CombiLaser4020_ME2.2.2_V2.26.0.1_Temp.project`, SOMM-map op G:) staat niet in deze repos; wijzigingen via de CodesysServer-MCP gaan niet mee in een C#-commit.
- Commit-berichten eindigen met de `Co-Authored-By`- en `Claude-Session`-regel uit de sessie-instructies. Niets pushen zonder opdracht.

## Bestandsformaat - maak geen regeleinde-ruis
- Veel `.cs` zijn UTF-8 met BOM, `*.Designer.cs` zijn **Latin-1** (bv. `180°` in een string) en regeleinden zijn CRLF. Een script dat `utf-8` leest faalt op `0xb0`; lees `latin-1` en schrijf terug in dezelfde codering en met dezelfde regeleinden.
- Controleer na een scripted edit altijd `git diff --stat`: een wijziging van honderden regels betekent dat regeleinden veranderd zijn -> terugzetten (`git checkout -- <bestand>`) en opnieuw met de Edit-tool op een enkele regel.
- Vermijd Python-strings met `\r\n` in een PowerShell/heredoc-keten (escaping loopt mis); gebruik de Edit-tool.

## Resx-teksten met `\r\n`
In `Resources/Languages/UIStrings.resx` staan 53 waarden met de **letterlijke tekens** `\r\n` (resx kent geen escapes; vb. "The portal loader has not finished his last cycle.\r\n\r\nPress Cancel..."). Die verschijnen letterlijk op een label/MessageBox. Oplossing (centraal): `BOSCHERT_Common/9_Main/Popup/Frm_MessageBox.cs`, `Message`-setter: `value?.Replace("\\r\\n", "\r\n")` (commit `500b42c`). Alleen `\r\n` wordt omgezet (een los `\n` niet, wegens paden als `C:\new\...`). Andere controls dan `Frm_MessageBox` tonen de letterlijke tekens nog steeds. De vertaal-resx (`UIStrings.zu.resx`) is niet aangepast.

## Sessie/omgeving
- Logging: `Program.Log.Add(...)` -> DiagViewer (connection `local`, bron `m4020`, UTC). C#-strings met `//NOTRANS` worden niet vertaald.
- Context: de gebruiker werkt in het Nederlands; code in het Engels.
- Memory van de sessie: csproj-keuze, DiagViewer-bron `m4020`, gevraagde bestanden in de sessiemap.

## Geanalyseerd
Build en git-gedrag in november 2026 (VS 2022 MSBuild, `develop`); `Resources/Languages/UIStrings.resx`, `BOSCHERT_Common/9_Main/Popup/Frm_MessageBox.cs`.
