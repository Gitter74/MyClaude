# First event vs consequences — codes and the electrical drawing

Look at the **minutes before** the moment the user reports — the alarm they noticed is often from the recovery.
- In the controller log, the first non-routine line before the burst is the candidate cause.
- In DiagViewer: `header:alarm OR header:mainmachine OR header:msg*` over a wide window, group by minute → the bursts;
  then each burst unfiltered (minus `*traj*`) from ~10 s before.
- Everything in the same millisecond on **all** devices is a common cause (supply, network, safety chain).
- Recovery looks like: `HMI DIAGQUIT` / `8001 Error Quit`, Sercos phases CP1→CP4, MS6 reset steps, and alarms from
  **enabling before the power is back** (`8135 DC bus voltage low` at every acknowledge). Those are consequences.

### Codes that point to a cause

| Code / text | Source | Means / typical reading |
|---|---|---|
| `8957 SERCOS bus topology changed` | controller log, `Sercos_Master` | the ring broke (cable, port, or a node losing power) — look for what precedes it. With no warning before it, a 24 VDC protection channel that tripped on part of the drives/couplers is a prime suspect (seen once); ask the technician to check them before the cabinet is reset |
| `8506 SERCOS Master comm. not possible` on **every** drive at once | controller log / ALARM | Sercos gone — network or the drives'/couplers' 24 V; **not** an E-stop (an E-stop gives STO, drives stay on Sercos) |
| `8999 TM5/TM7 warning power supply voltage` | controller log, `BC_x` | supply of that island too low — names the island |
| `8791 TM5/TM7 module error detected` (+ `8163 Slave C1D error`) | controller log / ALARM, `BC_x` | modules on that island not OK — often right after an 8999 |
| `8134 External 24 VDC too low` on all drives of a PLC | ALARM | 24 V control supply dip in that cabinet |
| `8136 Safe Torque Off active` + `InverterEnableOff` | ALARM | STO from the safety chain — consequence |
| `8135 DC bus voltage low` | ALARM / controller log | no DC bus (mains/contactor off) — often a recovery symptom |
| `8105 Encoder position invalid` | ALARM | encoder lost supply/comm after a 24 V or Sercos loss |
| `ContactorControl Error` | ALARM | main contactor feedback dropped — consequence of the safety chain |
| `Supply Mains UnderV (USF)` on a module | ALARM | an **Altivar's** own code: its mains is gone while its 24 V electronics still run. Often a drive behind safety contactors that the SLC opened → consequence of the E-stop, **not** proof of a mains dip. Check in the drawing what switches that drive's mains before using it as evidence |
| `0xC089` many times | safety logbook | safety module unavailable / nodeguarding — **many at once = the SLC lost its network/supply, not one slice** |
| `0xAF40` / `0xC08E` | safety logbook | error starting a safety module / parameter error — usually during a restart |
| `0xAF43` / `0xAF44` | safety logbook | module to Operational / Pre-operational |
| `0xAF60` / `0xAF61` / `0xAF62` | safety logbook | hourly counters of invalid openSAFETY frames / SPDO errors; unstable SPDO connections |
| PLC cycle counter continuous across the event | DiagViewer `Counter` | the controller did **not** restart |

### Who shares the supply — use the electrical drawing

- Big drawing PDFs (1000+ pages) are fine: `pdftotext -layout` (in Git Bash), split on form feeds into one file per page,
  then grep the island/module tags (`SPS3`, the `BC_x` tag numbers) and the supply pages ("POWER SUPPLY n: 24VDC").
- **Scope every search by cabinet** (`+CAB1`, `+CAB2` in the title block): the same supply name, potential names and page
  numbers can exist in two cabinets.
- **Text extraction scrambles the page layout — check the role of a tag** (which is the supply, which the protection module)
  with the user or the page image before building a conclusion on it. *(seen once)*
- Build a table **supply → circuit-breaker channel → consumers** and put every device that reported trouble on it.
- **Several groups on different 24 V supplies reporting at the same moment → look upstream** (the shared mains feed / breaker
  of those supplies, a shared 0 V or PE), not at one overloaded channel.
- Look for **supply status signals** in the drawing (power-supply LIMIT/ALARM contacts, a mains-watch relay) and check in the
  code whether they are read and logged — often they are wired to a PLC input that nothing uses. Check the contact polarity
  in the drawing before reading a live value as "alarm".
