---
name: reference-cadcam-loader-records
description: "Hoe HOLD_PART/STACK_PART uit een CADCAM-bestand tot bij de loader in de PLC raken (BoschertCNC) — routing, cupnummers, 410/411"
metadata: 
  node_type: memory
  type: reference
  originSessionId: 7f54f916-b744-4938-9c4f-637d23cf08df
  modified: 2026-07-27T11:26:41.393Z
---

Keten (CODESYS ziet het tekstbestand NOOIT):

```
*.txt → CadCam.Load()  → routing op (-MODEL …), CadCam.cs:56/68/129
         BO_FIBERLASER      → CadCamBoshert
         BO_AUTOMATION_FL   → CadCamFiberLaser
         BO_SE_PUNCH_LASER  → CadCamPunchLaser
   → CadCamLoaderData (gedeelde parser, sinds 27-07-2026)
   → LoaderInfo → StackingInfoClass (palletlayout) + PathExecution_ExecuteList.cs:1137
   → regels "410;n=..;X1=..;S1..S4=..;C1..C4=.." en "411;n=..;X1=..;Y1=..;P=..;D1=..;D2=..;ID=..;A=[..]"
   → PLC FB_UserCode.UserCodeToLoaderCommand (410/810, 411/811, 412/812)
   → ST_LoaderCommand → PRG_PortalLoader
```

**Cupnummer = vacuümuitgangsnummer**, niet een zuigbalk. `Cups<a>-<b>=masker` : bit 0 van het
masker is cup `<a>`. De grenzen staan in de tag zelf en mogen door de post veranderen.
Mapping naar `awSuction[1..4]` volgt `PRG_SetGripperPL.SwitchOnSuction` (ET_SuctionConfig.cups):

| cups | → |
|---|---|
| 1–11 | awSuction[1].0–.10 |
| 12–22 | awSuction[2].0–.10 |
| 23–33 | awSuction[3].0–.10 |
| 34–44 | awSuction[4].0–.10 |
| 45–47 | **awSuction[1].11–.13** |

Daarom is `Cups34-47` een groep van 14 bits. Cups >47 bestaan niet op deze machine.

`HOLD_PART.X` = sheet-X voor zuiglijn 1; controle: `HOLD.X − DistancefromBL_ToSl1X` = de 4e
parameter van `NEW_PART` (de X van het onderdeel op de plaat).
`STACK_PART.X/Y` = palletpositie van zuiglijn 1; stuk-hoek = `X − DistancefromBL_ToSl1X`.
`Palette` is **signed**: −1 = geen pallet (wordt in `StackingInfoClass_Calculation.cs:313`
genormaliseerd naar 0 vóór gebruik).

Let op: `CadCamFiberLaser.Load()` geeft `true` terug zolang er items zijn en **negeert `Error`**
(`:694`); `CadCamPunchLaser.Load()` doet dat wél (`return string.IsNullOrEmpty(Error)`).

Zie [[project-loader-left-right-config]].
