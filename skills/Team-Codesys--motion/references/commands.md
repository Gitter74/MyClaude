# Commando's geven en opvolgen

Uit de broncode van `AUT_Motion_M2xx` / `AUT_Motion_PD` (`FB_AXIS`, identiek in beide) en
`AUT_Template_PD` (`FB_AUT_AXIS_TPL`). Controleer in de lib bij een nieuwere versie.

## Het principe

```
parameters in CMD zetten  ->  commandobit TRUE  ->  wachten tot bit FALSE  ->  STAT nakijken
```

- Het bit valt = de FB heeft het commando **opgepakt**: gestart, of geweigerd.
- Of het **gelukt** is, lees je in `STAT` (en `STAT.xError`), altijd met een timeout.
- Bij een paar commando's blijft het bit hoog tot het klaar is (zie de tabellen). De volgorde
  "bit valt, dan STAT lezen" klopt ook daar.

## Veldbus-assen (`FB_AXIS`: M2xx en PD)

Weigering: is `i_xAllowToMove` of `i_xAcceptCmds` FALSE, dan valt het bit en zet de FB een
fout (`STAT.xError`, `STAT.stError`: *NotAllowedToMove* of *CommandNotAccepted*). Een
bewegingscommando terwijl de as nog stopt, geeft *CannotExecuteCommandWhileStopping*.
Bewegingsparameters buiten de grenzen van `CONFIG.stMotion` geven een fout bij de start
(snelheid 0, positie buiten min/max, acc/dec buiten `lrMaxRamping`, ...).

| Commando (`CMD.`) | Parameters | Bit valt | Bevestiging in `STAT` |
|---|---|---|---|
| `xEnable` | - | meteen (opgepakt) | `xEnabled`; volgt de drive niet binnen 5 s, dan een fout |
| `xDisable` | - | meteen; zet ook de andere commandobits terug | `xEnabled` = FALSE |
| `xResetErrors` | - | als de reset klaar of mislukt is | `xError` = FALSE |
| `xStartAbs` | `lrPosition`, `lrVelocity`, `lrAcceleration`, `lrDeceleration` | meteen | `xAbsmoveReady` (FALSE bij de start, TRUE als klaar), `xInPosition` |
| `xStartRel` | `lrPosition` = afstand, rest idem | meteen | `xRelMoveReady` |
| `etStartVel` | `ET_Movedirection.Move_Positive` / `Move_Negative`, `lrVelocity`, `lrAcceleration` | terug naar `Move_None` | `xMoving`; stoppen met `xStop` |
| `xStartHome` | `CONFIG.stHoming.*` (`iType`, snelheden, `lrSetPosition`, ...) | meteen; beweegt de as nog: fout *StartHomingFailed_AxisMoving* | `xHoming` tijdens, daarna `xHomed` |
| `xSetPos` | `CONFIG.stHoming.lrSetPosition` | als het gestart is (as moet stilstaan, anders na 10 pogingen een fout) | `xHomed` |
| `xResetHomed` | - | meteen | `xHomed` = FALSE |
| `xStop` | `lrDeceleration` | als de as gestopt is; zet de andere commandobits terug | `xMoving` = FALSE |
| `xEMCYStop` | `CONFIG.stMotion.lrEMCYRamp` | als de as gestopt is | nieuwe commando's geblokkeerd gedurende `CONFIG.stMotion.timEMCYBlockTime` |
| `xStartGear` / `xStopGear` | `CONFIG.stGear` | start: meteen; stop: als klaar | `xInGear` |
| `xWriteEncoder` | `CONFIG.stAbsEncoder.lrSetEncoderPosition` | als klaar | `xWriteEncoderOk` |

Stopgedrag per drive (uit `PRG_Notes` van de lib): bij een LXM32 remt `xStop` met
`CMD.lrDeceleration` en `xEMCYStop` met `CONFIG.stMotion.lrEMCYRamp`. Bij ILX en SD328 wijkt
dat af. Kijk in `PRG_Notes` voor die drives.

## Sercos-assen (`FB_AUT_AXIS_TPL`, `AUT_Template_PD`)

Weigering: is `i_xAcceptCmds` of `i_xAllowToMove` FALSE, dan worden **alle** commandobits
teruggezet, staat `STAT.xCmdRejected` één cyclus hoog en zet de FB een melding in `q_sStatus`.
`xEnable` en `xResetErrors` worden wel uitgevoerd. `xDisable`, `xStop` en `xEMCYStop` krijgen
altijd voorrang en onderbreken een lopend commando. Een start van absolute, relatieve of
homing-beweging zonder enabled drive geeft de fout *CannotStart_AxisNotEnabled*.

| Commando (`CMD.`) | Parameters | Bit valt | Bevestiging in `STAT` |
|---|---|---|---|
| `xEnable` | - | als de drive enabled is (staat `xError` hoog: fout, bit valt) | `xEnabled` |
| `xDisable` | - | als de drive disabled is | `xEnabled` = FALSE |
| `xResetErrors` | - | als de reset klaar is | `xError` = FALSE |
| `xStartAbs` | `lrPosition`, `lrVelocity`, `lrAcceleration`, `lrDeceleration`, `lrJerk` | als de beweging gestart is | `xAbsmoveReady` (TRUE in positie), `xInPosition` |
| `xStartRel` | `lrPosition` = afstand, rest idem | als de beweging gestart is | `xRelMoveReady` |
| `etStartVel` | `ET_AXIS_MOVEDIRECTION_TPL.Move_Positive` / `Move_Negative`, `lrVelocity`, ... | als de beweging gestart is | `xMoving` |
| `xStartHome` | homing-instellingen in `G_astAxisModuleItf[i].stHome` | als de homing klaar is | `xHomed` |
| `xSetPos` | `CMD.lrSetPosition` | als het klaar is | `xHomed` |
| `xWriteAxisEncoder` | `CMD.lrSetPosition` | als het klaar is | - |
| `xStop` | `lrDeceleration` (`lrJerk`) | als de as stilstaat | `xMoving` = FALSE |
| `xEMCYStop` | `CONFIG.stMotion.lrEMCYRamp`, `lrEMCYJerk` | als de as stilstaat | `xMoving` = FALSE |
| `xBrakeRelease` | - | als het klaar is | `xBrakeReleased` |
| `xStartCAMCS` / `xStartCAMWS`, `xNewCam`, `xInstantNewCam` | `byCamTableNr` | bij de start | `xCamActive` |

Verschil met veldbus: bij `xSetPos` staat de positie in `CMD.lrSetPosition`, niet in `CONFIG`.

## Voorbeeld: enable en positioneren (veldbus)

```iecst
CASE uiStepNr OF
	0:	//Wachten op start
		IF (xStart) THEN
			xStart := FALSE;
			uiStepNr := 10;
		END_IF

	10:	//Enable geven
		IF (STAT[Gc_iAxisX].xDriveReady) THEN
			CMD[Gc_iAxisX].xEnable := TRUE;
			tonTimeOut(IN := FALSE);
			uiStepNr := 20;
		END_IF

	20:	//Wachten tot het commando opgepakt is, dan STAT nakijken
		tonTimeOut(IN := TRUE, PT := T#5S);
		IF (CMD[Gc_iAxisX].xEnable = FALSE) AND (STAT[Gc_iAxisX].xEnabled) THEN
			uiStepNr := 30;
		ELSIF (STAT[Gc_iAxisX].xError) OR (tonTimeOut.Q) THEN
			uiStepNr := 9000;
		END_IF

	30:	//Absolute beweging starten
		CMD[Gc_iAxisX].lrPosition     := 100;
		CMD[Gc_iAxisX].lrVelocity     := 50;
		CMD[Gc_iAxisX].lrAcceleration := 500;
		CMD[Gc_iAxisX].lrDeceleration := 500;
		CMD[Gc_iAxisX].xStartAbs      := TRUE;
		tonTimeOut(IN := FALSE);
		uiStepNr := 40;

	40:	//Bit gevallen = opgepakt; xAbsmoveReady = aangekomen
		tonTimeOut(IN := TRUE, PT := T#20S);
		IF (CMD[Gc_iAxisX].xStartAbs = FALSE) AND (STAT[Gc_iAxisX].xAbsmoveReady) THEN
			uiStepNr := 50;
		ELSIF (STAT[Gc_iAxisX].xError) OR (tonTimeOut.Q) THEN
			uiStepNr := 9000;
		END_IF

	9000:	//Fout: stoppen
		CMD[Gc_iAxisX].xStop := TRUE;
		uiStepNr := 9010;
END_CASE
```

Bij een Sercos-as verloopt het hetzelfde. Wil je daar ook weigeringen opvangen, zet dan een
R_TRIG op `STAT[i].xCmdRejected` in de taak van de as-FB.

## Parameter lezen of schrijven via `PARAM`

```iecst
//Lezen starten (enkel als er geen lees/schrijfopdracht loopt)
IF (PARAM[i].i_xRead = FALSE) AND (PARAM[i].i_xWrite = FALSE) THEN
	PARAM[i].iq_stData.sName      := 'MotorTemp';
	PARAM[i].iq_stData.uiIndex    := 16#301C;		//CAN: index; Sercos: P-0-index
	PARAM[i].iq_stData.bySubIndex := 16#11;
	PARAM[i].iq_stData.byLength   := 2;
	PARAM[i].i_xRead              := TRUE;
END_IF

//Opvolgen
IF (PARAM[i].i_xRead = FALSE) AND (PARAM[i].q_xDone) THEN
	diValue := PARAM[i].iq_stData.diValue;
ELSIF (PARAM[i].q_xError) OR (tonTimeOut.Q) THEN
	//fout
END_IF
```

- De FB zet `i_xRead` / `i_xWrite` terug als de opdracht **klaar** is. Kijk naast `i_xRead` ook
  naar `q_xError`, en gebruik een timeout.
- Herhaald lezen of schrijven (temperaturen, stroomgrenzen, ...) doe je met de scanlist, niet
  met losse opdrachten: zie [fieldbus-axes.md](fieldbus-axes.md).
