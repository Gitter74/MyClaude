---
name: project-portalloader-52301-integratie
description: "PortalLoader-integratie 52301 (Combi) vs 52302 (Fiber) — analyse + 24 fixes doorgevoerd 17-07-2026; compileert, nog downloaden/testen"
metadata: 
  node_type: memory
  type: project
  originSessionId: 7ee71953-6d7c-4baf-9597-7c3f12d777e4
---

Volledige vergelijking + reparatie op 2026-07-17 van de portalloader in **52301 CombiLaser4020_ME2.2.2_V2.22.0.9** (doel) tegen **52302 FiberLaser_ME2.2.2_V2.21.0.2_temp** (uitgetest). Documentatie: https://claude.ai/code/artifact/7fb41e67-e844-4f67-8ea0-cecb950de7a5

**Kern:** de kopieerslag was goed (PRG_PortalLoader 36/42 blokken byte-identiek, alle 30 loader-structs identiek). Alle problemen zaten in de randintegratie.

**GlobalCmd — belangrijk:** 52302 heeft óók PRG_GlobalCmd/GVL_GlobalCmd/ST_GlobalCmd, maar dat is daar **volledig dode code** (G_stGlobalCmd komt nergens voor buiten zijn GVL). 52302 werkt met losse globale BOOLs in GVL_Program_Variables. 52301 is de doorontwikkelde variant met ARRAY[1..2] + ET_GlobalCmdAxes (All=0, Laser=1, Portal=2). Zie [[project-stglobalcmd-all-index-fix]].

**Twee foutklassen bij de omzetting (beide stil — compileren, arrays zijn [0..2]):**
1. `G_x…Portal` → `[Laser]` : de loader keek naar de laser (StopEMCY, xLoaderDisabled, lichtschermmelding, watchdog).
2. `G_x…Laser` → `[All]` : de laser eiste de loader (PRG_CNC 10x, PRG_RecoverFromTipTouch, PRG_ManualSearchClamps, PRG_SetAllClamps, CAMS_Enable, ResetNaLichtscherm_Laser, PRG_Homing). Met loader uit faalden CNC-hervatten, tiptouch-recovery, klemmen zoeken en homing.

**IO-laag — les:** de Fiber-IO is mét originele variabelenamen aan de Combi device tree toegevoegd. `TM5_71U3_00_07` e.d. bestaan gewoon (mapping van BC_TM5NS31_PL1/PL2-modules). **Een grep op GetHardwareTree bewijst niets** — die toont alleen devicenamen (TM5SDI12D_5), niet de IO-mappingnamen; gebruik GetDeviceParameters. MAAR: de Festo-namen moeten `_PL`-infix krijgen (`Festo1_PL_1_8`), want `Festo1_1_8` bestaat in 52301 als **Combi-eigen** klemmen-eiland → blind kopiëren stuurt loader-logica naar Combi-kleppen zonder compilerfout. Fiber's `BridgeBit2` = Combi's `BridgeBitBit`.

**Doorgevoerd (24 fixes, elk gevolgd door compile, project opgeslagen):** Real_Portal ontcommentarieerd; loader-outputs gemapt (c_iMaxOutputs 140→220); dubbele Real_Portal/Virtual_Portal-aanroepen weg; portal-homing geport in PRG_Homing (buffering, alleen-loader-tak, gripper-safe-poort stap 95-98, wachtstap 800, foutcode Error_homing_portal_loader=181); OnHomingRequest routeert op asfunctie; PRG_Main.Subs.StopAll gesplitst per groep (loader-abort was onbereikbaar); StopAll(All)→StopAll(Portal) op loader-foutpaden (beslissing gebruiker); alle index-fouten; gedupliceerd watchdog-blok uit Proc_active; PRG_TeachMode i_etMode:=etNewMode (legde héle handbediening plat, ook XYZ); PRG_Door() aangeroepen in Logic_active; i_xStopEndOfCycle aan; ifDiag:=fbDiag 2x; 12 verschoven SetBitState-titels; q_xSomeAxesInError bij Sercos-uitval FALSE→TRUE; sAxesNotHomed CONCAT-kopieerfout.

**Nog te doen / beslissingen voor Bart:**
- **Downloaden + live testen** — niets is getest.
- Safety_Action portal-in-machine: ik verving Fiber's hardcoded 385 door `G_stMachineLoader.stSettings.lrMinimumXWhenDoorClose`. Bevestigen.
- ST_ExternalVisu = weesobject (geen G_stExternalVisu, geen HandleExternalView). Porten of opruimen?
- PRG_ToolChange wacht op `[All]` → toolchange faalt met loader uit. Machinebeslissing, bewust niet aangeraakt.
- G_xRecoveringFromTipTouch bestaat niet in 52301 (in 52302 alleen gezet/gereset, nooit gelezen — HMI-vlag?).

**Why:** deze analyse kostte veel tokens (6 subagents); conclusies zijn geverifieerd tegen echte code.

**How to apply:** verifieer of de fixes nog in de code staan voordat je ze aanhaalt.
