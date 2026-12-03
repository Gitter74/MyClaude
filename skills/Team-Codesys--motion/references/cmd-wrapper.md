# CMD-wrapper `FB_AXIS_CMD_TPL` (optioneel)

Een projecteigen FB, **niet** uit een lib. Gebruik hem alleen als de gebruiker erom vraagt;
standaard werk je met de gewone `CMD`-struct. Hij bestaat voor Sercos-assen (TPL-structs).

## Wat hij doet

- `CMD[i]` is een instantie van `FB_AXIS_CMD_TPL`; de echte commandostruct heet `_CMD[i]`.
- Een commando geef je met een methode (`CMD[i].StartAbs(...)`, `CMD[i].SetVelocity(...)`).
  Elke methode zet het veld in `_CMD[i]` en schrijft een regel in de diagnostiek van de as,
  met tijdstip, waarde en de aanroeper (`__POUNAME()`, `__POSITION()`). Zo zie je achteraf
  wie welk commando gaf.
- Een commandomethode doet niets als het bit al hoog staat. Een setter doet niets als de
  waarde (binnen 0.01) niet verandert. Er wordt dus enkel gelogd wat echt wijzigt.
- **Of een commando nog hoog staat, lees je in `_CMD[i]`** (bv. `_CMD[i].xStartAbs`). Het
  principe blijft hetzelfde: bit valt = opgepakt, daarna `STAT` lezen.
- `q_sCommandNotAccepted` bevat de reden die je meegaf aan `SetAcceptCommands` /
  `SetAllowToMove` met FALSE. `q_asDiag` bevat de laatste 50 regels; `i_xClearDiag` wist ze.

## Declaraties en koppeling

```iecst
//GVL
CMD		: ARRAY[1..Gc_iNrOfAxes] OF FB_AXIS_CMD_TPL;			//wrapper
_CMD	: ARRAY[1..Gc_iNrOfAxes] OF ST_AXIS_CMD_TPL_LXM32S;		//echte struct

//Elke cyclus, vóór de as-FB (bv. in de actie met de as-aanroepen)
FOR i := 1 TO Gc_iNrOfAxes DO
	CMD[i](i_refStConfig := CONFIG[i], i_refStCmd := _CMD[i], i_stDiagnostics := G_stDiagnostics);
END_FOR

//De as-FB krijgt de struct, niet de wrapper
G_afbAxes[i](i_pstCMD := ADR(_CMD[i]), ...);
```

## Gebruik in een sequentie

```iecst
10:	CMD[Gc_iAxisX].SetTargetPosition(100, __POUNAME(), __POSITION());
	CMD[Gc_iAxisX].SetVelocity(50, __POUNAME(), __POSITION());
	CMD[Gc_iAxisX].SetAcceleration(500, __POUNAME(), __POSITION());
	CMD[Gc_iAxisX].SetDeceleration(500, __POUNAME(), __POSITION());
	CMD[Gc_iAxisX].StartAbs(__POUNAME(), __POSITION());
	uiStepNr := 20;

20:	IF (_CMD[Gc_iAxisX].xStartAbs = FALSE) AND (STAT[Gc_iAxisX].xAbsmoveReady) THEN
		uiStepNr := 30;
	END_IF
```

Let op de namen:

- `SetTargetPosition(x)` = doelpositie (`lrPosition`) voor `StartAbs` / `StartRel`.
- `SetPosition(x)` = **positie zetten** (`lrSetPosition` + `xSetPos := TRUE`), zoals bij homing.
  Niet gebruiken als doelpositie.
- `WriteAxisEncoder` zet `xWriteAxisEncoder`; de positie komt uit `lrSetPosition`.

## Methodes

| Methode | Zet in `_CMD` |
|---|---|
| `Enable`, `Disable`, `ResetErrors`, `Stop`, `EmcyStop`, `StartHome`, `StartAbs`, `StartRel`, `StartCAMWS`, `ReleaseBrake`, `WriteAxisEncoder` | het commandobit |
| `StartVel(i_etDirection)` | `etStartVel` |
| `SetPosition(i_lrValue)` | `lrSetPosition` + `xSetPos` |
| `SetTargetPosition`, `SetVelocity`, `SetAcceleration`, `SetDeceleration`, `SetJerk` | het parameterveld |
| `SetCamTableNr(i_byValue)` | `byCamTableNr` |
| `SetAcceptCommands(i_xValue, ..., i_sComment)`, `SetAllowToMove(i_xValue, ..., i_sComment)` | `i_xAcceptCmds` / `i_xAllowToMove` |

Alle methodes hebben ook `i_sPOUName : STRING(39)` en `i_sPosition : STRING(39)`; geef
`__POUNAME()` en `__POSITION()` mee. Properties (alleen lezen) geven de velden van `_CMD` terug:
`xEnable`, `xDisable`, `xResetErrors`, `xStop`, `xStartHome`, `xStartAbs`, `xStartRel`,
`xStartCamWS`, `xSetPos`, `xBrakeRelease`, `lrPosition`, `lrVelocity`, `lrAcceleration`,
`lrDeceleration`, `i_xAcceptCmds`, `i_xAllowToMove`.

## Aanmaken

Maak de FB met de MCP ([[Team-Codesys--mcp]]): de FB, dan elke methode en property (de
properties hebben enkel een `Get`). `AddToDiag` is `PRIVATE` met `{attribute 'hide'}`. De code
gebruikt `FB_Diagnostics`, `FB_StringManipulation`, `FC_GetRTC_Error`, `FC_MemorySet`,
`FC_MemoryMove` en `str()`: compileer achteraf en kijk of die in het project beschikbaar zijn.

## Volledige code

```iecst
FUNCTION_BLOCK FB_AXIS_CMD_TPL

VAR_INPUT
	i_refStConfig 	: REFERENCE TO ST_AXIS_CONFIG_TPL;
	i_refStCmd 		: REFERENCE TO ST_AXIS_CMD_TPL;
	i_stDiagnostics : ST_Diagnostics;
END_VAR

VAR_INPUT
	i_xClearDiag	: BOOL;
END_VAR

VAR_OUTPUT
	q_asDiag				: ARRAY[1..50] OF DIAGSTRING;
	q_sCommandNotAccepted	: ERRORSTRING;
END_VAR

VAR
	fbDiag 			: FB_Diagnostics;
	fbStringManip	: FB_StringManipulation;
END_VAR
//===== BODY
IF (i_xClearDiag=TRUE) THEN
	FC_MemorySet(ADR(q_asDiag),0,SIZEOF(q_asDiag));
	i_xClearDiag:=FALSE;
END_IF
//===== METHOD StartHome
METHOD StartHome
VAR_INPUT
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR


IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (i_refStCmd.xStartHome) THEN RETURN;END_IF;

i_refStCmd.xStartHome:=TRUE;
AddToDiag('Start home','',i_sPOUName,i_sPosition);
//===== METHOD AddToDiag
{attribute 'hide'}
METHOD private AddToDiag
VAR_INPUT
	i_sMsg 					: STRING;
	i_sValue				: STRING;
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()	
END_VAR

VAR
	sDiag					: DIAGSTRING;
	sTimeStamp				: string(39);
END_VAR
IF (i_sMsg='') THEN RETURN;END_IF;
IF (NOT __ISVALIDREF(i_refStConfig)) THEN RETURN;END_IF;

fbDiag(i_sName:=i_refStConfig.stInit.sAxisName,i_stDiagnostics:=i_stDiagnostics);

FC_GetRTC_Error(q_sRTC=>sTimeStamp);
IF (i_sValue='') THEN
	sDiag:=fbStringManip.Merge8(sTimeStamp,': ',i_sMsg,' (',i_sPOUName,' - ',i_sPosition,')');
ELSE
	
	sDiag:=fbStringManip.Merge5(sTimeStamp,': ',i_sMsg,'=',i_sValue);
	sDiag:=fbStringManip.Merge6(sDiag,' (',i_sPOUName,' - ',i_sPosition,')');
END_IF

fbDiag.AddToList(sDiag);

FC_MemoryMove(ADR(q_asDiag[2]),ADR(q_asDiag[1]),SIZEOF(q_asDiag)-SIZEOF(q_asDiag[1]));
q_asDiag[1]:=sDiag;

//===== METHOD SetAcceptCommands
METHOD SetAcceptCommands
VAR_INPUT
	i_xValue				: BOOL;
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
	i_sComment				: ERRORSTRING:='';				//Extra info why (optional)
END_VAR


IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (i_refStCmd.i_xAcceptCmds=i_xValue) THEN RETURN;END_IF;

i_refStCmd.i_xAcceptCmds:=i_xValue;
AddToDiag('AcceptCommands',fbStringManip.Merge3(BOOL_TO_STRING(i_xValue),'  ',i_sComment) ,i_sPOUName,i_sPosition);

IF (i_xValue=FALSE) THEN
	q_sCommandNotAccepted:=i_sComment;
ELSE
	q_sCommandNotAccepted:='';
END_IF
//===== METHOD SetTargetPosition
METHOD SetTargetPosition
VAR_INPUT
	i_lrValue				: LREAL;
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR


IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (ABS(i_refStCmd.lrPosition-i_lrValue)<0.01) THEN RETURN;END_IF;

i_refStCmd.lrPosition:=i_lrValue;
AddToDiag('Position',str(i_lrValue,3),i_sPOUName,i_sPosition);
//===== METHOD SetDeceleration
METHOD SetDeceleration : BOOL
VAR_INPUT
	i_lrValue				: LREAL;
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR


IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (ABS(i_refStCmd.lrDeceleration-i_lrValue)<0.01) THEN RETURN;END_IF;

i_refStCmd.lrDeceleration:=i_lrValue;
AddToDiag('Deceleration',str(i_lrValue,3),i_sPOUName,i_sPosition);
//===== METHOD StartCAMWS
METHOD StartCAMWS
VAR_INPUT
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR

IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (i_refStCmd.xStartCAMWS) THEN RETURN;END_IF;

i_refStCmd.xStartCAMWS:=TRUE;
AddToDiag('StartCAMWS','',i_sPOUName,i_sPosition);

//===== METHOD Stop
METHOD Stop
VAR_INPUT
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR

IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (i_refStCmd.xStop) THEN RETURN;END_IF;

i_refStCmd.xStop:=TRUE;
AddToDiag('Stop','',i_sPOUName,i_sPosition);
//===== METHOD SetJerk
METHOD SetJerk
VAR_INPUT
	i_lrValue				: LREAL;
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR


IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (ABS(i_refStCmd.lrJerk-i_lrValue)<0.01) THEN RETURN;END_IF;

i_refStCmd.lrJerk:=i_lrValue;
AddToDiag('Jerk',str(i_lrValue,3),i_sPOUName,i_sPosition);
//===== METHOD SetVelocity
METHOD SetVelocity
VAR_INPUT
	i_lrValue				: LREAL;
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR


IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (ABS(i_refStCmd.lrVelocity-i_lrValue)<0.01) THEN RETURN;END_IF;

i_refStCmd.lrVelocity:=i_lrValue;
AddToDiag('Velocity',str(i_lrValue,3),i_sPOUName,i_sPosition);
//===== METHOD WriteAxisEncoder
METHOD WriteAxisEncoder : BOOL
VAR_INPUT
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR


IF (NOT __ISVALIDREF(i_refStCmd)) OR (NOT __ISVALIDREF(i_refStConfig)) THEN RETURN;END_IF;
IF (i_refStCmd.xWriteAxisEncoder) THEN RETURN;END_IF;

i_refStCmd.xWriteAxisEncoder:=TRUE;
AddToDiag('WriteAxisEncoder',str(i_refStConfig.stHoming.lrHomePosition,3),i_sPOUName,i_sPosition);


//===== METHOD SetPosition
METHOD SetPosition : BOOL
VAR_INPUT
	i_lrValue				: LREAL;
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR


IF (not __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (i_refStCmd.xSetPos=TRUE) THEN RETURN;END_IF;

i_refStCmd.lrSetPosition:=i_lrValue;
i_refStCmd.xSetPos:=TRUE;
AddToDiag('SetPosition',str(i_refStCmd.lrSetPosition,3),i_sPOUName,i_sPosition);

//===== METHOD SetAcceleration
METHOD SetAcceleration
VAR_INPUT
	i_lrValue				: LREAL;
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR


IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (ABS(i_refStCmd.lrAcceleration-i_lrValue)<0.01) THEN RETURN;END_IF;

i_refStCmd.lrAcceleration:=i_lrValue;
AddToDiag('Acceleration',str(i_lrValue,3),i_sPOUName,i_sPosition);
//===== METHOD SetAllowToMove
METHOD SetAllowToMove
VAR_INPUT
	i_xValue				: BOOL;
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
	i_sComment				: ERRORSTRING:='';				//Extra info why (optional)
END_VAR


IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (i_refStCmd.i_xAllowToMove=i_xValue) THEN RETURN;END_IF;

i_refStCmd.i_xAllowToMove:=i_xValue;
AddToDiag('AllowToMove',fbStringManip.Merge3(BOOL_TO_STRING(i_xValue),'  ',i_sComment) ,i_sPOUName,i_sPosition);

IF (i_xValue=FALSE) THEN
	q_sCommandNotAccepted:=i_sComment;
ELSE
	q_sCommandNotAccepted:='';
END_IF
//===== METHOD StartVel
METHOD StartVel
VAR_INPUT
	i_etDirection 			: ET_AXIS_MOVEDIRECTION_TPL;
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR

VAR
	sValue : STRING(20);
END_VAR
IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (i_refStCmd.etStartVel=i_etDirection) THEN RETURN;END_IF;

i_refStCmd.etStartVel:=i_etDirection;

IF (i_etDirection=ET_AXIS_MOVEDIRECTION_TPL.Standstill) THEN sValue:='Standstill';
ELSIF (i_etDirection=ET_AXIS_MOVEDIRECTION_TPL.Move_Positive) THEN sValue:='Positive';
ELSIF (i_etDirection=ET_AXIS_MOVEDIRECTION_TPL.Move_Negative) THEN sValue:='Negative';
END_IF;

sValue:=fbStringManip.Merge8(sValue,' (v=',str(i_refStCmd.lrVelocity,1),' a=',str(i_refStCmd.lrAcceleration,1),' d=',str(i_refStCmd.lrDeceleration,1),')');

AddToDiag('StartVel',sValue,i_sPOUName,i_sPosition);
//===== METHOD ReleaseBrake
METHOD ReleaseBrake
VAR_INPUT
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR

IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (i_refStCmd.xBrakeRelease=TRUE) THEN RETURN;END_IF;

i_refStCmd.xBrakeRelease:=TRUE;
AddToDiag('BrakeRelease','',i_sPOUName,i_sPosition);
//===== METHOD EmcyStop
METHOD EmcyStop
VAR_INPUT
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR

IF (not __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (i_refStCmd.xEMCYStop=TRUE) THEN RETURN;END_IF;

i_refStCmd.xEMCYStop:=TRUE;
AddToDiag('EMCYStop','',i_sPOUName,i_sPosition);
//===== METHOD StartAbs
METHOD StartAbs
VAR_INPUT
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR

VAR
	sValue					: STRING;
END_VAR
IF (not __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (i_refStCmd.xStartAbs) THEN RETURN;END_IF;

i_refStCmd.xStartAbs:=TRUE;

sValue:=fbStringManip.Merge9('(p=',str(i_refStCmd.lrPosition,3),' v=',str(i_refStCmd.lrVelocity,1),' a=',str(i_refStCmd.lrAcceleration,1),' d=',str(i_refStCmd.lrDeceleration,1),')');

AddToDiag('Start absolute',sValue,i_sPOUName,i_sPosition);
//===== METHOD ResetErrors
METHOD ResetErrors
VAR_INPUT
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR


IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (i_refStCmd.xResetErrors=TRUE) THEN RETURN;END_IF;

i_refStCmd.xResetErrors:=TRUE;
AddToDiag('ResetErrors','',i_sPOUName,i_sPosition);
//===== METHOD Enable
METHOD Enable
VAR_INPUT
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR

IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (i_refStCmd.xEnable=TRUE) THEN RETURN;END_IF;

i_refStCmd.xEnable:=TRUE;
AddToDiag('Enable','',i_sPOUName,i_sPosition);
//===== METHOD Disable
METHOD Disable
VAR_INPUT
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR

IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (i_refStCmd.xDisable=TRUE) THEN RETURN;END_IF;

i_refStCmd.xDisable:=TRUE;
AddToDiag('Disable','',i_sPOUName,i_sPosition);

//===== METHOD StartRel
METHOD StartRel
VAR_INPUT
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR

VAR
	sValue					: STRING;
END_VAR
IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (i_refStCmd.xStartRel) THEN RETURN;END_IF;

i_refStCmd.xStartRel:=TRUE;

sValue:=fbStringManip.Merge9('(p=',str(i_refStCmd.lrPosition,3),' v=',str(i_refStCmd.lrVelocity,1),' a=',str(i_refStCmd.lrAcceleration,1),' d=',str(i_refStCmd.lrDeceleration,1),')');

AddToDiag('StartRel',sValue,i_sPOUName,i_sPosition);
//===== METHOD SetCamTableNr
METHOD SetCamTableNr

VAR_INPUT
	i_byValue				: BYTE;
	i_sPOUName				: STRING(39);					//Name of the calling Program, action or method
	i_sPosition				: STRING(39);                   //Position of add error via __POSITION()
END_VAR
IF (NOT __ISVALIDREF(i_refStCmd)) THEN RETURN;END_IF;
IF (i_refStCmd.byCamTableNr=i_byValue) THEN RETURN;END_IF;

i_refStCmd.byCamTableNr:=i_byValue;
AddToDiag('CamTableNr',byte_to_string(i_byValue),i_sPOUName,i_sPosition);
//===== PROPERTY xStartHome
PROPERTY xStartHome : bool

//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	xStartHome:=i_refStCmd.xStartHome;
END_IF;	
//===== PROPERTY lrVelocity
PROPERTY lrVelocity : LREAL


//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	lrVelocity:=i_refStCmd.lrVelocity;
END_IF;
//===== PROPERTY xStartAbs
PROPERTY xStartAbs : bool

//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	xStartAbs:=i_refStCmd.xStartAbs;
END_IF;	
//===== PROPERTY xStartCamWS
PROPERTY xStartCamWS : bool

//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	xStartCamWS:=i_refStCmd.xStartCAMWS;
END_IF;	
//===== PROPERTY xEnable
PROPERTY xEnable : bool

//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	xEnable:=i_refStCmd.xEnable;
END_IF;
//===== PROPERTY xDisable
PROPERTY xDisable : bool

//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	xDisable:=i_refStCmd.xdisable;
END_IF;	
//===== PROPERTY xStop
PROPERTY xStop : bool

//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	xStop:=i_refStCmd.xStop;
END_IF;	
//===== PROPERTY xBrakeRelease
PROPERTY xBrakeRelease : bool

//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	xBrakeRelease:=i_refStCmd.xBrakeRelease;
END_IF;	
//===== PROPERTY i_xAllowToMove
PROPERTY i_xAllowToMove : bool

//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	i_xAllowToMove:=i_refStCmd.i_xAllowToMove;
END_IF;
//===== PROPERTY lrDeceleration
PROPERTY lrDeceleration : LREAL


//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	lrDeceleration:=i_refStCmd.lrDeceleration;
END_IF;
//===== PROPERTY xSetPos
PROPERTY xSetPos : bool

//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	xSetPos:=i_refStCmd.xSetPos;
END_IF;	
//===== PROPERTY lrAcceleration
PROPERTY lrAcceleration : LREAL


//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	lrAcceleration:=i_refStCmd.lrAcceleration;
END_IF;
//===== PROPERTY xStartRel
PROPERTY xStartRel : bool

//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	xStartRel:=i_refStCmd.xStartRel;
END_IF;	
//===== PROPERTY i_xAcceptCmds
PROPERTY i_xAcceptCmds : bool

//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	i_xAcceptCmds:=i_refStCmd.i_xAcceptCmds;
END_IF;
//===== PROPERTY xResetErrors
PROPERTY xResetErrors : bool

//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	xResetErrors:=i_refStCmd.xResetErrors;
END_IF;	
//===== PROPERTY lrPosition
PROPERTY lrPosition : LREAL


//----- Get
VAR
END_VAR

IF (__ISVALIDREF(i_refStCmd)) THEN
	lrPosition:=i_refStCmd.lrPosition;
END_IF;
```
