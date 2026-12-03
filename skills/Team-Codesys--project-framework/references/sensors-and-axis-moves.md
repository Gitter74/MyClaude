# Sensors and axis moves

Base code `MainMachine_Base;TOOLS;Sensor;FB_Sensor`.
- **`FB_Sensor` settings** (`ST_SensorSettings`, per sensor in the unit's settings:
  `GVL_Settings.G_stSettings.st<Unit>.st<Sub>.stSensorSettings_<name>`): `tOnDelay`, `tOffDelay`, `tCheckTime` (DWORD, ms),
  `xLoggingActive`, `xVirtual`. **We normally don't filter: all 0 → `Q` = the raw input** and
  `Q_CheckTimeFinished` is TRUE immediately. So a code check that reads `Q` once reacts to a single flicker; the timing
  of *when* the code reads the sensor is what matters (see the move-done idiom below).
- **`xLoggingActive` = TRUE** makes the sensor log every edge via the module's `fbDiag`: `<name> changed False -> True` /
  `True -> False` under the module header. A setting, no code change → the way to get sensor timing into DiagViewer next
  to the step/breakpoint lines. Switch it off afterwards (high volume on busy sensors) and don't let a
  settings/recipe save make it permanent.
- **"Axis arrived" idiom:** `st<Axis>.CMD.xStartAbs = FALSE AND st<Axis>.STAT.xAbsmoveReady` (or `STAT.xInPosition`), used by
  e.g. startup checks and cycle code. A **position window** (`ABS(STAT.lrPosition - target) < 0.1`) is already TRUE
  while the move is only commanded (still at the start point) or still settling — a sensor check gated only by a window
  can read the sensor at the wrong moment (seen: a window-only check plus a misaligned sensor made a robot open its gripper
  above a tray and drop good products).
- **Retry branches that open a gripper** assume the gripper is empty; they don't look at the gripper's close sensor.
