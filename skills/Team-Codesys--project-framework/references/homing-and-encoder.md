# Homing and the absolute encoder

Seen on an older PacDrive base template. Check the template version of the project before relying on
step numbers.
- **At boot a real axis takes its position from the absolute encoder**: base code `MOTOR_INIT;Init_<axis>`
  sets `stHome.i_etMode := RestorePosFromAxisEncoder`, `i_xEnableInitAbsReadPos := TRUE`. Robots:
  `ROBOT_INIT;Init_A/B/C` → `iq_ifHoming.RestorePosFromAxisEncoder(i_lrAbsEncOffset := alrAbsEncOffset[n], …)`.
- **A Home does NOT write the encoder.** In the library's axis FB: `CMD.xStartHome` → step 7000 with the
  configured mode (sensor / limit / touch probe…); `CMD.xWriteAxisEncoder` → same path, step 7005 switches
  to `PDL.ET_HomeMode.WriteAxisEncoder` with `stWritePos.i_lrHomePosition := CMD.lrSetPosition` — **that is
  the write**; `CMD.xSetPos` → step 6000, `SetPosAxisPosition` (RAM only). The manual page has separate
  `iq_xHome` and `iq_xWriteAxisEncoder` buttons; `HomeAll` / `xHomeAllAxes` only set `xStartHome`; nothing in
  base or user code writes the encoder automatically. So **Home without Write = home lost at the next PLC
  restart** (the axis comes back at the old encoder value). Robots write per axis via
  `iq_ifHoming.WritePos(i_lrHomePosition, i_lrAbsEncOffset := alrAbsEncOffset[axis])`.
- **Spotting it live:** on an axis where drive position and encoder share the scale (`DRV_x.Position =
  ±DRV_x.EncoderPosition`, mod the encoder range) a Home/SetPos without write shows as `Position` moving away
  from `EncoderPosition`. Compare with a moment the axis was known freshly restored (after a boot).
  Axes with another encoder scale can't be judged this way, and **robot drives not at all**: the library
  applies an offset/direction (e.g. a mirrored gantry axis where `Position + EncoderPosition` stays
  constant, before and after homing) — a large drive/encoder difference on a robot says nothing.
  Verified on the line: after a PLC restart, axes homed without a write jumped exactly to their encoder
  value; an axis written just before held exactly, also through a full power cycle.
- **A SetPos does not cross a SetMasterEncoder link.** A logical encoder coupled to a drive with
  `FC_SetMasterEncoder(i_stLEncId := LE_x…, i_stMasterId := DRV_x…)` follows the drive's *movement*
  (the drive moves +n, the LE moves +n), but a SetPos on either one leaves the other untouched: setting
  the drive to 0 does not move the LE, and setting the LE does not move the drive. So after a SetPos on
  the drive, drive position and LE position differ by a fixed offset. Code that compares one against
  targets meant for the other (in-position bits on the LE, absolute moves on the drive) is then
  working in two coordinate systems.
- **"Move done in a few ms" — first check whether it had to move at all.** When an in-position bit is
  computed from the LE (`ABS(LE_x.Position - target) < 0.1`) and a move is reported ready almost at once,
  the LE really was at the target at that moment. Before suspecting the motion code, check whether the
  axis was already physically there (read the LE before the command), and only then look for an LE that
  lost its reference (boot `SetPos` from `RefPosition`, homing, encoder write).
- **Robot torque homing:** `ST_ROBOT_HOMING` (the `CONFIG.astHoming[i]` of a robot) has **no torque field**.
  An axis set to `…MaxTorque` gives `ifHoming.Torque: MaxTorqueRange: Value > 0.0 - Given value: 0.0` and
  `Cmd impossible: Start`. *Hypothesis (not verified):* a robot homing start involves every selected
  axis (`raxAxisSelect`, all set in `Init_A/B/C`), so after one failed torque attempt the X/Z homings of that
  robot are refused too, until a restart re-runs the init. Supported on the line: changing
  `CONFIG.astHoming[Y].etHomingType` online did not help; after a PLC restart the X/Z homing of that robot
  worked at once.
- **Our libraries are installed as source** (`.library`, not compiled) under
  `C:\ProgramData\EcoStruxure Machine Expert\V<ME version>\User Managed Libraries\Automotion NV\<lib>\<version>\`. A `.library` is a zip; its code text sits in `__shared_data_storage_string_table__.auxiliary`
  (decode latin-1, split on control characters). The text is fragmented and deduplicated — a line you can't
  find may still exist; confirm in the IDE.
