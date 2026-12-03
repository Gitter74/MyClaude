# ME_Lib Project Memory

## FB_AXIS_LXM Interface (AUT_Motion library)
- FB_AXIS_LXM EXTENDS FB_AXIS — parameters are inherited from FB_AXIS
- Parameters are **POINTER TO** (VAR_INPUT), NOT VAR_IN_OUT
- Correct parameter names:
  - `i_pstCONFIG : POINTER TO ST_AXIS_CONFIG`
  - `i_pstCMD : POINTER TO ST_AXIS_CMD`
  - `i_pstSTAT : POINTER TO ST_AXIS_STATUS`
  - `i_pstERR : POINTER TO ST_ERRORS`
  - `i_pstPARAM : POINTER TO ST_PARAMETER` (optional)
  - `i_pbyAxis : POINTER TO BYTE` (axis reference, mandatory)
  - `i_stDiagnostics : ST_DIAGNOSTICS`
- FB_AXIS_LXM additional inputs:
  - `i_pdiTxPDO_ActualPosition : POINTER TO DINT`
  - `i_pdiTxPDO_ActualVelocity : POINTER TO DINT`
- Must use `ADR()` when calling: `fbAxis(i_pstCONFIG := ADR(stConfig), ...)`
- Source: `Motion\SOMProject\AUT_Motion\Internal\Base\FB_AXIS.POU.ST.txt`

## ST_AXIS_CMD Key Fields
- `lrPosition : LREAL` — target position
- `xStartAbs : BOOL` — trigger absolute move
- `xStartRel : BOOL` — trigger relative move
- `lrVelocity : LREAL`, `lrAcceleration : LREAL`, `lrDeceleration : LREAL`
- `xEnable : BOOL`, `xDisable : BOOL`, `xResetErrors : BOOL`
- `xStop : BOOL`, `xEMCYStop : BOOL`, `xStartHome : BOOL`

## ST_AXIS_STATUS Key Fields
- `lrPosition : LREAL` — actual position
- `lrVelocity : LREAL` — actual velocity
- `xMoving : BOOL` — axis is moving (standstill = NOT xMoving)
- `xEnabled : BOOL`, `xHomed : BOOL`, `xInPosition : BOOL`
- `xDriveReady : BOOL`, `xError : BOOL`
- `xAbsmoveReady : BOOL`, `xRelMoveReady : BOOL`

## MCP CreateCode Notes
- For GVL: pass full declaration in `Variables` field (including `VAR_GLOBAL`/`END_VAR`)
- For Programs: pass declaration in `Variables` field, implementation in `Code` field
- The `---` separator between Variables and Code does NOT work
- Variables field must include `PROGRAM PrgName\nVAR\n...\nEND_VAR`

## Library Location
- AUT_Motion library: `G:\AI\ME_Lib\Motion\AUT_Motion_PD_V6.0.1.1_ME22.260202155858741.library`
- Library source code: `G:\AI\ME_Lib\Motion\SOMProject\`

## Project Structure
- Project file: `G:\AI\ME_Lib\ME\EmptyProject.project`
- Application path: `EmptyProject;LMC_PacDrive;Application`
- Skill files: `G:\AI\ME_Lib\.claude\skills\motion\`
- fb-axis-lxm.md skill at project root (has INCORRECT io_ prefix — actual is i_pst with POINTER TO)
