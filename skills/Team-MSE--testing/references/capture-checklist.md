# Capture checklist: evidence for a finding

Do this right away: trace exports are deleted by the app after 30 days and only work while the app runs.

1. **Export:** `Tools\Mse.ps1 export`. The fresh export is the newest `trace.json` under `%LOCALAPPDATA%\Automotion\Software Engineering\trace-exports\`. (The export state is per user in `%LOCALAPPDATA%\MSE-Testing`.)
2. **Version:** product version of `C:\Program Files\Automotion Software Engineering\Automotion Software Engineering.exe` (`Mse.ps1 start` prints it).
3. **Find the turn:** the trace is JSON with an `index` (one entry per question) and an event list (one event per line, with `seq`, `type`, `turn`, `t` in UTC). Search for the events below in the last turn(s).
4. **Recorder:** the lines around the same minute (local time = UTC + 1/2 h) show what the user saw.

## Events worth reading
| Event `type` | What it tells |
|---|---|
| `turn_start` | model, contextWindow, `compactAt`, `budgetUsd` (remaining credits), project/port, loaded skills |
| `request` / `response` | each model call: role (main / helper / summary / judge), `maxOutputTokens`, `finishReason`, usage |
| `request_error` | a rejected model call: `error.message`, `statusCode`, `request_id`, `isRetryable` → usually the real cause |
| `turn_end` (source broker) | `outcome` (success/failed), `costUsd`, tokens, `context.used` / `limit`, `summaries`, `detail` |
| `error` / `error_shown` | the text the user saw |
| `compaction_start` | the app started summarising the history (`why`, `contextTokens`) |
| `helper_start` / `helper_end`, `tool_result` (Agent) | helper (sub-agent) runs; did each one deliver a report? (`helper_end.cut`, length of `report`) |
| `helper_wrap_up` | 1.8.0: the broker told a helper to stop and report (`contextTokens`, ~90–137k); the helper's next request carries a user-role "Stop reading now…" message |
| `turn_charged`, `usage` | credits charged, balance |

## Signs to check every time
- `turn_end` with `outcome: failed` or a `request_error` (a `request_error` with role `summary` = the compaction failed, MSE-44).
- Helper responses with `finishReason: max_tokens` and no text → "stopped without a report" (MSE-45, fixed in 1.8.0: cap 32,000 + wrap-up). `finishReason` is an object (`{"unified":"length","raw":"max_tokens"}`); a `max_tokens` on a 40-token side call (title) is normal.
- Many `helper_wrap_up` events and reports saying "I stopped at your request" → helpers cut short, partial coverage (finding 2026-11-26_helper-wrap-up-unfinished-scope).
- `context.used` above `compactAt` with `summaries: 0`, or a sudden jump between two turns (MSE-44: 395k → 801k in one turn).
- `durationMs` of about 1,800,000 (30 min) → the turn was cut off by the time limit, approval waits included; the UI says "connection broke off" (MSE-42).
- Long gaps between `permission_request` and `permission_resolved`; `approved: false` at the same moment as an error = auto-denied at a cut-off.
- `credits: 0` on a turn that clearly did work (failed turns).
- UI label ("x failed") that doesn't match the trace.

## A colleague's session log instead of a trace
Without a trace export (e.g. an issue with a zipped `sessions` folder), the session files `%APPDATA%\Automotion Software Engineering\sessions\<id>.jsonl` still help: one JSON event per line with `type` (user, tool_use, tool_result, permission_request/resolved, activity, tokens, usage, error, turn_end with `durationMs` and `credits`) and `time` in UTC. `index.json` gives title, project, model and context per conversation. No per-call token detail and no request errors: those are only in the trace.

## Write down
version · date/time · conversation title · turn · model · project (customer or test) · context used/limit · credits before/after · the error text (UI) · the error event (trace, quoted, trimmed) · what the user did just before.

## Other things worth checking
- **Did the MSE write where it was told?** Its tool calls are in the session file (`tool_use` with `WriteProjectFile` / `EditProjectFile` paths, relative to the project folder; `PowerShell` commands). The folders the user allowed are in `%APPDATA%\Automotion Software Engineering\working-folders.json`; what it remembers per project in `...\memory\*.md`. An instruction from another conversation only carries over through the project folder, working folders or memory.
- **Windows Firewall prompt:** log `Microsoft-Windows-Windows Firewall With Advanced Security/Firewall`, event 2097 (rule added = the prompt) and 2099 (rule modified = the user's answer); `Get-NetUDPEndpoint -OwningProcess <pid>` shows `CreationTime` per socket, so the socket that triggered it can be matched to the second. Ask the tester for a screenshot of the prompt (publisher).