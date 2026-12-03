# Sources — what each one can tell you

| Source | Holds | How to reach |
|---|---|---|
| **Diagnostics file `.pdi`** | **controller message log** (runtime view: Sercos phases and topology, drive/PSM codes, TM5/TM7 coupler warnings, PROFINET, task overruns, logins) and the **SLC safety logbook** (safety modules lost/started, openSAFETY errors); also Sercos config, file list | the user saves it in ME; convert with `scripts/pdi_to_text.py` ([pdi-file.md](pdi-file.md)) |
| DiagViewer header `ALARM` | the application's copy of the exception list: drive codes (`DiagCode: 8134 …, <axis>`), coupler codes (`BC_x - DiagCode 8791 …`), `ContactorControl Error`, `MainSystemEmergencyStop`, `InverterEnableOff` | DiagViewer MCP |
| DiagViewer `MSG HANDLER n` | operator messages `<source>:<text>` / `<source> ACK:<text> --> <answer>` — incl. the project's IO-check messages if it has them | DiagViewer MCP |
| DiagViewer `MainMachine` | safety-valve (MS6) state changes, main step machine (`StepNr 1000 -> 65000`, `Stopping`), resets | DiagViewer MCP |
| DiagViewer `HMI DIAGQUIT` | operator pressed "acknowledge all" → start of the **recovery** | DiagViewer MCP |
| Live IO status | TM5/TM7 status bytes, power-slice warnings, bus current/voltage — **now**, not at the event | `ReadVariables` ([tm5-power-slices.md](tm5-power-slices.md)), user logged in |
| Device objects | `BC_x.WorkingState` (0 = virtual), `BC_x.DiagCode/.DiagMsg`, `Sercos_Master.State` (4 = running), `DRV_x.DiagCode/.DiagMsg` | `ReadVariables` |
| Operator / customer | what they saw on the HMI, LEDs, the cabinet | ask; their time can be minutes off |
| Electrical drawings | which 24 V supply / fuse feeds which island, drives, safety IO; Sercos cable order | ask the user |

**The customer's diagnosis is a lead, not a finding.** "Low power on a safety slice" may come from the SLC or an HMI
page that the application never logs. Look for the evidence that would show it; if the project doesn't log it, say so
([verdict-and-report.md](verdict-and-report.md)).
