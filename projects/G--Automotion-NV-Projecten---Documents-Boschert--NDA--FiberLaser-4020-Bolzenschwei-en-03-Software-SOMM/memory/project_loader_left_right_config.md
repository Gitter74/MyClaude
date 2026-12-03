---
name: project-loader-left-right-config
description: Loader links/rechts (etLoaderConfig) in CombiLaser4020 + BoschertCNC — ontwerpbeslissingen en stand van zaken (27-07-2026)
metadata: 
  node_type: memory
  type: project
  originSessionId: 7f54f916-b744-4938-9c4f-637d23cf08df
  modified: 2026-07-27T09:54:08.960Z
---

Loader-zijde configureerbaar gemaakt via `G_stMachine.stSettings.stOptions.etLoaderConfig`
(`ET_LoaderConfiguration`: `loader_right_side=0` / `loader_left_side=1`). Machine staat nu op
**loader_left_side**.

**Domeinkennis van Bart (niet af te leiden uit de code — de lrX-waarden suggereren het omgekeerde):**
`stPlateReference_Bolt1` = **linkerkant** van de plaat (lrX = 540),
`stPlateReference_Bolt2` = **rechterkant** van de plaat (lrX = -650).
Loader rechts ankert op bout 1, loader links op bout 2.

**Ontwerpbeslissing:** het PortalX-assenstelsel hangt aan de loaderhardware. PortalX 0…8430 houdt
zijn betekenis (0 = machinezijde, 8430 = plaatstapel) in beide opstellingen. Alle
`stMechanics`-rechthoeken en alle bewegingssetpoints houden hun waarden — **enkel de tekening
spiegelt**. Bevestigd in de code: `Limits_PortalXZ`, `Pick_Plate_2000` en `CalcPlate` drukken alles
uit in loader-lokale `stMech.*`-termen. Er is géén loadervisualisatie in CODESYS; de popup is
100% C#.

**PLC:** geen logicawijziging nodig. Enkel de optiewaarde gezet, gecompileerd en opgeslagen.

**C#** (`R:\Projects\Boschert\BOSHERT_LaserMachine`): `MachineVisualistion.LoaderOnLeft` /
`SetLoaderOffsetX()` / `LoaderToWorldX()` / `WorldToLoaderX()` / `MirrorLoaderFigs()` in
`9_Main\Frm_RunForm_Machine_PortalLoader.cs`; spiegeling toegepast op `loaderFigs` vóór
`InitLaserMachine[_Vertical]()`. Ontwerpdoc bijgewerkt:
`0_ReleaseNotes\Doc_PortalLoader_Visualisatie.md` §2 en §8.

**Portaal 700 mm naar links + X-as 700 mm langer (27-07-2026):** de hele loader staat 700 mm verder
van de machine, de rail is aan de verre kant 700 mm verlengd. Online gezet (virtuele mode):
`lrBolt1_PositionX` 223→923, `stMechanics.stX.lrX2` 9920→10620, `PCConfig.Init[8].rMax` 8430→9130
én `.rZero` 8430→9130. Tafels/plaatstapel loader-lokaal ongewijzigd.

**Belangrijke index-val:** `PCConfig.Init` wordt geïndexeerd met het PD3Control-nummer, NIET met de
`ax`-enum. `SetConfig(G_stMachine.aetAxisConfig[i], i)` maakt de koppeling; PortalX = **index 8**
(`ax.PortalX` = 9 levert PortalZ op!). `CONFIG[..].stMotion.lrMaxPosition` wordt elke cyclus uit
`PCConfig.Init[..].rMax` overschreven → altijd de Init-waarde schrijven.
PortalX homet op de **positieve** limiet (`Gi_xPortalLimXp`), dus `rZero` = `rMax`; verleng je de
rail, dan moeten beide mee.

**X-as omgekeerd bij loader links (27-07-2026):** gekozen aanpak = **grensconversie**, niet een
richtingsfactor door de hele cyclus. `FC_PortalXToAxis` / `FC_PortalXFromAxis` (map `PortalLoader`)
spiegelen rond `CONFIG[ax.PortalX].stMotion.lrMin+lrMax` en zijn hun eigen inverse. Alle mechanics,
setpoints en cycluslogica blijven in het KLASSIEKE stelsel (X=0 aan de machinezijde); enkel waar de
code de as raakt wordt omgezet: `StartAbs` (+ richtingstest "naar de machine"), elke
`STAT[ax.PortalX].lrPosition`-lezing, `CMD[ax.PortalX].SetPosition`, `G_lrPosZeroBolts_*`
(= `DRV_Portal_X.MechPosition`), de joystickgrenzen en de virtuele sensoren.

Valkuilen die echt fout gingen: `Limits_PortalXZ` (venster `lrX0>lrX1` → Z-beveiliging valt
stilzwijgend weg; ook de **Override-vlaggen** min/max moeten wisselen), `StartAbs`
("naar de machine = negatief"), `Virtual_Portal` (`Gi_xPortalInMachine := pos<500`),
`Safety_Action` (deurinterlock op `lrMinimumXWhenDoorClose`). `G_lrPosZeroBolts_p/_n` zijn
sensor-flanken, GEEN richting → niet wisselen.

**Nog te doen / open:**
- `PCConfig.Init[8].rZero` moet **0** worden (staat nu op 9130); home-switch `Gi_xPortalLimXp` ligt
  in het omgekeerde stelsel aan de minimumkant. Nog niet geschreven (MCP was offline).
- LXM32 draairichting omkeren (hardware/commissioning, niet vanuit dit project).
- Downloaden + testen in virtuele mode.
- Visueel testen in de popup (links én rechts); `lrBolt1_PositionX` is de tuningknop voor de
  uitlijning.
- Machine-gerefereerde loaderposities die fysiek óók +700 moeten bij deze verplaatsing, maar nog
  NIET aangepast zijn: `lrBolt1_SensorPositionX` (32), `lrMinimumXWhenDoorClose` (500),
  `lrSkeletonPickPositionX` (405).
- Instelling in de settingsschermen: Bart doet dit zelf.
- `lrSkeletonPickPositionXLaserMachine` en `lrLaserPositionXSkeletonSensor` zijn loader↔laser
  gekoppeld en moeten opnieuw ingeleerd worden op een echt gespiegelde machine.
- `PRG_PortalLoader` verwijst naar `PRG_Door` (linkerdeur); bij een fysiek gespiegelde machine gaat
  de loader door de andere deur → zie [[project-combi-deuren-nozzle-52301]].
