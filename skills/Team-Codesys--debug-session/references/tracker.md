# The tracker — `00_Tracker.md` + `tools\status.py`

Status spread over a pending-download list, a bug list, investigation "Open" sections and chat decisions drifts:
free-text statuses ("agreed", "for the next download") never say *which* download, and a long session's summary
drops rows. So there is **one table** for status and target; long descriptions stay in the investigations (or an
old list), linked from the row.

```markdown
| ID | What | PLC | Status | Target | Who | Link |
|---|---|---|---|---|---|---|
| D12 | U1_PNP: retry limit on an empty pick | C1 | Agreed | next-DL | Claude | investigations/2026-01-10_pick_retry.md |
```

- **Status** — first word, fixed: `Idea` · `Proposed` (not agreed) · `Agreed` (to do) · `InProject` (written in the
  open project) · `Saved` (not on the line; a project that was closed counts as saved) · `Downloaded` (on the line, to verify) · `Verified` · `Done`
  (non-code action finished) · `Parked` · `Dropped`. Closed = Verified, Done, Dropped. Extra text in brackets
  (version, date). **`?` after the word = not sure, the user confirms** — never guess a status silently.
- **Target** — `DL-<date>` (a planned download), `next-DL`, `line` (action on the machine), `verify` (check after a
  download), `template`, `later`, `decide` (the user chooses), or a project-specific one (e.g. another PLC's update).
- **Who** — Claude / the user / operator / the customer.
- **IDs** — a letter per kind (D download item, L line action, V verify, X other, a prefix per bug list), never reused.

## Keep it current — the moment it happens, not at the end
Decision in chat → row (Agreed + target); code written → `InProject`; user saved or the project was closed → `Saved`;
downloaded → `Downloaded` + target `verify`; checked on the line → `Verified`.
A finding that needs a follow-up (watch an axis, ask the operator) is a row too (`line` / `verify`).

## `tools\status.py`
Copy [status.py](status.py) into the folder. It prints the open rows per target — for a `DL-…` target split into
*in the project* / *not yet in* — then the "to confirm" list and the checks: unknown status, open row without target,
duplicate ID, and investigations with an `Open`/`Fix plan` section that no row links to. Run it: when asked what is
open, before every save and download, after every download, and at the start of a session. Show its result, not a
recollection of it.

## Before a download
Run `tools\status.py --target DL-<date>` and go through it with the user: everything meant for this download is
*in the project* (projects not closed since: ask once whether they are saved), and every *not yet in* row is either
done now or re-targeted (`next-DL`) on purpose. Rows with target `decide` get a decision. After the download: the
rows go to `Downloaded` (target `verify`) and the after-download checks are rows with target `verify`.

## Migrating an older folder
Build the table from every list (pending downloads, bug lists, parked lists in `MachineDoc`, investigation
`Open`/`Fix plan`/`Status` sections). Statuses you cannot prove from the files get a `?`; put a banner on the old
lists ("status lives in `00_Tracker.md`") instead of deleting them — other files link to them. Run the script until
its checks only show real open work, then go through the "to confirm" list with the user.
