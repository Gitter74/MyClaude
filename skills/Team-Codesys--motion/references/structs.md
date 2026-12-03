# Structs en enums

Uit `AUT_Motion_Shared` (veldbus) en `AUT_Template_PD` (Sercos). Enkel de velden die je in
een project gebruikt; de volledige declaratie staat in de lib. Elke struct heeft verborgen
velden `wStructType0` / `ulStructType*` waarmee de FB het type controleert: niet aanraken.

## `CMD`

| Veld | Veldbus `ST_Axis_CMD` | Sercos `ST_AXIS_CMD_TPL(_LXM32S)` |
|---|---|---|
| `xEnable`, `xDisable`, `xResetErrors` | ja | ja |
| `lrPosition`, `lrVelocity`, `lrAcceleration`, `lrDeceleration` | ja | ja |
| `lrJerk` | - | ja |
| `lrSetPosition` | - (positie in `CONFIG.stHoming.lrSetPosition`) | ja (voor `xSetPos`, `xWriteAxisEncoder`) |
| `xSetPos`, `xStartHome` | ja | ja |
| `xResetHomed` | ja | - |
| `xWriteEncoder` / `xWriteAxisEncoder` | `xWriteEncoder` | `xWriteAxisEncoder` |
| `xStartAbs`, `xStartRel` | ja | ja |
| `etStartVel` | `ET_Movedirection` | `ET_AXIS_MOVEDIRECTION_TPL` |
| `xStop`, `xEMCYStop` | ja | ja |
| `xStartGear`, `xStopGear` | ja | - |
| `xBrakeRelease` | - | ja |
| `byCamTableNr`, `xStartCAMCS`, `xStartCAMWS`, `xNewCam`, `xInstantNewCam`, `xStartAdditionalWs` | - | ja |
| `iWriteOutputs` | ja | ja (`_LXM32S`) |
| `st_eSM` / `stESM` | eSM-commando's | eSM-commando's (`_LXM32S`) |
| `i_xAcceptCmds` (default TRUE) | nieuwe commando's aanvaarden | idem |
| `i_xAllowToMove` (default TRUE) | as mag bewegen; FALSE stopt de as | idem |
| `stExt.sReserved` | expert, niet gebruiken | idem |

## `STAT`

| Veld | Veldbus `ST_Axis_STATUS` | Sercos `ST_AXIS_STATUS_TPL(_LXM32S)` |
|---|---|---|
| `xDriveReady` | verbinding ok, as geïnitialiseerd, drive klaar | idem |
| `xEnabled`, `xHomed`, `xHoming` | ja | ja |
| `lrPosition`, `lrVelocity` | ja | ja (+ `lrPositionLogEnc`, `lrFollowingError`, `rCurrent`) |
| `xInPosition` | binnen `lrInPositionWindow` van het laatste doel | idem |
| `xMoving`, `xMovingPositive`, `xMovingNegative` | ja | ja |
| `xAbsmoveReady`, `xRelMoveReady` | ja | ja |
| `xInGear` | ja | - |
| `xCamActive`, `xBrakeReleased`, `xConfigOK`, `xIsVirtual` | - | ja |
| `xCmdRejected` | - (weigering = fout) | één cyclus TRUE bij een geweigerd commando |
| `iState` | 3 geen voeding, 4 niet enabled, 6 enabled, 7 quickstop, 9 fout | idem |
| `byOpMode` | `ET_Axis_Opmode` | - |
| `uiInputs`, `uiOutputs`, `uiSafetyInputs` | ja | ja (`_LXM32S`) |
| `xWriteEncoderOk` | ja | ja (`_LXM32S`) |
| `xError` | ja | ja |
| `stError` | `ST_ErrorLine` (bron, nummer, tekst, extra info, tijd) | idem, + `sErrorString`, `stErrorInfo` |
| drive-fout / waarschuwing | - | `dwErrorNr`, `byErrorClass`, `xWarning`, `sWarningString` (`_LXM32S`) |
| `stExt` | eindschakelaars, ref, halt, `rRealPosition` | HW/SW-limieten, actuele acc/dec |

## `CONFIG`

Veldbus `ST_Axis_CONFIG`:

| Sub-struct | Inhoud |
|---|---|
| `stInit` | `sAxisName`, `etHardware` (`ET_Axis_Hardware`), `xVirtual`; `xInitialiseRatio`/`xConfigOk` enkel Sercos/SoftMotion |
| `stScaling` | `lrPosNumerator` motoromwentelingen = `lrPosDenominator` gebruikerseenheden, `lrPulsesPerRevolution`, `lrVelocityResolution` (1 = per s, 1/60 = per min), `xEnableModulo` + `lrModuloValueAxis`, `xInfinite` |
| `stHoming` | `iType`, `lrSpeedRefIn`, `lrSpeedRefOut`, `lrOffsetHoming`, `lrMaxDistanceOffLimit`, `lrSetPosition`, `lrAcceleration` |
| `stMotion` | `lrInPositionWindow`, `lrVelocityWindow`, `lrMinPosition`, `lrMaxPosition`, `lrMaxVelocity`, `lrMaxRamping`, `lrMaxSetupVelocity`, `lrEMCYRamp`, `timEMCYBlockTime`, `etDirection`, `etNotAllowToMoveMode` |
| `stGear` | `diRatioNumerator`, `diRatioDenominator`, `iGearMode`, `pMaster` |
| `stAbsEncoder` | `xAbsEncOn`, `lrOffsetAbsEncoder`, `lrSetEncoderPosition` |
| `st_eSM_out` / `st_eSM_act` | eSM-grenzen |
| `stExt` | motor/drive-gegevens (bij het opstarten gelezen), `stCommunication` (timeouts) |

Sercos `ST_AXIS_CONFIG_TPL_LXM32S`:

| Sub-struct | Inhoud |
|---|---|
| `stInit` | `sAxisName`, `iErrorReactionOffset`, `xNoExceptionHandler`, `xUseRefPositions` (default TRUE), `xEndLessInManualOPmode`, `iVelocityFilter` |
| `stMotion` | `lrInPositionWindow`, `lrVelocityWindow`, `lrMinPosition`, `lrMaxPosition`, `lrMaxVelocity`, `lrMaxSetupVelocity`, `lrMaxRamping`, `lrEMCYRamp`, `lrEMCYJerk`, `lrLimitswitchRamp`, `lrMaxDistanceOfLimits`, `lrMaxVelOfLimits`, `etDirection`, `etNotAllowToMoveMode` |
| `stFeedback` | motorgegevens (alleen lezen) |
| `stHoming` | `etHomingType`, `lrHomePosition`, `lrOffset` |
| `stEsM_out` / `stEsM_act` | eSM-grenzen |
| `stExt` | `iLimN` (default -3), `iLimP` (default -4), `iRef`: drive-ingang als limiet/ref (negatief = NC, 0 = uit); drive/motor-info |

## `ERR`

- Veldbus `ST_Errors`: `astErrors[1..10]` (`ST_ErrorLine`), `etResetErrors`
  (`NoReset`, `ResetOnce`, `ResetOnErrorReset`), `xNewError`, `udiErrorCounter`.
- Sercos `ST_AXIS_ERRORS_TPL`: `asErrorStr[1..10]`, `xNewError`.

## `PARAM` (`ST_Parameter`, voor beide)

- Eén opdracht: `i_xRead` / `i_xWrite` + `iq_stData` (`sName`, `uiIndex`, `bySubIndex`,
  `byLength`, `diValue`), terugmelding `q_xDone`, `q_xError`.
- Lijst (eenmalig): `i_xExecuteList`, `i_pastList`, `i_iList_NrOfParam`, `q_iList_Index`,
  `q_iList_ErrorIndex`.
- Scanlist (doorlopend): `i_xExecuteScanList`, `i_pastScanList`, `i_iScanList_NrOfParam`,
  `q_iScanList_Index`, `q_iScanList_ErrorIndex`.
- Backup/restore: `i_sFileName`, `i_xBinaryFile`, `i_sParameterListFile`,
  `i_xBackupParameters`, `i_xRestoreParameters`, `q_xParametersDone`, `q_xParametersError`,
  `q_sStatus`, `q_byProgress` (uitgevoerd in `Update()`).

## Enums

| Enum | Waarden |
|---|---|
| `ET_Axis_Hardware` (veldbus) | `SD3_CANopen`, `LXM32_CANopen`, `LXM32_ModbusTcp`, `LXM32_EthernetIP`, `LXM32_Sercos3`, `LXM32_EthernetIP_DPL`, `ILE_CANopen`, `ILS_CANopen`, `ILA_CANopen`, `ILS_ModbusTCP`, `ILA_ModbusTCP`, `CANopen`, `Synapticon_PD`, `Synapticon_M2xx` |
| `ET_Movedirection` | `Move_None` 0, `Move_Positive` 1, `Move_Negative` -1 |
| `ET_AXIS_MOVEDIRECTION_TPL` | `Standstill` 0, `Move_Positive` 1, `Move_Negative` -1 |
| `ET_NotAllowToMoveMode` | `StopAndDisable` 0 (default), `EMCStopAndDisable` 1, `Stop` 100, `EMCStop` 101, `None` 200 |
| `ET_AxisDirection` | `All` 0, `Positive` 1, `Negative` 2 (in welke richting de as mag bewegen) |
| `ET_ParameterConfig` | `Read` 1, `Write` 2, `Read_Compare` 5, `Read_StopAtError` 9, `Write_StopAtError` 10, `Read_pbyExtra` 17, `Write_OnChange` 18; bit 14 = error, bit 15 = done |
