---
name: Boschert-LaserMachine--metalix-klemmen
description: Klemposities uit een Metalix/CK-AN tekstbestand (autonest*.txt, .JOB) in BoschertCNC - de regels (-CLAMPS ...), CLAMPS_CENTER, CLAMPS_LEFT, CLAMP_BAR(x), LOADSHEET, REPOSITION(d,0.5), hoe CadCamPunchLaser ze inleest, hoe Popup_Clamps ze omrekent (balkoffset, reposition-verschuiving), en de grenzen waaraan ze moeten voldoen (maximale spreiding 3300, minimale afstand 310, boutgrens 3629,38 zonder loader / 3788,53 met loader links) zodat de popup ze automatisch aanvaardt. Gebruik bij: "klemmen uit Metalix kloppen niet", "The position for clamp4 is to high/low because of bolt", Metalix-waarden in de popup wijken af van het bestand (bv. 666,9 i.p.v. 365,2), txt-bestanden van een job aanpassen, klem 4 buiten de plaat na reposition.
---

# Metalix-klemmen (autonest-txt) in BoschertCNC

Verwant: [[Boschert-LaserMachine--joblist-automatisch-doorlopen]] (waarom ongeldige klemmen een popup afdwingen), [[Boschert-LaserMachine--create-exportfile]] (popupwizard).

## Bestandsformaat (relevante regels)

Voorbeeld (plaat 1, voor aanpassing; getallen in mm):

```
(-SHEET 4000.0 2000.0 2.0 0 1 0.0 0.0 )
(-CLAMPS 409.7 1765.7 2761.7 3799.7)          <- klemmiddens (4 klemmen), plaatcoordinaat
(LOADSHEET X-301.702 PIN1)
CLAMP_BAR(301.702)                            <- offset van de klembalk
CLAMPS_CENTER(409.7, 1765.7, 2761.7, 3799.7)  <- zelfde als (-CLAMPS), wordt niet ingelezen
CLAMPS_LEFT(366.7, 1722.7, 2718.7, 3756.7)    <- middens - 43, wordt niet ingelezen
REPOSITION(256.44, 0.5)                       <- herpositionering VOOR de figuren (d = 256,44 mm in X)
```

Per plaat staat maar een klemset (voor de reposition) in het bestand. Pas bij het aanpassen **alle drie** de regels aan (`(-CLAMPS`, `CLAMPS_CENTER`, `CLAMPS_LEFT`) zodat ze consistent blijven; alleen `(-CLAMPS ...)` wordt gelezen. Het job-bestand (`.JOB`) verwijst per plaat naar een `.txt`; de app maakt bij openen `.json`-kopieen, dus **de job opnieuw openen** na een wijziging van de txt.

## Inlezen (1_Classes/Metalix/CadCam/CadCamPunchLaser.cs)
- `(-CLAMPS`: per getal `positie = midden - lrClampOuterWidth/2` (machine-instelling; 44,5 mm gezien). 
- `CLAMP_BAR(x)`: `offsetX = x` en elke positie `-= x` (positie wordt balk-relatief opgeslagen).
- `REPOSITION(d, y)`: maakt een tweede `clsData_ClampsInfo` (`IsReposition`, `RepositionOffsetX = d`) met een kopie van de vorige klemmen; voor `LaserMachine` wordt `d` bij elke positie opgeteld; voor Combi/MPL4020 (`MachineType.IsCombi()`) wordt `offsetX += d`.

## Omrekening in Popup_Clamps.ShowClamps (niet-Combi: MPL4020, LaserMachine)
Voor deze machines zijn de popup-posities absolute plaatcoordinaten (links van de klem):
`absoluut = midden - 44,5` (de balkoffset is dan weer opgeteld). Voorbeeld plaat 1: midden 3709,7 -> 3665,2.
Na de reposition: `absoluut + d`. Gezien in het log voor plaat 1 (d = 256,44): klem 1 365,2 -> 621,64 en klem 4 3629,2 -> 3885,64 (tussenversie van de data).

Gevonden bug (opgelost): `inputInfo.MetalixClampPositions.offsetX` werd niet op 0 gezet en daarna twee keer opgeteld (eenmaal bij het klonen, eenmaal bij `CopyFrom`) -> 666,9 i.p.v. 365,2. Nu wordt de Metalix-set eenmaal omgerekend op een kloon (niet het object van de aanroeper aanpassen: dat wordt in de volgende popup hergebruikt).

## Grenzen (Popup_Clamps.CheckClampPositions) - waarden uit de gebruikte machine-instellingen
| Regel | Waarde |
|---|---|
| Spreiding eerste-laatste klem | `lrMaxDistance` = 3300 (strikt `>` is fout) |
| Minimale afstand | `lrMinDistance` = 310 (ook `lrMinimumDistanceBetweenClamps`; te kleine afstanden worden stil opgeschoven) |
| Stap | `lrStep` = 6 |
| Laatste klem, **zonder loader** (`BoltLoadDirectionLeft=false`) | `<= Motor[X].MaximumPosition - (Bolt.lrX + lrClampOuterWidth/2)` = 3629,38 (met `Bolt.lrX` = 542,65) |
| Laatste klem, **met loader links** (`BoltLoadDirectionLeft=true`) | `>= Motor[X].MinimumPosition - (Bolt.lrX - plateWidth)` = 3788,53 (met `Bolt.lrX` = -1275, plaat 4000 breed) |

De bout-controle geldt alleen als `input.OldFigures.Count == 0`. Dat is ook zo in de popup **na de reposition** als er nog niets uitgevoerd is: de verschoven set (midden - 44,5 + d) moet dus ook binnen de grens vallen. Dit is zo geobserveerd, de reden (bout blijft relevant na reposition) is niet bevestigd.
Zonder loader en met loader is `Bolt` verschillend (`chosenBolt` 1 resp. 2), dus dezelfde data kan in een van beide modi falen.

## De 5 autonest-bestanden (aangepast voor loader links)
De originele Metalix-data voldeed niet: spreiding 3390/3216/3336/3390/3390 (> 3300) en laatste klem 3755,2 (< 3788,53). Aangepast naar: eerste klem 533,3, laatste klem 3833,1 (middens), binnenste klemmen ongewijzigd:

| Plaat | (-CLAMPS ...) |
|---|---|
| 1 | 533.3 1765.7 2761.7 3833.1 |
| 2 | 533.3 1006.5 2260.5 3833.1 |
| 3 | 533.3 852.6 1710.6 3833.1 |
| 4 | 533.3 1280.8 2498.8 3833.1 |
| 5 | 533.3 920.2 2924.2 3833.1 |

Gevolg: spreiding 3299,8 en laatste klem `3833,1 - 44,5 = 3788,6` (marge 0,07 boven 3788,53). Reposition d per plaat: 256,44 / 541,48 / 509,42 / 383,22 / 348,28. Na de reposition komt klem 4 op ~4045 (links) en dus **buiten de plaat (4000)**; de app accepteert dat. Of dat fysiek bedoeld is, is niet bevestigd.
Met deze data aanvaardt `Popup_Clamps` in joblist-modus beide stappen zonder popup en zijn alle figuren uitvoerbaar (`conflictFigures = 0`). Zonder loader zijn de bestanden **niet** geldig (laatste klem moet daar <= 3629,38 zijn).

## Valkuilen
- Floating point: kies marge (>= 0,1) ten opzichte van een grens; posities worden op 0,01 afgerond en `Floor`/`Trunc` op `lrStep` kan grenswaarden verschuiven.
- Metalix-klemmen worden pas gebruikt als `chk_Metalix.Checked` en het aantal klemmen gelijk is aan het aantal klemmen van de machine (4); anders valt de popup terug op de "last used" posities.
- De "calculated" posities van de app (`[89; 1044,5; 2000; 2955,5]` voor een plaat 4000x2000) zijn een alternatief maar leiden bij Metalix-figuren tot conflicten die een reposition nodig hebben.

## Geanalyseerd
`1_Classes/Metalix/CadCam/CadCamPunchLaser.cs` (parser `(-CLAMPS`, `CLAMP_BAR`, `REPOSITION`), `1_Classes/Subs/PathExecution_CreateExportFile.cs` (executionListDataMetalix, GetGripperPositions, OnPopupClampsClosed), `9_Main/Popup/Cycle/Popup_Clamps.cs` (ShowClamps, CheckClampPositions, ExecuteContinueClicked). Waarden uit log van de simulatie, november 2026.
