---
name: Boschert-LaserMachine--settings-cuttingsettings
description: Alle instellingen van CuttingSettings in het BoschertCNC PC-programma (Cutting.xml) - de snijparameters per materiaal, gas en plaatdikte - piercing (3 stappen), snijden (LargeContour, FineContour, FlyCutting), lead-in, corner treatment, THC freeze, kerf, nozzle size, marking en film burning, soortelijk gewicht. Met per veld de eenheid, de toegelaten grenzen (CheckValues), hoe de parameters naar de PLC (G_stCuttingParameters) gaan en hoe de snelheid berekend wordt. Gebruik deze skill zodra je moet weten wat een snijparameter betekent (LaserPower, Frequency, DutyCycle, Height, Focus, GasPressure, FeedRate, Acceleration, LeadIn, BalanceTime, TipTouchDelay, InKerf, OutKerf, NozzleSize, PiercingStage1..3), waar ze ingesteld worden (Frm_CuttingParameters), waarom een cyclus faalt met "Illegal ... parameter" of "Material ... unknown", of hoe materiaal/gas/dikte opgezocht wordt. De PLC-structuren zelf (SOMM_ST_Cutting, ...) staan hier niet.
---

# BoschertCNC - CuttingSettings (`Cutting.xml`)

`CuttingSettings` (`1_Classes/Settings/CuttingSettings.cs`, `Program.CuttingSettings`) bevat de **lijst snijparameters van de laser**: per materiaal, per gas, per plaatdikte een set piercing- en snijparameters. De datamodellen zitten in `1_Classes/Settings/Subs/MaterialCuttingParameters.cs` (`MaterialCuttingParameters` met geneste klassen, plus de helper `MCP`).

Verwante skills: [[Boschert-LaserMachine--settings-programsettings]], [[Boschert-LaserMachine--process-figures]] (hoe een figuur haar parameters opzoekt en valideert), [[Boschert-LaserMachine--executionlist-to-exportfile]].

## Opslag en laden

| Wat | Waar |
|---|---|
| Bestand | `<ApplicationPath>\Settings\Cutting.xml` (`FILES.CuttingParameters`); inhoud = `List<MaterialCuttingParameters>` (XML via `LoadSaveData<>`) |
| Laden | `BaseForm.cs` bij opstart: `Program.CuttingSettings.Load()`; daarna `cp.Check()` per materiaal. Bij succes wordt een kloon `CuttingParameters_2` bijgehouden voor het wijzigingslog |
| Opslaan | `Frm_CuttingParameters.cs` (~262) roept `Program.CuttingSettings.Save()` aan; daarna vergelijkt `ObjectSettings2.Compare_Objects` met `CuttingParameters_2` en schrijft de verschillen naar `Program.Log` (sleutelvelden zijn de `[ObjectComparisonPrimaryKey]`-properties: `Id`, `Material`, `GasType`, `Thickness`, `CuttingType`, `TypeName`) |
| Scherm | `Frm_CuttingParameters` (`9_Main/`); de knop *Log Out* wist het paswoordniveau en vraagt opnieuw niveau `user` (bij mislukken terug naar `Frm_MainForm`); of het scherm zelf een paswoord vraagt bij openen is niet nagekeken |
| Doorsturen | Bij het starten van een cyclus kopieert `PC_PLC_Communication.SendCuttingParameters(...)` de nodige sets naar `Program.PlcLaser.G_stCuttingParameters` |

## Boomstructuur

```
CuttingSettings.CuttingParameters : List<MaterialCuttingParameters>
└─ MaterialCuttingParameters            (Id, Material, SpecificWeight)
   ├─ Gas : List<GasMaterialCuttingParameters>    (GasType = Oxygen | Nitrogen | Air)
   │   └─ Thickness : List<ThicknessMaterialCuttingParameters>   (Thickness in mm)
   │       ├─ PiercingStage1, PiercingStage2, PiercingStage3      (Piercing: Enable + Parameters)
   │       └─ CuttingParameters : List<Cutting>   (altijd 3: LargeContour, FineContour, FlyCutting)
   ├─ Marking     : List<TypeMaterialCuttingParameters>   (TypeName, GasType, Param : Cutting)
   └─ FilmBurning : List<TypeMaterialCuttingParameters>   (TypeName, GasType, Param : Cutting)
```

- `Material` (string) is de naam; `SpecificWeight` in **kg/m³** (het scherm zegt "Material specific weight : ... kg/m³"). Het wordt gebruikt om het plaatgewicht te schatten voor de snelheid-per-gewicht-tabel in [[Boschert-LaserMachine--settings-programsettings]].
- `etCuttingType` = `LargeContour, FineContour, FlyCutting, Marking, FilmBurning`. Enkel de eerste `CuttingType_Count_CuttingParameters = 3` staan in `ThicknessMaterialCuttingParameters.CuttingParameters`; marking en film burning hebben een eigen lijst per materiaal, want ze hangen niet aan een dikte.
- `CheckData()` maakt voor elke dikte de ontbrekende van de 3 snijtypes aan; bij meer dan 3 blijft de laatste set per type over (nodig omdat bij het laden eerst de standaardsets bestaan en daarna de geladen sets bijkomen).
- `Marking`/`FilmBurning` kiezen op `TypeName` (hoofdletter-ongevoelig, ingekort) en dwingen `Param.CuttingType` terug op `Marking`/`FilmBurning`. `GetFilmBurning()` zonder argument geeft de eerste op alfabetische `TypeName`; `GetFilmBurning(gas)` de eerste met dat gas.

## Opzoeken (`CuttingSettings.GetCuttingParameters`)

| Aanroep | Gedrag |
|---|---|
| `GetCuttingParameters(material)` | Materiaal op naam, hoofdletter-ongevoelig en getrimd; `null` bij lege naam of onbekend |
| `GetCuttingParameters(material, gas)` | Idem, daarna gas op `GasType.ToString()` |
| `GetCuttingParameters(material, gas, thickness)` | Idem, daarna dikte met tolerantie **0,01 mm**; `null` als één stap niet gevonden wordt |

`null` levert bij het starten `Material ... unknown` of `Material ... with thickness ... unknown` op (`SendCuttingParameters`).

## Piercing (`Piercing` + `PiercingParameters`, 3 stappen)

Een dikte heeft 3 piercing-stappen (`PiercingStage1..3`). Elke stap: `Enable` + `Parameters`.

| Veld | Eenheid | Toegelaten (bij `CheckValues`) | Opmerking |
|---|---|---|---|
| `StartTime` | ms | niet gecontroleerd | betekenis niet nader uitgezocht |
| `Duration` | ms | niet gecontroleerd | **`Duration > 0` schakelt de stap in de PLC in** (`xEnable`) |
| `Height` | mm | 0 t/m 20 | afstand nozzle-plaat |
| `Focus` | mm | tussen `stProCutterLaserHead.lrMinimumPosition` en `lrMaximumPosition` (uit de PLC) | |
| `GasPressure` | bar | 0 t/m 30 | |
| `LaserPower` | W | 10 t/m 5000 | |
| `LaserFrequence` | Hz | 10 t/m 2000 | let op de schrijfwijze "Frequence" |
| `LaserDutyCycle` | % | 1 t/m 100 | |
| `TipTouchDelay` | ms | niet gecontroleerd | |

`ThicknessMaterialCuttingParameters.CheckPiercingValues()` controleert enkel stappen met `Enable == true`; de foutmelding is "Piercing stage n : Illegal ... parameter (waarde < min / > max)".

## Snijden (`Cutting`, één set per snijtype)

| Veld | Eenheid | Toegelaten | Opmerking |
|---|---|---|---|
| `LaserPower` | W | 10 t/m 5000 | |
| `Frequency` | Hz | 10 t/m 5000 | |
| `DutyCycle` | % | 1 t/m 100 | |
| `Height` | mm | 0 t/m 20 | |
| `Focus` | mm | -10 t/m 20 | |
| `GasPressure` | bar | 0 t/m 30 | |
| `Acceleration` | % | 1 t/m 100 | percentage van de maximale cyclusversnelling (zie snelheidsberekening) |
| `FeedRate` | **m/min** | 0,1 t/m 5000 | het scherm toont ernaast de omrekening naar mm/s (`waarde*1000/60`) |
| `BalanceTime` | ms | niet gecontroleerd | betekenis niet nader uitgezocht |
| `InKerf`, `OutKerf` | mm | niet gecontroleerd | kerf-compensatie voor binnen- en buitencontouren; hoe het exportbestand ze gebruikt is niet uitgezocht |
| `THCFreeze` | ja/nee | - | THC = torch height control (afgeleid); bevriest de hoogteregeling |
| `TipTouchDelay` | ms | niet gecontroleerd | |
| `Info.NozzleSize` | mm | - | nozzlemaat; `GenerateFigures` zet `Execution.NozzleSize` uit `CuttingParameters.First().Info.NozzleSize`; het scherm toont één invoer die aan `CuttingParameters[0]` hangt |
| `LeadIn.FeedRate` | m/min | - | snelheid van de lead-in |
| `LeadIn.LaserPower` | W | - | |
| `LeadIn.StartHeight` | mm | - | |
| `LeadIn.HeightRampDistance` | mm | - | afstand waarover de hoogte van startwaarde naar `Height` gaat |
| `LeadIn.EndDelay` | ms | - | |
| `Corner.MinPower` | % | - | corner treatment |
| `Corner.MinRegulatingSpeed` | % | - | |
| `Corner.MaxRegulatingspeed` | % | - | let op de kleine s |

`Cutting.CheckValues()` controleert enkel de rijen met een "Toegelaten"-bereik hierboven. `CheckCuttingValues(int type)` is **1-gebaseerd** (1 = LargeContour, 2 = FineContour, 3 = FlyCutting); `GenerateFigures` roept het zo aan. De overload met `etCuttingType` roept de int-versie met een 0-gebaseerde index aan en zou daardoor niet kloppen; hij wordt in de repo niet aangeroepen.

## Naar de PLC (`PC_PLC_Communication.SendCuttingParameters`)

- Piercing: `Program.PlcLaser.G_stCuttingParameters.astPiercing[1..3]` krijgen `StartTime`, `Duration`, `Height`, `Focus`, `GasPressure`, `LaserPower`, `LaserFrequence`, `LaserDutyCycle`, `TipTouchDelay` en `etGasType`; `xEnable = (Duration > 0)`. De PC-vlag `Piercing.Enable` gaat dus **niet** naar de PLC, ze bepaalt enkel of `CheckPiercingValues` de stap controleert.
- Cutting: voor elk item in `CuttingList` (uit `ProcessMotion.CuttingList`, met `ID`, `type`, `Name`) wordt `astCutting[ID]` gevuld uit `CuttingParameters[0/1/2]` (LargeContour/FineContour/FlyCutting), of uit `GetMarking(Name)` / `GetFilmBurning(Name)`. `iNrOfCuttings` = hoogste gebruikte `ID`. De PLC krijgt `iBalanceTime, lrLaserPower, iFrequency, iDutyCycle, lrHeight, lrFocus, lrGasPressure, etGasType, lrInKerf, lrOutKerf, lrAcceleration, lrFeedRate, stLeadIn.{lrFeedRate, lrLaserPower, lrStartHeight, lrHeightRampDistance, iEndDelay}, stCorner.{iMaxRegulatingspeed, iMinRegulatingSpeed, iMinPower}, xTHCFreeze, iTipTouchDelay` en `etCuttingType`.
- Gastype: `Nitrogen` → Nitrogen, `Air` → Air, anders Oxygen (cutting); bij piercing Oxygen → Oxygen, Air → Air, anders Nitrogen. Voor marking en film burning geldt het `GasType` van die set, niet dat van de dikte.
- Ontbrekende marking of film burning geeft een foutmelding met de naam van de set en het materiaal.

## Snelheidsberekening in de PC (`PathExecution_ExecuteList`, ~1005)

```
vel = min( FeedRate * 1000/60 ,  stCycle.lrMaxCycleVel , stCycle.lrDefaultVel , Motor[X].MaximumVelocity )        [mm/s]
acc = min( stCycle.lrMaxCycleAcc * Acceleration/100 , stCycle.lrDefaultAcc , Motor[X].MaximumAcceleration )
dec = idem met MaximumDeceleration
```

`stCycle.*` zijn PLC-machine-instellingen (communicatieklassen); `FeedRate` wordt dus begrensd door de machine-instellingen. Flycut gebruikt `mode 20`, gewone snede `mode 2`.

## Valkuilen

1. De nozzlemaat wordt per `Cutting` bewaard (`Info.NozzleSize`), maar het scherm toont één invoerveld voor de hele dikte, gebonden aan `CuttingParameters[0]`. `SendCuttingParameters` leest voor FineContour en FlyCutting `CuttingParameters[1/2].Info.NozzleSize`. Of het scherm die twee bijwerkt bij een wijziging is niet uitgezocht; controleer de waarden in `Cutting.xml` als de getoonde nozzlemaat niet klopt.
2. `FeedRate` en `LeadIn.FeedRate` staan in **m/min** in het scherm en in `Cutting.xml`, terwijl de PC-code intern mm/s gebruikt.
3. Materiaalnamen en `TypeName` zijn hoofdletter-ongevoelig en getrimd bij het zoeken; twee materialen die enkel in hoofdletters verschillen zijn dus niet onderscheidbaar.

## Waar zoeken bij een concrete vraag

- "Illegal ... parameter bij Start" → `GenerateFigures.cs` (~316-330) roept `CheckPiercingValues`/`CheckCuttingValues(i)`; grenzen staan hierboven, foutmeldingen komen uit `UIStrings.Illegal_*`.
- "Material ... unknown / with thickness ... unknown" → `SendCuttingParameters`; controleer materiaalnaam, gas en dikte (tolerantie 0,01 mm) in `Frm_CuttingParameters`.
- "Welk `ID` krijgt een snijtype in de PLC?" → `ProcessMotion.CuttingList`, zie [[Boschert-LaserMachine--process-figures]].
- "Waarom rijdt de machine trager dan `FeedRate`?" → snelheidsberekening hierboven.

## Geanalyseerd

Bestanden: `BOSHERT_LaserMachine/1_Classes/Settings/CuttingSettings.cs`, `1_Classes/Settings/Subs/MaterialCuttingParameters.cs`, `1_Classes/Subs/PC_PLC_Communication.cs` (`SendCuttingParameters`, `CopyPiercingParameters`, `CopyCuttingParameters`), `1_Classes/Subs/GenerateFigures.cs` (~76, ~316), `1_Classes/Subs/PathExecution_ExecuteList.cs` (~1005), `9_Main/Frm_CuttingParameters.cs` en `.Designer.cs` (labels, eenheden, tags), `9_Main/Frm_RunForm.cs` (SpecificWeight). Toestand: branch `develop_4020_Claude`, 2026-09-30.
