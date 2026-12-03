---
name: project-diagnose-uitbreiding-52301
description: "Diagnose-uitbreiding met AddToList2 in CombiLaser4020 (52301) - wat gedekt is, wat bewust niet, en dat het nog niet gedownload/getest is"
metadata: 
  node_type: memory
  type: project
  originSessionId: 6a034cfd-ab90-49b1-bf56-7896c5224bdf
  modified: 2026-09-03T17:55:26.328Z
---

Op 03-09-2026 is in `CombiLaser4020_ME2.2.2_V2.22.1.2` (poort 52301) een volledige diagnoseslag
gedaan: **236 `fbDiag.AddToList2(...)`-regels** zodat een LLM achteraf uit de DiagViewer-log kan
afleiden *waarom* de machine deed wat ze deed. Compileert schoon en is opgeslagen —
**nog niet gedownload en niet op de machine getest**.

De opdracht was oorspronkelijk voor poort **52302** (FiberLaser); die instance draaide niet, en op
aangeven van de gebruiker is 52301 gedaan. **Dezelfde slag moet nog op 52302 gebeuren.**

## Gedekt
Loader (PRG_PortalLoader + 6 cyclusacties + ThicknessMeasurement, PRG_SetGripperPL,
PRG_ScissorTable, PRG_Homing_PortalLoader, FB_StandardHoming(_WithRelPos)), PRG_Main
(Safety/Logic/Proc/Output/Start_Action), PRG_PC_Commands, PRG_CNC, PRG_Hydraulic,
PRG_ToolChange(+Revo, Set/ResetActualTool), PRG_Door(Rechts), FB_UserCode
(**ExecuteCode**, **CheckCode**, UserCodeToLoaderCommand, ExecuteCode_BIN/CNC_CAM/Klep, root),
alle lasersubsystemen (FB_Laser_Base, HeightSensingUnit, LaserGenerator, AssistGasControl,
ProcutterLaserHead, ChillerControl, StudWelding), homing (FB_HomeOnSensorAndMotorEncoder,
HomingCombi_Die_C/Stamp_D/ChangerRot_G_old, PRG_Homing), klemmen (SetAllClamps, SetSingleClamp,
SercosTask_Homing, CalibrateClampSensor), **FB_CrashDetection**, PRG_FileHandling,
PRG_SafetyRelais_Fiessler, PRG_PositionDie, Limits_PortalXZ, PRG_RecoverFromTipTouch,
PRG_ResetErrors, PRG_RotationHead.

## Bewust NIET aangeraakt (al gedekt of niets te beslissen)
- POU's waarvan de eigen `q_sStatus`-setter of `CheckStatus` al elke status/fout logt
  (Voith_Hydraulic, GlobalCmd/SetBitState, FB_AXIS_CMD_TPL, FB_JoystickDirection, OPC,
  UserManagement, Modbus, Backup/LoadSave, ExtendedCommandHandler).
- Pure mapping/lookup: PRG_IO_Names, HWCopy_*, Init_*/Cam/Homing, FC_GetErrorText_*,
  TransStrings, BridgeBit.
- De BOS_Common-kopie van PRG_SafetyRelais_Fiessler (template; enkel de Application-kopie draait).

## Drie echte bugs gevonden, NIET gefixt (buiten opdracht)
1. `PRG_Main.Safety_Action`: `PRG_Door.i_xOpen;` / `PRG_DoorRechts.i_xOpen;` staan als losse
   expressies ("has no effect") — de veiligheidsmelding "Door must remain open when the portal is
   in the machine" wordt gezet maar **de deuren gaan niet open**.
2. `Pick_from_machine_7000` stap 7075: `iPickTries` daalt élke cyclus zolang `CheckStepByStep()`
   FALSE geeft → in step-by-step-modus is het aantal pogingen meteen op.
3. `FB_UserCode.CheckCode`: vijf kale `ELSE RETURN;`-uitgangen verlaten de functie nadat
   `iNrOfExecuteUserGCodes` al opgehoogd is → een half ingevulde bufferregel blijft staan.
   (Wordt nu wel gelogd.) Ook: `ExecuteCode` 900020/990020 testen tweemaal dezelfde term
   `(etActualCamY=ET_CNC_CAM.Unknown) AND (etActualCamY=ET_CNC_CAM.Unknown)`.

**Hoe toepassen:** zie [[reference-addtolist2-diagnostics]] voor signatuur, formaat en guard-regels.
Patch-scripts (RunScript + regex, lambda-vervangingen) staan in de scratchpad van die sessie, zie
[[reference_mcp_multiline_edits_runscript]].
