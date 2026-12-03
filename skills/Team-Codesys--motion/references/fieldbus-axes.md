# Veldbus-assen (`AUT_Motion_M2xx` / `AUT_Motion_PD`)

CANopen-, Modbus TCP- of EtherNet/IP-assen op een M-controller (`AUT_Motion_M2xx`) of op
PacDrive (`AUT_Motion_PD`). De code hieronder is in beide libs dezelfde. Voorbeeld: twee
LXM32-assen op CANopen.

## Libraries

- `AUT_Motion_M2xx` **of** `AUT_Motion_PD`, plus `AUT_Motion library shared objects` (`AUT_Motion_Shared`).
- De Schneider GMC Independent-libs (PLCopen MC, Lexium, CANopen, ...) die de AUT-lib zelf refereert.
- Altijd de nieuwste versies; de lib-catalogus staat in [[Team-Codesys--aut-libs]].

## Declaraties (GVL)

```iecst
VAR_GLOBAL CONSTANT
	Gc_iNrOfAxes			: INT := 2;
	Gc_iAxisX				: INT := 1;
	Gc_iAxisY				: INT := 2;
	Gc_iDiagListSize		: INT := 100;
	Gc_iMaxScanList			: INT := 5;
	Gc_iMaxList				: INT := 5;
END_VAR

VAR_GLOBAL
	G_afbAxes				: ARRAY[1..Gc_iNrOfAxes] OF FB_AXIS_LXM;

	CONFIG					: ARRAY[1..Gc_iNrOfAxes] OF ST_Axis_CONFIG;
	CMD						: ARRAY[1..Gc_iNrOfAxes] OF ST_Axis_CMD;
	STAT					: ARRAY[1..Gc_iNrOfAxes] OF ST_Axis_STATUS;
	ERR						: ARRAY[1..Gc_iNrOfAxes] OF ST_Errors;			//optioneel
	PARAM					: ARRAY[1..Gc_iNrOfAxes] OF ST_Parameter;		//optioneel

	G_aastAxisDiagnostics	: ARRAY[1..Gc_iNrOfAxes, 1..Gc_iDiagListSize] OF ST_DiagLine;
	G_aastScanList			: ARRAY[1..Gc_iNrOfAxes, 1..Gc_iMaxScanList] OF ST_ParameterData_Scan;
	G_aastList				: ARRAY[1..Gc_iNrOfAxes, 1..Gc_iMaxList] OF ST_ParameterData;

	G_xInitDone				: BOOL;
END_VAR
```

- `CONFIG`, `CMD`, `STAT`, `ERR`, `PARAM` zonder `G_`: vaste uitzondering (zie `SKILL.md`).
- Kies de as-FB volgens de drive: `FB_AXIS_LXM` (Lexium 32), `FB_AXIS_ILX` (ILA/ILE/ILS),
  `FB_AXIS_SD328`, `FB_AXIS_SYNAPTICON_M2xx` / `_PD`, `FB_AXIS_EIP_DPL` (enkel PD). Gebruik
  geen FB die in de lib op *exclude from build* staat.
- Assen van een ander type krijgen elk een eigen FB-array; `CONFIG`/`CMD`/`STAT` blijven dan
  één array over alle assen.

## Programma-opbouw

```iecst
//PRG_Motion (hoofdtaak)
IF (G_xInitDone = FALSE) THEN
	Init_X();
	Init_Y();
	G_xInitDone := TRUE;
END_IF
AxisCalls();
```

### Init per as (actie `Init_X`)

```iecst
iAxis := Gc_iAxisX;

CONFIG[iAxis].stInit.sAxisName			:= 'X-axis';
CONFIG[iAxis].stInit.etHardware			:= ET_Axis_Hardware.LXM32_CANopen;

//Schaal: lrPosNumerator motoromwentelingen = lrPosDenominator gebruikerseenheden
CONFIG[iAxis].stScaling.lrPulsesPerRevolution	:= 16384;
CONFIG[iAxis].stScaling.lrPosNumerator		:= 1;
CONFIG[iAxis].stScaling.lrPosDenominator	:= 1;		//1/1: eenheid = omwenteling
CONFIG[iAxis].stScaling.xInfinite			:= FALSE;

CONFIG[iAxis].stMotion.lrMinPosition		:= 0;
CONFIG[iAxis].stMotion.lrMaxPosition		:= 1000;
CONFIG[iAxis].stMotion.lrInPositionWindow	:= 1;
CONFIG[iAxis].stMotion.lrVelocityWindow		:= 1;
CONFIG[iAxis].stMotion.lrMaxVelocity		:= 100;		//usr/s
CONFIG[iAxis].stMotion.lrMaxRamping			:= 1000;	//usr/s²
CONFIG[iAxis].stMotion.lrEMCYRamp			:= 5000;	//usr/s²
CONFIG[iAxis].stMotion.etNotAllowToMoveMode	:= ET_NotAllowToMoveMode.StopAndDisable;

CONFIG[iAxis].stHoming.iType				:= 35;		//35 = set dimensions; zie ST_Axis_HOMINGPARAM
CONFIG[iAxis].stHoming.lrSetPosition		:= 0;
CONFIG[iAxis].stHoming.lrSpeedRefIn			:= 50;
CONFIG[iAxis].stHoming.lrSpeedRefOut		:= 100;
CONFIG[iAxis].stHoming.lrMaxDistanceOffLimit := 10;
CONFIG[iAxis].stHoming.lrOffsetHoming		:= 0;
CONFIG[iAxis].stHoming.lrAcceleration		:= 100;
```

- `etHardware` moet passen bij de FB; `FB_AXIS_LXM` aanvaardt `LXM32_CANopen`,
  `LXM32_ModbusTcp`, `LXM32_EthernetIP` (anders: 'Wrong hardware configuration').
- De homing-instellingen worden bij `xStartHome` gecontroleerd: `lrSetPosition` binnen
  min/max (tenzij `xInfinite`), de snelheden > 0 en niet boven `lrMaxVelocity`, `iType` > 0.
- `stInit.xInitialiseRatio` en `stInit.xConfigOk` zijn enkel voor Sercos/SoftMotion.
- Een virtuele as: `CONFIG[i].stInit.xVirtual := TRUE` (de FB simuleert dan de as).

### Scanlist en lijst (optioneel, ook in de init-actie)

De **scanlist** leest of schrijft drive-parameters doorlopend (elke `wUpdate` ms). De
**lijst** voert één keer een reeks lees/schrijfopdrachten uit.

```iecst
//Scanlist
iScanListSize := 0;
fbAddToScanList.pastScanList   := ADR(G_aastScanList[iAxis, 1]);
fbAddToScanList.piScanListSize := ADR(iScanListSize);
fbAddToScanList.AddToScanList(sName:='MotorTemp', uiIndex:=16#301C, bySubIndex:=16#11, byLength:=2,
	etConfig:=ET_ParameterConfig.Read, diValue:=0, pdiValue:=ADR(G_adiMotorTemp[iAxis]), wUpdate:=500);

PARAM[iAxis].i_pastScanList        := ADR(G_aastScanList[iAxis, 1]);
PARAM[iAxis].i_iScanList_NrOfParam := iScanListSize;
PARAM[iAxis].i_xExecuteScanList    := TRUE;

//Lijst (eenmalig)
iListSize := 0;
fbAddToList.pastList   := ADR(G_aastList[iAxis, 1]);
fbAddToList.piListSize := ADR(iListSize);
fbAddToList.AddToList(sName:='...', uiIndex:=..., bySubIndex:=..., byLength:=..,
	etConfig:=ET_ParameterConfig.Write, diValue:=..., pdiValue:=0);

PARAM[iAxis].i_pastList        := ADR(G_aastList[iAxis, 1]);
PARAM[iAxis].i_iList_NrOfParam := iListSize;
PARAM[iAxis].i_xExecuteList    := TRUE;
```

- Index en subindex volgen het veldbustype: CAN `index:subindex`, Modbus het logische adres
  (geen subindex), Sercos `P-0-index.0.subindex`.
- `etConfig`: `Read` (1), `Write` (2), `Write_OnChange` (18: schrijven als de waarde wijzigt),
  `Read_Compare` (5), ... (`ET_ParameterConfig`). Bit 14/15 van `etConfig` zijn de
  terugmelding error/done.
- `AddToScanList_callback` / `_callback_2` krijgen een pointer naar een BOOL die de FB zet als
  de opdracht uitgevoerd is (`_callback_2` heeft ook `wUpdate`). Zet `xInit := TRUE` op het
  scanlist-element om een schrijfwaarde eerst één keer uit de drive te lezen.
- De lijst loopt af: `PARAM.q_iList_Index` > `i_iList_NrOfParam` = klaar,
  `q_iList_ErrorIndex` <> 0 = fout op dat element.
- De methodes zonder naam (`..._Obsolete`) zijn de oude handtekening; gebruik ze niet in nieuwe code.

### Aanroep (actie `AxisCalls`, elke cyclus)

```iecst
//Hardware koppelen
G_afbAxes[Gc_iAxisX].i_pbyAxis := ADR(LXM32_AxisX);		//device uit de device tree
G_afbAxes[Gc_iAxisY].i_pbyAxis := ADR(LXM32_AxisY);
//Optioneel: positie/snelheid rechtstreeks uit de TPDO (I/O-mapping van het device)
G_afbAxes[Gc_iAxisX].i_pdiTxPDO_ActualPosition := ADR(G_diPdoPositionX);
G_afbAxes[Gc_iAxisX].i_pdiTxPDO_ActualVelocity := ADR(G_diPdoVelocityX);

FOR i := 1 TO Gc_iNrOfAxes DO
	G_afbAxes[i].i_stDiagnostics.pList      := ADR(G_aastAxisDiagnostics[i, 1]);
	G_afbAxes[i].i_stDiagnostics.uiListSize := Gc_iDiagListSize;

	G_afbAxes[i](
		i_pstCONFIG	:= ADR(CONFIG[i]),
		i_pstCMD	:= ADR(CMD[i]),
		i_pstSTAT	:= ADR(STAT[i]),
		i_pstERR	:= ADR(ERR[i]),
		i_pstPARAM	:= ADR(PARAM[i]));
END_FOR
```

- Zonder `i_pbyAxis` staat de FB in 'Waiting for axis pointer assignment'.
- `i_pstERR` en `i_pstPARAM` mogen 0 blijven; de andere drie zijn verplicht.
- In plaats van een eigen lijst per as kan `i_stDiagnostics` ook de gemeenschappelijke
  `ST_Diagnostics` van het project krijgen.

### `Update()` (optioneel)

```iecst
//PRG_Slow (tragere taak)
IF (G_xInitDone) THEN
	FOR i := 1 TO Gc_iNrOfAxes DO
		G_afbAxes[i].Update();
	END_FOR
END_IF
```

`Update()` zet fouttekst om en voert backup/restore van drive-parameters uit
(`PARAM.i_xBackupParameters` / `i_xRestoreParameters`). Roep je het niet op, dan doet de FB
het zelf om de seconde vanuit de hoofdtaak. Bij meerdere assen is een tragere taak aan te
raden; de gebruiker beslist.

## Bij het opstarten

- Zolang de veldbus niet klaar is, staat `STAT.xDriveReady` op FALSE. Wacht daarop voor je
  `xEnable` geeft.
- Na een herstelde communicatie zet de FB zelf `CMD.xResetErrors`.
