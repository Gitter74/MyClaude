# Test tricks (MSE 1.8.0)

Ways to test things that look untestable from the PC, and to drive the app without the tester clicking. Learned in the session of 2026-11-26. Check against the current version: names and paths change.

## Before testing: read the code
- The **test build** ships `resources\client\index.mjs.map` with the full client source inside (`sourcesContent`); production is obfuscated. Extract it to a scratch folder (skip `node_modules`) and grep it: what changed, where data is stored, which endpoints exist. A code check says "probably fixed", a test says "fixed"; do both.
- "That's on the cloud side" is not the same as "can't be tested". The trigger usually comes from the PC, and the trace export shows the cloud side (requests, finish reasons, helper events). Check before writing "not testable" in Jira (MSE-44 and MSE-45 were both testable).

## Forcing things that normally take long
- **Compaction:** type `/compact` in a conversation. It sends the same summary request as the automatic compaction at `compactAt` (500k). Send stays disabled while the conversation's ME project isn't open. The slash command shows a popup; Send may need a second click.
- **Tool references (tool search):** tool search is on by default (`toolSearch: true` in the trace). Project tools (WriteProjectFile, GetCode, ExportCode, ReadProjectFile) are not deferred in 1.8.0; ~85 others are (GetTasks, GetHardwareTree, …). Ask the model to use a deferred read-only tool ("Use the GetTasks tool…") to get `tool_search` + `tool_reference` in the history.
- **Bench switches** (read from the client's environment at start): `AUT_BENCH_COMPACT_WINDOW=<tokens>` (summarise earlier), `AUT_BENCH_TOOL_SEARCH=1`. `Mse.ps1 start` doesn't set them: set the variable in the shell, then start the exe with `--remote-debugging-port=9222`.
- **Helpers:** a deep scan / machine map of a project of a few hundred objects, "split over helpers", starts 8–20 helpers (Quick-Cup: 1.34 credits).

## The app's local API
- `http://127.0.0.1:4317/api/...`, every call needs header `x-aut-token`. The token is only in the page's memory (the URL drops it after load). Capture it via CDP: wrap `XMLHttpRequest.prototype.setRequestHeader` (and `fetch`) to store `x-aut-token` in a window variable, then trigger any UI request (open and close the project picker).
- Useful: `GET /api/skills/organisation/status` and `/api/skills/personal/status` (per skill `live`, `problems`, `warnings`, path); `POST /api/groups` `{name, folder}` (sidebar project with a work folder: the UI folder picker is a native dialog Claude can't operate); `GET /api/models` (trace on/off).

## Driving the UI through CDP (port 9222)
- Type: set the textarea's `value`, dispatch an `input` event, click the button with `aria-label="Send (Enter)"`.
- Open a sidebar conversation: `li.row[data-session="<id>"] .row__hit` → click.
- Project picker: button `aria-label="Project"`; its popup lists open projects with port.
- Second window: start the exe again while it runs (same client, one more CDP page). Pick the page by index.
- Wait for a turn: poll the main text for the question; done when the cost line ("x credits") appears without "so far". Watch for approval buttons (Allow / Deny), not "No project".
- Windows won't let Claude bring ME to the front: ask the tester to open projects and click the plugin.

## Where did the data land?
Snapshot `%APPDATA%\Automotion Software Engineering` and `%LOCALAPPDATA%\Automotion\Software Engineering` (path, size, time) before the turn, diff after. 1.8.0: memory, sessions, checkpoints, traces in `%APPDATA%`; exports and trace exports in `%LOCALAPPDATA%`; files the assistant makes in the work folder. ME itself rewrites `<project>.project.~u` while a project is open: not the MSE.
