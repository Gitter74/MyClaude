---
name: win11-25h2-firstboot-rollback
description: "This machine repeatedly fails the Win11 25H2 feature update with 0xC1900101, hanging during FirstBoot"
metadata: 
  node_type: memory
  type: project
  originSessionId: ac159636-3239-4bd9-8bfd-0f2884f6f94a
---

Bart's machine (currently Win10/11 Pro 23H2, build 22631.6199; Samsung 970 EVO NVMe) repeatedly fails the **Windows 11 25H2** feature update with **0xC1900101**.

Root cause (from `C:\$WINDOWS.~BT\Sources\Rollback\` logs, attempt ending 2026-06-10 07:28): down-level install completes cleanly, but the new build **hangs during FirstBoot** (`CurrentPhase=FirstBoot,End`, op 23) with **no bugcheck/crash dump** → Setup hits "Maximum recovery attempts reached" and rolls back. This signature = a third-party driver/service stalling first boot.

Suspects on this box:
- **`ST2220L.inf`** (Media class) — the only non-MS boot driver, injected via WU **Dynamic Update** (`$WINDOWS.~BT\Drivers\DU\...`). Prime suspect.
- **"Advanced Monitoring Agent"** (RMM agent) installed — filter drivers/services that stall feature updates.
- SQL Server Express (MSSQL$SQLEXPRESS) present; its `NetUserGetLocalGroups 0x8AD` log errors are benign noise, not the cause.

**How to apply / next steps:** retry with `setup.exe /DynamicUpdate Disable` (avoid re-injecting ST2220L); temporarily uninstall/stop the RMM agent + 3rd-party AV; stop SQL services; disconnect non-essential USB/Media devices. Run **SetupDiag** against the Rollback folder for the authoritative culprit. Disk space is NOT the issue (224 GB free on C:).
