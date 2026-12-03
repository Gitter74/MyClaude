---
name: Boschert-LaserMachine--kinematics
description: Fysieke kinematica van de Combi Laser/Pons-machine (FiberLaser 4020) en hoe die in CODESYS (project 52301) geïmplementeerd is - een gedeelde X-as die de plaat via grijpers beweegt, twee onafhankelijke, vaste Y-koppen (pons en laser) die elektronisch via een virtuele CNC_Y-as ingekoppeld worden (CAM), en de plaat-naar-machine-coördinatentransformatie (ChangeTransformation/CalcDirect) die bij het koppelen van de plaat (G311/G312) actief wordt. Gebruik deze skill zodra je moet uitzoeken welke as wat fysiek beweegt, waarom een kop niet bij een positie kan (grijpers in de weg), hoe de CAM-koppeling tussen pons-Y/laser-Y en de CNC-interpolator werkt, of wat een X/Y-coördinaat in het exportbestand fysiek betekent.
---

# BoschertCNC - kinematica van de machine

## Het principe

Een plaat wordt vastgegrepen door een aantal grijpers/klemmen en in de horizontale **X-richting** bewogen. In verticale **Y-richting** (bovenaanzicht) kan ofwel een ponskop ofwel een laserkop boven de plaat bewogen worden. Door de combinatie van deze 2 assen (X van de plaat + Y van de actieve kop) ontstaat elke gewenste positie op de plaat.

| As | Wat | Nulpunt / richting |
|---|---|---|
| `ax.X` (horizontaal, bovenaan) | **X** — positie is de positie van de **meest rechtse klem** | nulpunt links, positief naar rechts |
| `ax.Y` (verticaal) | **Y voor de ponskop** | nulpunt onderaan, positief naar boven |
| `ax.LaserY` (verticaal) | **Y voor de laserkop** | nulpunt onderaan, positief naar boven |

**Cruciaal punt (niet vanzelfsprekend): de pons- en laserkop staan elk op een vaste X-positie.** Ze bewegen zelf niet in X — enkel de plaat (via de grijpers aan de X-rail) beweegt in X. Om een kop ergens boven de plaat te krijgen, verplaatst de machine dus **de plaat**, niet de kop. Dit is het omgekeerde van een klassieke XY-portaalmachine waar de kop zelf over de plaat rijdt, en verklaart waarom er een aparte coördinatentransformatie nodig is (zie verderop) en waarom klemposities een collision-risico vormen (zie "Grijpers/klemmen in de weg").

## De machine in woorden en schema

**Bovenaanzicht**, machine-voorkant (operator) = onderaan. Van links naar rechts over de machinetafel:

- **Bovenaan, over de volledige breedte**: een horizontale **tandlat** die door de X-as (`ax.X`) heen en weer bewogen wordt. Daarop zijn de **grijpers** (klemmen; het aantal verschilt per machine, op deze machine **4**) gemonteerd, naast elkaar in een rij. Ze bewegen samen met de tandlat mee; de plaat hangt eraan. Elke grijper zit met een veer op de tandlat geklemd (zie "Grijpers verplaatsen").
- **In het midden-links**: een vaste **kolom** (kopframe) die van bovenaan tot onderaan de tafel loopt. Daarin bewegen de kopassen in **Y** (verticaal in het bovenaanzicht):
  - **Laserkop** staat **links** (op de linkerrand van de kolom, bevestigd), Y-as = `ax.LaserY`.
  - **Ponskop** staat **rechts daarvan** (in het midden van de kolom), Y-as = `ax.Y`.
  - Beide koppen hebben dus een **vaste X-positie** (laser links van pons) en een eigen Y-slag. Pons-Y en laser-Y zijn twee verticale assen die elk een **eigen bereik** hebben (bevestigd). Het bereik van pons-Y en laser-Y zijn **instellingen in het programma**: de asinstellingen worden geladen vanuit `PCConfig.Init` naar `CONFIG[].stMotion` (voor de Y-assen dus `CONFIG[ax.Y].stMotion` en `CONFIG[ax.LaserY].stMotion`); welke van de twee verder reikt hangt dus van die instelling af.
- **Rechts van de kolom**: de **plaat** (rechthoek), opgehangen aan de grijpers aan de bovenkant (hoge Y) van de plaat. In de begintoestand ligt ze **volledig rechts van de kolom**, dus nog niet onder een kop. Welke grijpers de plaat vastnemen en waar ze dat doen, **stelt de gebruiker in het programma in** (niet vast).

```
 X=0 (links)                                                  X+ (rechts) ->
 ┌───────────────────────────────────────────────────────────────────────┐
 │══════════════ X-as (rail), grijpers hangen eraan ═══════════════════  │  Y = hoog (achterkant)
 │                                     ▼g1    ▼g2    ▼g3   ▼g4(meest rechts)│
 │  LaserY|   ┌──────────┐            ┌─────────────┐                    │
 │        |   │  kolom   │            │             │                    │
 │        |   │ PonsY|   │            │    PLAAT    │                    │
 │        |   │      |   │            └─────────────┘                    │
 │        |   │      ●pons│                                              │
 │        ●   └──────────┘                                               │  Y = 0 (voorkant)
 └───────────────────────────────────────────────────────────────────────┘
   laser-X vast          pons-X vast          plaat beweegt in X (naar links onder de koppen)
```

`g1..g4` = de 4 grijpers, van links naar rechts (`g4` = meest rechtse = de positie die `ax.X` weergeeft). `●` = kop, `|` = Y-slag van die kop.

### Grijpers verplaatsen

**Grijpers (bevestigd):** het aantal verschilt per machine (hier 4). `g4` is een **vaste** grijper en vertegenwoordigt de X-coördinaat. De posities van `g1`, `g2` en `g3` zijn **instelbaar** (herpositioneerbaar), dus de tussenafstanden `g1-g2-g3-g4` zijn instelbaar. De posities per klem worden bijgehouden zoals hieronder beschreven. De gebruiker geeft de grijperposities in het programma in bij het invoeren van de plaat.

**Mechaniek van het verzetten (bevestigd):** elke grijper is met een **veer** op de tandlat geklemd. Verzetten gaat zo: veer indrukken met een **cilinder** (grijper wordt vastgehouden) → `ax.X` beweegt (de tandlat schuift, de vastgehouden grijper blijft staan en verandert dus van plaats op de tandlat) → veer loslaten (grijper klemt weer vast op de tandlat). Aangestuurd door `PRG_SetSingleClamp` (één grijper) en `PRG_SetAllClamps` (alle grijpers), zie hieronder.

**`PRG_SetSingleClamp`** (stapmachine, bevestigd uit de code) verzet één grijper:
1. Vooraf moet de verzet-cilinder boven staan (`Gi_xMoveClampsCilinderUp`) en de grote-laser-flip-tafel gesloten zijn; uitgangen `Gq_xClamps`, `Gq_xMoveClampsCilinder`, `Gq_xWasteFlip`, `Gq_xWasteDown` gaan eerst FALSE.
2. `ax.X` gaat naar de **oude** grijperpositie (`lrOldPosX`).
3. Cilinder naar beneden (`Gq_xMoveClampsCilinder:=TRUE`) en wachten op de sensoren (`Gi_xMoveClampsCilinderDown`, 200 ms). Komt die niet binnen 2 s (`tMaxTime`) → fout `Clamp_not_found` (`q_xClampNotFound`): de cilinder heeft de grijper niet gevonden.
4. `ax.X` gaat naar de **nieuwe** positie met de cilinder omlaag (`q_xAllowMoveXWithCilinderDown:=TRUE`: X mag dan bewegen terwijl de cilinder omlaag staat). De grijper blijft door de cilinder vast en schuift dus over de tandlat.
5. Cilinder omhoog (`Gq_xMoveClampsCilinder:=FALSE`), wachten op `Gi_xMoveClampsCilinderUp`, klaar (`q_lrNewPosition`).
Posities worden afgerond op stappen van `lrStep` ten opzichte van `lrClampDistance` (de defaultwaarde van de input is 6 mm; de echte waarde komt uit `G_stMachine.stSettings.stMechanics.stClamps`). Bij stoppen vóór het einde of bij een asfout wordt `ax.X` gestopt en de cilinder omhoog gezet.

**`PRG_SetAllClamps`** (stapmachine, bevestigd) zet alle grijpers op de gevraagde posities (`i_alrPositions`, absolute afstanden van links naar rechts, `i_iNrOfClamps` = aantal grijpers dat gebruikt wordt):
1. Vereist: assen van de laser enabled en machine gehomed (`PRG_GlobalCmd`), anders fout `Axes_not_enabled` / `Machine_not_homed`.
2. Zijn de huidige grijperposities onbekend (`G_stClampPositions.xValid=FALSE` of ander aantal), dan **zoekt** hij de grijpers: `ax.X` naar een startpositie en dan met `PRG_SercosTask_Homing` in negatieve richting naar `CONFIG[ax.X].stMotion.lrMinPosition` (snelheid 500), tot alle grijpers gevonden zijn (anders fout `Error_searching_for_clamps`).
3. Posities worden omgerekend naar afstanden ten opzichte van de **meest rechtse (vaste) grijper**. Daarna berekent hij in maximaal 50 pogingen een volgorde waarin elke te verzetten grijper de nieuwe positie kan krijgen zonder dichter dan `lrMinimumDistanceBetweenClamps` bij een buur te komen. Lukt dat niet: fout `Illegal_clamp_combination`.
4. Per te verzetten grijper roept hij `PRG_SetSingleClamp` aan. Bij `Clamp_not_found` markeert hij de posities ongeldig (`xValid:=FALSE`) en probeert hij opnieuw (zoeken + herhalen), maximaal 2 keer.
5. Aan het einde bewaart hij de posities (`Gr_stLastClampPositions`) en telt hij `G_stMachineIOT.stNumbers.diNumberOfClampChanges` op.

**Wanneer wordt dit gestart** (`FB_UserCode.ExecuteCode`, bevestigd): via de plaatsingsusercodes rond G309 (herpositioneren: stappen `309xxx`) en G310 (klemmen plaatsen: `310xxx`, vraagt eerst met een berichtvenster "open de klemmen" als de klemmen dicht zijn en de posities wijzigen). Details en parameters: zie [[Personal-Boschert-LaserMachine--usercodes]].

**Bijhouden van de grijperposities (bevestigd):** `G_stMachine.stStatus.alrGripperPosition[i]` is de laatst bekende positie per grijper. `G_stClampPositions.alrClampPosition[i]` zijn de gemeten afstanden (klem 1 = vaste klem, van rechts naar links). `G_stClampPositions_WhenClamped` is een **momentopname** van de grijperposities, gemaakt zodra de klemmen gesloten zijn na het verzetten (G309-stap `309090`, en in de stap vlak vóór `313230`, nadat de bouten omlaag zijn), en volledig op 0 gezet zodra `Gq_xClamps` FALSE wordt (klemmen open).

**Bewegingsregels (samengevat):**

| Wat beweegt | Beweegt in | Aangedreven door |
|---|---|---|
| Plaat + alle grijpers samen | enkel **X** (links/rechts, langs de rail) | `ax.X` |
| Ponskop | enkel **Y** (voor/achter), vaste X | `ax.Y` |
| Laserkop | enkel **Y** (voor/achter), vaste X | `ax.LaserY` |
| Plaat in Y | **niet** — de plaat blijft op dezelfde Y-hoogte | — |

De plaat kan dus enkel **naar links onder een kop geschoven** worden (een kop bereikt een plaatpunt door X te kiezen dat het punt onder de kop brengt, en Y = de plaat-Y van dat punt). Omdat de laser links van de pons staat, moet de plaat voor laserwerk **verder naar links** dan voor ponswerk (grofweg het X-verschil tussen laser en pons `lrPosX`, zie verderop).

### Coördinatenconventies

- **Eenheid**: alle lineaire afstanden zijn in **mm**.
- **X**: nulpunt links, positief naar rechts. De **X-waarde = positie van de meest rechtse grijper** (niet de plaatrand, niet de kop). X **verkleinen** = plaat schuift **naar links**, richting/onder de koppen.
- **Y**: nulpunt vooraan (onderaan in het bovenaanzicht), positief naar achter (bovenaan). Geldt voor `ax.Y` (pons) en `ax.LaserY` (laser) elk met eigen nulpunt.
- De grijpers zitten aan de **hoge-Y-rand** van de plaat. Een kop die zeer hoog (achteraan) in Y komt, kan dus in de zone van de grijpers terechtkomen wanneer de plaat onder de kop staat — daarom `GetPositionBetweenGrippers` (zie verderop).

### Verband met de plaatcoördinaten (afleiding uit `CalcDirect`)

`CalcDirect`: `X_as = lrOffsetX − x_plaat` en `Y_kop = y_plaat − lrOffsetY`. Uitgelegd met de geometrie:

- Een plaatpunt op afstand `x_plaat` van de **linkerrand** van de plaat ligt `W − x_plaat` links van de meest rechtse grijper (`W` = afstand linkerrand → meest rechtse grijper). Om dat punt onder een kop op vaste `X_kop` te brengen moet `X_as = X_kop + W − x_plaat` zijn. Dat is precies `lrOffsetX − x_plaat` met **`lrOffsetX ≈ X_kop + W`** (+ `lrExtraOffsetX` bij G311; op deze machine altijd 0). Vandaar het "omgekeerde" X: **groter plaat-x ⇒ kleinere X-as**, want de plaat moet verder naar links.
- Y wordt enkel verschoven (`Y_kop = y_plaat − lrOffsetY`), want de plaat beweegt niet in Y.
- Dit is een **consistentie-afleiding**; de precieze definitie van `lrOffsetX/Y` (welk plaatpunt is de oorsprong?) volgt uit hoe C# de G311-`x=`/`y=` vult en is niet apart geverifieerd.

### Rekenvoorbeeld (illustratief, verzonnen getallen)

Plaat 600 breed, `W`=600 (meest rechtse grijper aan de rechterrand), pons op `X_kop`=1000. Een pons op plaatpunt x=100 vraagt `X_as = 1000+600−100 = 1500`; op x=500 → `X_as = 1100`. Meer naar rechts op de plaat = kleinere X-as.

## Assen in CODESYS (`BOS_Common;2_DataTypes;ax`, `TYPE ax : (...) BYTE`)

```
//-> assen aan te sturen via PC
X        := 1   ← plaat-/klem-as
Y        := 2   ← ponskop-Y
Z        := 3   ← laser-snijhoogte (auto-regulatie, PRG_HeightSensingUnit stuurt CMD[ax.Z]) — GEEN onderdeel van dit XY-diagram
//-> fysieke aandrijvingen, 1:1 gegeard op de virtuele assen
//   RealY  = onderste as, verplaatst de 'die'   |   RealY2 = bovenste as, verplaatst de 'stamp'
//   RealY en RealY2 lopen beide gegeard op ax.Y (bewegen dus synchroon, exact hetzelfde)
RealX := 4, RealY := 5, RealY2 := 6
//-> aanwezig in deze machine, maar virtueel
Door1 := 7, Door2 := 8
//-> portalloader
PortalX := 9, PortalZ := 10, Suction1..4 := 11-14 (onderdeel van de loader, zie [[Personal-Boschert-LaserMachine--portalloader-kinematics]]), SortingTable := 15, PushOffTable := 16, PlateTable := 17
//-> combi laser
Stamp := 18   //Rotatie van de stamp (bovenste), 360°, eenheid graden — niet de op/neer-slag van de stamp zelf (die is hydraulisch, PRG_PositionStamp/PRG_Voith_Hydraulic)
Die   := 19   //Rotatie van de die (onderste), 360°, eenheid graden
Chor/Cver/Crot := 20-22   //Toolwisselaar (Changer): horizontaal/verticaal/rotatie
                          //Chor en Cver bestaan voor een ander machinetype en zijn in deze machine virtueel
                          //Crot draait het toolmagazijn: 12 tools over 360° = één tool per 30°
Brushes := 23   //aanwezig in deze machine, maar virtueel
LaserY := 24   //Y voor laser (4020)
//Virtueel
CNC_Y := 25    //Virtuele as voor de CNC-interpolator
```

**Let op de valkuil**: `Stamp`/`Die` klinken alsof ze de op-en-neer-beweging van de pons zijn, maar zijn **rotatie**-assen (360°, in graden) van de stamp (boven) en de die (onder). De verplaatsing in Y van die en stamp gebeurt met `RealY` (die) en `RealY2` (stamp). De eigenlijke ponsslag zelf loopt via een hydraulische cilinder (`PRG_PositionStamp`, `PRG_Voith_Hydraulic` — zie usercode G502 in [[Personal-Boschert-LaserMachine--usercodes]]), niet via een genummerde CODESYS-as.

## De virtuele CNC_Y-as en de CAM-koppeling (elektronische tandwielkoppeling)

Het DXF/G-code-interpolatiesysteem (de `G0/G1/G2/G3`-bewegingsregels die [[Boschert-LaserMachine--executionlist-to-exportfile]] rechtstreeks uit een DXF-bestand kopieert) stuurt **altijd** de virtuele as `ax.CNC_Y` (`DRV_VirtualY_CNC`) aan — nooit rechtstreeks `ax.Y` of `ax.LaserY`. Welke fysieke kop daadwerkelijk meebeweegt, wordt bepaald door een **elektronische CAM/tandwiel-koppeling** die `ax.Y` of `ax.LaserY` op `ax.CNC_Y` synchroniseert. Dit gebeurt in `FB_UserCode.ExecuteCode_CNC_CAM` (stapmachine `uiStepNr_CNC_Cam`):

1. **Stap 100-110 — ontkoppelen**: stopt elke actieve CAM op `ax.Y`/`ax.LaserY` (`CMD[ax.*].Stop()`), wacht tot `xCamActive=FALSE` op beide.
2. **Stap 200-220 — koppel laser** (bij `etActualCamY_Busy=Laser_Y`): positioneert `CNC_Y` op de huidige `STAT[ax.LaserY].lrPosition` (`SetPosition`), zet de tandwielparameters (`LE_CNC_Y_Laser.GearIn := DRV_VirtualY_CNC.GearIn * 4` — factor 4 specifiek voor deze machine; zorgt voor een 1:1 gear), dan `CMD[ax.LaserY].SetCamTableNr(4)` (elke motor heeft 5 CAM-tabellen, 0..4; de gearing gebeurt via zo'n tabel en **alle assen gebruiken tabel 4**, de laatste) + `StartCAMWS()` (cam-koppeling met werkstuksynchronisatie).
3. **Stap 300-320 — koppel pons** (bij `etActualCamY_Busy=Punch_Y`): identiek, maar voor `ax.Y`/`LE_CNC_Y_Punch`.
4. **`PRG_Main.CopyConfig(ax.LaserY/ax.Y, ax.CNC_Y)`** (aan het begin van de methode) kopieert de bewegingslimieten (snelheid/versnelling/eindslagen) van de zonet actieve fysieke as naar de virtuele `CNC_Y`, zodat de interpolator binnen de juiste grenzen blijft, ongeacht welke kop actief is.
5. **Automatisch ontkoppelen bij inactiviteit**: zodra de cyclus niet meer busy is (`q_stFeedback.xBusy=FALSE`) en er geen debug-override actief is (`xDebugCNCCam`), wordt de CAM automatisch losgekoppeld (`SetCamY(Disabled,...)`) — een actieve elektronische koppeling buiten een lopende cyclus is niet de bedoeling.
6. **`SetCamY(i_etCAM, POUName, Position)`** (`FB_UserCode;Private;SetCAMY`) zet enkel de *aanvraag* (`etActualCamY_Set`) en logt naar een rondlopende diagnostiekbuffer (`asDiagCAMY[1..50]`) — de eigenlijke koppeling gebeurt pas in bovenstaande stapmachine, die dit veld cyclisch bewaakt.

Wie/wat de koppeling aanvraagt: `ExecuteCode`'s usercode-dispatch roept `SetCamY(ET_CNC_CAM.Laser_Y/Punch_Y/Disabled, ...)` aan zodra een G1xx (laser, mode 1-20) of G5xx (pons) usercode start — zie de mode-afhandeling in [[Personal-Boschert-LaserMachine--usercodes]] (`101-120`-rij) en de `800000`-eindsequentie in [[Boschert-LaserMachine--executionlist-to-exportfile]] (die de CAM aan het eind van elke cyclus expliciet terug op `Disabled` zet vóór de Y/LaserY-assen "naar voor" bewegen).

## Plaat-naar-machine-coördinatentransformatie (koppelen van de plaat, G311/G312)

Omdat de plaat zelf in X beweegt (in plaats van de kop), moet een "positie op de plaat" (relatief coördinatensysteem) omgezet worden naar een "machinepositie" (waar de X-as effectief naartoe moet + welke Y de actieve kop moet aannemen). Dit gebeurt via twee geërfde methodes van de basisklasse `ROB.FB_AdditionalTransformationTCP` (`FB_UserCode EXTENDS ROB.FB_AdditionalTransformationTCP` — de implementatie zelf zit in de ROB-library, niet in dit project; enkel de aanroepen zijn project-lokaal):

- **`ChangeTransformation(xEnable, lrOffsetX, lrOffsetY)`** — schakelt de transformatie aan/uit en zet de plaatoffset.
- **`CalcDirect(i_stRefPositionTCP) : PDL.ST_Vector3D`** (project-lokale override, `FB_UserCode;ProjectSpecific;CalcDirect`):
  ```
  CalcDirect := i_stRefPositionTCP;
  IF (xTransformationEnabled) THEN
      CalcDirect.lrX := lrOffsetX - i_stRefPositionTCP.lrX;   //Inverse X
      CalcDirect.lrY := i_stRefPositionTCP.lrY - lrOffsetY;   //Offset Y
  END_IF;
  ```
  Enkel actief wanneer de assen gekoppeld zijn (`xTransformationEnabled=TRUE`); X wordt **omgekeerd** t.o.v. de offset (vandaar "Inverse X" in het commentaar), Y enkel verschoven.

Deze koppeling wordt expliciet in-/uitgeschakeld via de usercodes **G311** (koppelen) en **G312** (ontkoppelen) in `ExecuteCode` (zie ook [[Personal-Boschert-LaserMachine--usercodes]]):

- **G311** (stap `311000`→`311010`): zet eerst de stamp omhoog (`xMoveStampUp:=TRUE`, veiligheid — pas koppelen als de ponskop vrij is), wacht op stilstand, en roept dan `ChangeTransformation(TRUE, lrPos[1]+lrExtraOffsetX, lrPos[2])` aan (`lrExtraOffsetX` is op deze machine altijd 0) — de `x=`/`y=`-parameters van G311 wórden dus letterlijk `lrOffsetX`/`lrOffsetY`.
- **G312** (stap `312000`→`312010`): zelfde veiligheidsstap (stamp omhoog), dan `ChangeTransformation(FALSE, 0, 0)`.

## Grijpers/klemmen in de weg — `GetPositionBetweenGrippers`

Omdat de kop op een vaste X-plaats staat en de plaat via klemmen beweegt, kan een klem letterlijk **in het pad** van de kop staan wanneer de plaat verschuift. `FB_UserCode;Private;GetPositionBetweenGrippers(i_lrPositionX, i_xLaserMode, i_xPunchMode) : INT` berekent in welke "sleuf" (0 = links van de eerste klem, 1 = tussen klem 1 en 2, ...) een gegeven X-positie valt, op basis van de **actuele** klemposities (`i_lrPositionX` = huidige X-aspositie + vaste offset per klem uit `G_stClampPositions_WhenClamped.alrClampPosition[i]`) en de vaste referentie-X van de actieve kop (`G_stMachineCombi.stSettings.stMechanics.stLaser.lrPosX` resp. `.stPunch.lrPosX`).

`ExecuteCode` gebruikt dit vóór elke doelverplaatsing (`iPos1:=GetPositionBetweenGrippers(huidige positie,...)`, `iPos2:=GetPositionBetweenGrippers(doelpositie,...)`): verschillen `iPos1` en `iPos2`, dan zit er minstens één klem tussen de huidige en de doelpositie, en moet de machine "rond de klemmen" bewegen (extra Y-uitwijkbeweging) in plaats van rechtstreeks te interpoleren.

## Aandachtspunten / te verifiëren

1. **`ChangeTransformation`/de basis-`CalcDirect`-semantiek zelf zitten in de ROB-library** (`ROB.FB_AdditionalTransformationTCP`), niet in dit project — enkel via een tweede LogicBuilder-instantie op de `.library` te lezen, zie de projectgeheugen-notitie "Library-broncode inzien via 2e instantie" (OpenProject accepteert het `.library`-pad rechtstreeks) (nog niet gedaan voor ROB specifiek, enkel voor AUT_PD3Control).
2. Niet in deze skill: de portalloader-kinematica (`PortalX`/`PortalZ`/`Suction1-4`/...) - die staat in [[Personal-Boschert-LaserMachine--portalloader-kinematics]].

## Waar zoeken bij een concrete vraag

- "Wat betekent X=1234 in het exportbestand fysiek?" → positie van de meest rechtse klem op de X-as (`ax.X`), zie tabel hierboven.
- "Waarom raakt de kop de plaat niet op de verwachte plek?" → check eerst welke kop (Y vs LaserY) actief is (`ExecuteCode_CNC_CAM`/`etActualCamY`), dan of assen gekoppeld zijn (`xTransformationEnabled`/G311-G312), dan `GetPositionBetweenGrippers` voor klem-obstructie.
- "Waarom schakelt de machine tussen pons- en laserkop niet (snel genoeg)?" → `ExecuteCode_CNC_CAM`-stapmachine, met name stap 100-110 (verplichte volledige ontkoppeling vóór een nieuwe koppeling — geen directe wissel mogelijk).
- "Wat doen G311/G312 precies?" → sectie "Plaat-naar-machine-coördinatentransformatie" hierboven; volledige parametertabel in [[Personal-Boschert-LaserMachine--usercodes]].

## Methods/files geanalyseerd (skill hergenereren indien gewijzigd)

- `BOS_Common;2_DataTypes;ax` (asnummers-enum, volledig)
- `FB_UserCode;ExecuteCode_CNC_CAM` (volledige stapmachine)
- `FB_UserCode;Private;SetCAMY`
- `FB_UserCode;Private;GetPositionBetweenGrippers`
- `FB_UserCode;ProjectSpecific;CalcDirect`
- `PCConfig.Init` -> `CONFIG[].stMotion` (enkel als bron van de asinstellingen vermeld, niet zelf doorgelezen)
- `PRG_SetSingleClamp`, `PRG_SetAllClamps` (incl. `CheckChange`) in `9_Main;Sub programs;Clamps`; `PRG_Main;Logic_active` (wissen van `G_stClampPositions_WhenClamped`); `FB_UserCode;ExecuteCode` stappen `309050-309100` en `310010-310060`
- `FB_UserCode;ExecuteCode` — usercode-stappen `311000/311010` (G311, koppelen), `312000/312010` (G312, ontkoppelen), en de `GetPositionBetweenGrippers`-aanroepen rond stap `300` (G1xx-dispatch)
- Bron: CODESYS-project `CombiLaser4020_ME2.2.2_V2.23.0.2_temp` (poort 52301, via `mcp__CodesysServer__*`)
