# HMI custom pages

```iecst
uiLineNr:=uiLineNr+1;
G_astSetupCustomPage[uiHMInr].astLine[uiLineNr].etType:=ET_ParType.Button_Line;
G_astSetupCustomPage[uiHMInr].astLine[uiLineNr].sTxt:='<label>';
G_astSetupCustomPage[uiHMInr].astLine[uiLineNr].pVar:=ADR(<BOOL>);
G_astSetupCustomPage[uiHMInr].astLine[uiLineNr].sButtonTxt:='<button>';
```

`ET_ParType.Bool_Line` for a toggle. Helpers in `MainMachine;TOOLS;HMI` (`FC_AddCustomPageMotor`,
`…Robot`, `…Cylinder`, `…Sensor`, `…ATV`). Example page: `Pag_MaintenanceSettings`.

A module's settings pages are methods `Pag_Settings_*` under `FB_EQ_<unit>;HMI;Settings` (pages via
`stLayout.iMaxIndex` / `CASE stLayout.iActiveIndex`). A number setting, editable from maintenance level:

```iecst
	uiLineNr:=uiLineNr+1;
iq_astSetupCustomPage[uiHMInr].astLine[uiLineNr].etType:=ET_ParType.Uint_Line;
iq_astSetupCustomPage[uiHMInr].astLine[uiLineNr].sTxt:='Nr of ... till error';
iq_astSetupCustomPage[uiHMInr].astLine[uiLineNr].pVar:=ADR(iq_stSettings.uiNumberOf...TillError);
iq_astSetupCustomPage[uiHMInr].astLine[uiLineNr].xEditable:=iq_astSetupCustomPage[uiHMInr].wUserLevel>=ET_PasswordLevel.MAINTENANCE;
```
Check that the page still has room: after `END_CASE` the page usually sets `uiLineNr` to the second
column for position display.
