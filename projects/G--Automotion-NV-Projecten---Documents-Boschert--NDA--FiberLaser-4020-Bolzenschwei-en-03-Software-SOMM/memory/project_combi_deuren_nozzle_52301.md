---
name: project-combi-deuren-nozzle-52301
description: "Combi 52301 — deadlock nozzlechange (lrRequiredNozzle nooit geschreven) + linker/rechter deuren PRG_Door/PRG_DoorRechts toegevoegd 23-07-2026; compileert+opgeslagen, nog downloaden/testen"
metadata: 
  node_type: memory
  type: project
  originSessionId: 69718f6f-540a-4e66-9480-e1c29af53aeb
  modified: 2026-07-23T12:32:06.087Z
---

Sessie 2026-07-23 op **52301 CombiLaser4020_ME2.2.2_V2.22.0.10** met **52302 FiberLaser_ME2.2.2_V2.16.2_temp** als werkende referentie. Vervolg op [[project-portalloader-52301-integratie]].

## 1. Deadlock "wacht op nozzlechange" — root cause gevonden, fix NOG NIET toegepast

NC stond op `udiStepNr=313160` ("wait for plate by loader"), loader op `uiStepNr=6010` ("wait for nozzle change"). Er moest géén wissel gebeuren: gevraagd 1.2 = `Gr_rActualNozzleSize` 1.2, `xChangeNozzle=FALSE`.

Oorzaak: `q_stFeedback.lrRequiredNozzle` wordt in 52301 **nergens geschreven** (enkel gedeclareerd in `ST_UserGCodeFeedback_Ext`, enkel gelezen in `PRG_PortalLoader;Cycle;Place_in_machine_6000` stap 6010). Blijft 0 → `ABS(0-1.2)>0.1` → wacht eeuwig.

In 52302 staat de ontbrekende regel in `FB_UserCode;CheckCode`, case `200: //Init`, direct na het parsen van `nozzle=`:
```
q_stFeedback.lrRequiredNozzle:=stExecuteUserGCodes[iNrOfExecuteUserGCodes].lrPos[1];
```
**Nog toe te voegen.** Werkt pas bij het inlezen van een nieuwe G-code; een lopende vastzittende cyclus komt er niet mee los.

## 2. Deuren links/rechts — doorgevoerd, compileert, opgeslagen

Gat: `Gq_xOpenDoorLeft/CloseDoorLeft/OpenDoorRight/CloseDoorRight` (Festo2_1_8.0-.3) werden **nergens aangestuurd**, en `Gi_xLeftDoorOpen`/`Gi_xRightDoorOpen` nergens gelezen. Ook `Gi_xDoorClosed`/`Gi_xCoverClosed` hebben in 52301 geen real-mapping (in 52302: `NOT DI_14.Value`/`DI_13` in `HWCopy_Inputs;Real_Laser`); DI_13/14/15 staan alleen in PRG_IO_Names.

Beslissingen van Bart:
- "deur dicht" voor de hauben = **interlocks** (`Gi_xInterlockDoorX AND Gi_xInterlock_FrontDoorX`) — er is geen dicht-sensor per hauben.
- **loaderdeur = linkerdeur** → `PRG_Door` behoudt `Gi_xSensorDoorOpen/Closed` (portaal-IO, 3 posities) als sensoren; alleen de outputs zijn toegevoegd.

Doorgevoerd:
- `PRG_Door` stuurt nu `Gq_xOpenDoorLeft`/`Gq_xCloseDoorLeft` (patroon uit 52302, dat daar `Gq_xDoorOpen/Close` stuurt); nieuwe output `q_xInterlockOk` (links). `q_xDoorIsClosed` **ongewijzigd** gelaten zodat PRG_PortalLoader/Limits_PortalXZ niet breken.
- Nieuw `PRG_DoorRechts` (Application;4_FunctionBlocks), analoog; `q_xDoorIsClosed` uit de rechter-interlocks, `q_xDoorIsOpen` uit `Gi_xRightDoorOpen`.
- Beide aangeroepen in `PRG_Main;Logic_active` (naast de bestaande `PRG_Door()`) en in `PRG_Main;Safety_Action` bij portal-in-machine, analoog aan 52302's `PRG_Door(i_xOpen:=TRUE)`. De bestaande `Gq_xDoorOpen:=TRUE` daar is bewust behouden.

Let op: in 52301 is `Gq_xDoorOpen` een *request* (gezet door ExecuteCode/Logic_active/Safety_Action) en gebridged naar `byDummy` = dode output; in 52302 is het de PRG_Door-*output*. Niet verwarren.

**Nog te doen:** nozzle-regel toevoegen, downloaden, testen. Niets hiervan is live getest (machine stond in virtual mode).

**Why:** root causes zijn live geverifieerd met ReadVariables terwijl de machine vastzat; die toestand is nu weg.

**How to apply:** verifieer tegen de huidige code voor je dit als feit aanhaalt.
