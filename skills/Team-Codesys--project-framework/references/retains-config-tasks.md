# Retains, configuration, tasks and clocks

## Retains and configuration

- Retained data is written through the RAM mirror **`G_stRetains`**, never straight into
  **`G_stRetainsDirect`** (the `VAR_GLOBAL PERSISTENT RETAIN` in `Application;GVL;Retains;PersistentVars`).
  The framework copies mirror → persistent on a timer (`tSaveRetains` in `FB_MainMachine`; copying in
  `FB_MainMachine;TPL;Start_Action` and `Main_Actions;Output_Action`).
- New retain fields go **last in `ST_Retains`**. The persistent area keeps values by address; inserting
  above shifts every block behind it (carrier/product data, restore positions). A retain layout change
  is best deployed on an empty machine.
- **Retains and program changes:** a Reset cold/origin wipes them, and a download that changes the retain
  layout invalidates them. They **did survive** replacing the boot application via FTP (`.app` + `.crc`,
  restart) with an unchanged `ST_Retains` layout, and a full power cycle (verified online on a
  multi-PLC line). Don't assume either way for a layout change — read them back after the boot.
- Module configuration: `G_stConfiguration…` / `iq_stConfiguration`; recipe structs (`RCP_…`) must be
  updated by hand in each project when a persisted settings struct changes.
- **Module settings** (operator-editable parameters): `iq_stSettings` = the unit's part of
  `GVL_Settings.G_stSettings : ST_MachineSettings`. Not persistent memory: `PRG_FileHandling` saves it to a
  file through a recipe (e.g. `Rcp_MachSet`, which lists every field separately) when it changed, and
  loads it at startup. A new setting goes **last in the unit's own `ST_Settings_<unit>`** (user code);
  the framework picks such a field up and saves it — still check after the download
  that its value survives a restart. Limits follow `uiNumberOf…TillError : UINT`, **0 = no limit**; give it
  an initial value in the declaration.
- **`dwCheckWord` closes every recipe.** By convention each recipe definition (config, settings, …) has a
  `…dwCheckWord : DWORD` as its **last** variable: it checks that the recipe was loaded completely and correctly.
  When you add variables to a recipe definition, **insert them just before `dwCheckWord`**, never after it.
  Then test that a recipe file saved before the change still loads.

## Tasks, timing and clocks

- Besides the main task there is usually a slow task (`PRG_SLOW` / `PRG_Slow` on `TASK_31_SLOW` or
  `TASK_20_SLOW`, sometimes a `PRG_SSlow`). Names differ per project — check the task configuration.
- The `_active` actions (`Logic_active`, `HMI_active`) **do not run during init**. Anything a slow task
  needs must come from a global or an interface, not from an `_active` action.
- **Clocks are state-dependent.** Seen in an older template: `dtActiveTime` is never written (stays 1970);
  `PRG_RTC` is called from `FB_MainMachine;HMI;HMI_active`, so it is dead during init. Reliable: query the controller
  clock yourself (`__QUERYINTERFACE(SystemConfiguration.G_ifController, ifControllerTime)` →
  `ifControllerTime.RealtimeClock`).
