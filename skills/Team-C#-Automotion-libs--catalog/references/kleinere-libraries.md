# Kleinere libraries

WinTouch, Som2ViewerLib, ExportFileLibrary, AUT_CS_ReleaseNotesLibrary en AUT_SomachineDeveloperLib.

## WinTouch

Dunne wrapper om de Windows touch-API: `GestureListener` met `PanEventArgs`,
`ZoomEventArgs`, `RotateEventArgs`, `TwoFingerTapEventArgs`, `PressAndTapEventArgs`.
`UnmanagedLibrary` laadt de native kant. Wordt gebruikt om in het tekenvenster te
kunnen pannen en zoomen.

---

## Som2ViewerLib

`ObjectPropertyGrid` — een raster dat een willekeurig object uitklapt en zijn
eigenschappen live toont. Dit is wat de *Object viewer* in het instellingenscherm
gebruikt om `G_stMachine`, de foutlijst en de PD3-structs te inspecteren. Onmisbaar bij
foutzoeken op een draaiende machine.

---

## ExportFileLibrary

Het **tussenbestand** tussen een PC-programma en `GenerateGCode`. Klassen per
commandosoort: `Move_Data`, `Move2_Data`, `Move3_Data`, `Move8_Data`, `Line_Data`,
`Arc_Data`, `SetMode_Data`, `Mode_Data`, `Wait_Data`, `UserCode_Data`, met
`Base_Data` als basis en `ET_CommandCode`, `ET_Axes`, `ET_Plane`.

`ExportFileFunctions.Resolution` bepaalt het aantal decimalen; die wordt in de `Main()`
van een machineprogramma gezet (bij de CU-machines op 7).

---

## AUT_CS_ReleaseNotesLibrary

`ReleaseNotes`, `ReleaseNotesItem`, `ReleaseNotesForm`, `VersionXml` en de interface
`IReleaseNotes` — een scherm dat de release notes van het programma toont.

> Let op: een machineprogramma kan óók een eigen `ReleaseNotes.cs` hebben. Bij de
> CU-machines is die **dood** (staat nog op "1.0.0.0 First release"); daar is de
> git-commit-boodschap de release-notitie.

---

## AUT_SomachineDeveloperLib

**Geen machinelibrary.** Dit is ontwikkeltooling rond Machine Expert:
`Automotion.ProjectMerger` (projecten samenvoegen, wijzigingen doorduwen en
verwijderen), `Automotion.SomDeveloperLib` en `Automotion.LibraryToolbox` (libraries
vergelijken). Hoort bij de ProjectReplicator-familie, niet bij een PC-programma van een
machine.
