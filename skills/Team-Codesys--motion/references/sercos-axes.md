# Sercos-assen (`AUT_Template_PD`)

LXM32S-assen op Sercos III, op een PacDrive-controller. De AUT-FB
`FB_AUT_AXIS_TPL_LXM32S` werkt samen met de Schneider `AXM.FB_AxisModule` (PD_AxisModule).
Die combinatie hoort er bij PacDrive altijd bij.

## Libraries

- `AUT_Template_PD` (as-FB en TPL-structs), `AUT_Motion_Shared` (`ST_Parameter`, lijsten),
  `AUT_SercosIIIComm` (service-data lezen/schrijven).
- Schneider: `PD_AxisModule` (`AXM`), `PD_Template` (`TPL`), `PD_PacDriveLib` (`PDL`),
  `PD_GlobalDiagnostics` (`GD`), SystemInterface.
- Altijd de nieuwste versies; catalogus in [[Team-Codesys--aut-libs]].

## Declaraties (GVL)

```iecst
VAR_GLOBAL CONSTANT
	Gc_iNrOfAxes			: INT := 2;
	Gc_iAxisX				: INT := 1;
	Gc_iAxisY				: INT := 2;
	Gc_iDiagListSize		: INT := 100;
	Gc_iMaxScanList			: INT := 5;
END_VAR

VAR_GLOBAL
	//Automotion
	G_afbAxes				: ARRAY[1..Gc_iNrOfAxes] OF FB_AUT_AXIS_TPL_LXM32S;
	CONFIG					: ARRAY[1..Gc_iNrOfAxes] OF ST_AXIS_CONFIG_TPL_LXM32S;
	CMD						: ARRAY[1..Gc_iNrOfAxes] OF ST_AXIS_CMD_TPL_LXM32S;
	STAT					: ARRAY[1..Gc_iNrOfAxes] OF ST_AXIS_STATUS_TPL_LXM32S;
	ERR						: ARRAY[1..Gc_iNrOfAxes] OF ST_AXIS_ERRORS_TPL;
	PARAM					: ARRAY[1..Gc_iNrOfAxes] OF ST_Parameter;
	G_aastScanList			: ARRAY[1..Gc_iNrOfAxes, 1..Gc_iMaxScanList] OF ST_ParameterData_Scan;
	G_aastAxisDiagnostics	: ARRAY[1..Gc_iNrOfAxes, 1..Gc_iDiagListSize] OF ST_DiagLine;

	//Schneider PD_AxisModule / PD_Template
	G_afbAxisModule			: ARRAY[1..Gc_iNrOfAxes] OF AXM.FB_AxisModule;
	G_astStandardModuleItf	: ARRAY[1..Gc_iNrOfAxes] OF TPL.ST_StandardModuleInterface;
	G_astException			: ARRAY[1..Gc_iNrOfAxes] OF TPL.ST_ExceptionList;
	G_astLogData			: ARRAY[1..Gc_iNrOfAxes] OF TPL.ST_LogDataList;
	G_astAxisModuleItf		: ARRAY[1..Gc_iNrOfAxes] OF AXM.ST_ModuleInterface;
END_VAR
```

`CONFIG`, `CMD`, `STAT`, `ERR`, `PARAM` zonder `G_`: vaste uitzondering (zie `SKILL.md`).

## Initialisatie: een programma `Init_<as>` per as (standaard)

Eén keer bij het opstarten, per as:

```iecst
Init_X(i_iAxis := Gc_iAxisX);	G_afbAxes[Gc_iAxisX].InitDrive(DRV_AxisX);
Init_Y(i_iAxis := Gc_iAxisY);	G_afbAxes[Gc_iAxisY].InitDrive(DRV_AxisY);
```

`InitDrive(DRV_<as>)` koppelt het drive-object uit de device tree aan de FB. Zonder
`InitDrive` meldt de FB 'Invalid drive (use InitDrive method)'.

### Programma `Init_X` (`VAR_INPUT i_iAxis : INT;`)

```iecst
//Standaard-interface
G_astStandardModuleItf[i_iAxis].i_sModuleName := G_astAxisModuleItf[i_iAxis].stMain.q_sDriveName;

//AxisModule-interface
G_astAxisModuleItf[i_iAxis].stMain.i_ifMaster     := DRV_<master>;		//master (virtuele as/encoder), of weglaten
G_astAxisModuleItf[i_iAxis].stMain.i_ifDrive      := DRV_AxisX;
G_astAxisModuleItf[i_iAxis].stMain.iq_lencEncoder := LE_AxisX;			//logische encoder, indien gebruikt

G_astAxisModuleItf[i_iAxis].stMain.i_lrMotionActiveVelLimit := 2;
G_astAxisModuleItf[i_iAxis].stMain.i_etMotionActiveVelType  := AXM.ET_MotionActiveVelType.Velocity;
G_astAxisModuleItf[i_iAxis].stMain.i_timMasterStop          := T#1S;
G_astAxisModuleItf[i_iAxis].stMain.i_xHwLimitPos            := FALSE;
G_astAxisModuleItf[i_iAxis].stMain.i_xHwLimitNeg            := FALSE;
G_astAxisModuleItf[i_iAxis].stMain.stReducedVelocity.i_xEnableReducedVelocity := FALSE;
G_astAxisModuleItf[i_iAxis].stMain.i_xStart                 := FALSE;

Homing();		//G_astAxisModuleItf[i_iAxis].stHome.*      (i_etMode en de sub-struct van die modus)
Manual();		//...stManual.*  (jog: vel, acc, dec, jerk, max. afstand)
Endless();		//...stEndless.*
Pos();			//...stPos.*     (standaardwaarden voor positioneren)
Cam();			//...stMultiCam.*
AxisFB();		//CONFIG/CMD/PARAM van de AUT-FB (zie hieronder)

G_astStandardModuleItf[i_iAxis].i_xEnable := TRUE;
```

- `stHome.i_etMode` (`PDL.ET_HomeMode`) kiest de homing-methode; elke methode heeft een eigen
  sub-struct (`stSensor`, `stLimitSwitch`, `stMoveOnPos`, `stSetpos`, `stTorque`,
  `stTouchProbe`, `stWritePos`). `CMD.xStartHome` voert de homing uit met deze instellingen.
- De lib heeft voor elke actie defaults (in `FB_AUT_AXIS_TPL_LXM32S`, map `Init_Axis`): een
  goede bron voor de veldnamen en commentaar per modus.

### Actie `AxisFB`

```iecst
CONFIG[i_iAxis].stInit.sAxisName			:= G_astAxisModuleItf[i_iAxis].stMain.q_sDriveName;
CONFIG[i_iAxis].stInit.xNoExceptionHandler	:= TRUE;		//geen exception handler in het project
CONFIG[i_iAxis].stInit.xUseRefPositions		:= FALSE;
CONFIG[i_iAxis].stExt.iLimN					:= 0;			//drive-ingang als eindschakelaar? 0 = niet
CONFIG[i_iAxis].stExt.iLimP					:= 0;
CONFIG[i_iAxis].stMotion.lrInPositionWindow	:= 0.1;
CONFIG[i_iAxis].stMotion.lrVelocityWindow	:= 10.0;

//Standaardwaarden in CMD
CMD[i_iAxis].lrVelocity		:= 100;
CMD[i_iAxis].lrAcceleration	:= 1000;
CMD[i_iAxis].lrDeceleration	:= 1000;
CMD[i_iAxis].lrJerk			:= 5000;

//Scanlist (Sercos-adres: P-0-index.0.subindex)
iScanListSize := 0;
fbAddToScanList.pastScanList   := ADR(G_aastScanList[i_iAxis, 1]);
fbAddToScanList.piScanListSize := ADR(iScanListSize);
fbAddToScanList.AddToScanList(sName:='MotorTemp', uiIndex:=3000+16#1C, bySubIndex:=16#11, byLength:=2,
	etConfig:=ET_ParameterConfig.Read, diValue:=0, pdiValue:=ADR(G_adiMotorTemp[i_iAxis]), wUpdate:=500);
PARAM[i_iAxis].i_pastScanList        := ADR(G_aastScanList[i_iAxis, 1]);
PARAM[i_iAxis].i_iScanList_NrOfParam := iScanListSize;
PARAM[i_iAxis].i_xExecuteScanList    := TRUE;
```

Let op de defaults van `CONFIG`:

- `stExt.iLimN` = -3 en `stExt.iLimP` = -4: drive-ingangen 3 en 4 zijn standaard
  **normaal gesloten eindschakelaars** (negatief = NC, positief = NO, 0 = niet gebruikt).
  Gebruik je ze niet, zet ze dan op 0. `stExt.iRef` is de referentie-ingang (standaard 0).
- `stInit.xUseRefPositions` staat standaard op TRUE: de REF-positie van de as telt mee in
  `STAT.lrPosition`, `xInPosition`, ...
- `stInit.xNoExceptionHandler` = TRUE: zonder exception handler wist `CMD.xResetErrors` de
  exception list.
- `stMotion.lrEMCYRamp` moet >= `lrMaxRamping` zijn, `lrLimitswitchRamp` >= `lrEMCYRamp`
  (of 0). `lrMaxVelocity` en `lrMaxRamping` worden door de FB begrensd op de grenzen van de drive.

### Alternatief: init door de lib

Laat je `G_astAxisModuleItf[i].stMain.i_ifDrive` leeg en roep je wel `InitDrive` op, dan vult
de FB de interfaces zelf in met de defaults uit `Init_Axis`. Staat `i_ifDrive` al ingevuld,
dan meldt hij 'External initialisation' en raakt hij ze niet aan. De standaard is de eigen
`Init_<as>`.

## Aanroep (elke cyclus)

```iecst
FOR i := 1 TO Gc_iNrOfAxes DO
	//AUT-as-FB
	G_afbAxes[i](
		i_pstCONFIG				:= ADR(CONFIG[i]),
		i_pstCMD				:= ADR(CMD[i]),
		i_pstSTAT				:= ADR(STAT[i]),
		i_pstERR				:= ADR(ERR[i]),
		i_pstPARAM				:= ADR(PARAM[i]),
		iq_stStandardModuleItf	:= G_astStandardModuleItf[i],
		iq_stException			:= G_astException[i],
		iq_stAxisModuleItf		:= G_astAxisModuleItf[i]);
	G_afbAxes[i].i_stDiagnostics.pList      := ADR(G_aastAxisDiagnostics[i, 1]);
	G_afbAxes[i].i_stDiagnostics.uiListSize := Gc_iDiagListSize;

	//Schneider AxisModule
	G_astStandardModuleItf[i].i_xEnable := <Sercos OK>;
	G_afbAxisModule[i](
		iq_stStandardModuleItf	:= G_astStandardModuleItf[i],
		iq_stExceptionList		:= G_astException[i],
		iq_stLogDataList		:= G_astLogData[i],
		iq_stAxisModuleItf		:= G_astAxisModuleItf[i]);
END_FOR
```

- De AUT-FB zet de commando's om naar `iq_stStandardModuleItf.iq_diCmd`; de AxisModule voert
  ze uit. Beide moeten dus elke cyclus lopen.
- `i_xEnabled` van de AUT-FB staat standaard op TRUE.
- Statussen van de FB bij het opstarten (`q_sStatus`): 'Initialising', 'Wait for
  Sercos.State=0 for initialisation', 'Sercos not ready'. `STAT.xDriveReady` en
  `STAT.xConfigOK` worden pas TRUE als Sercos in fase 4 staat en de configuratie klaar is.

## `Update()` (optioneel)

`G_afbAxes[i].Update()` voert bij Sercos-assen de backup/restore van drive-parameters uit
(`PARAM.i_xBackupParameters` / `i_xRestoreParameters`). Roep je het niet op, dan doet de FB
het zelf om de seconde. In een tragere taak is aan te raden bij meerdere assen; de gebruiker
beslist.
