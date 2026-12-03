# CODESYS / Machine Expert MCP Workflow & Gotchas

Practical mechanics for editing `.library` files through the **CodesysServer MCP**. `.library` files are binary
CODESYS project archives, so everything goes through the MCP — there is no hand-editing. The MCP server runs either
as the **native plugin** inside Machine Expert (default; starts with ME, `/api/ping` says
`"server": "MachineExpertMCP.plugin"`) or as the older **desktop app** (`--runscript`); the tools and answers are the
same. What changed is listed in `Scripts\RELEASE_NOTES.txt` (desktop app + McpCodesysServer) and
`Plugins\Machine Expert MCP\README.md` (plugin) of the AUT_Claude folder.

## Opening / closing projects

- Start with `ListInstances`: several instances can run (ports 52301–52320; the native plugin and the desktop app can
  each have a port in the same Machine Expert).
- `OpenProject` requires **both** `projectName` (the instance: project name, port e.g. `"52301"`, or `"ip:port"`)
  **and** `filePath`. (Passing only a path fails.)
- One project per instance. `CloseProject(projectName)` before opening another. When no project is loaded,
  target the instance by its port number.
- After a project is open, the `projectName` for all calls is the file's base name (without `.library`).
- The "Update project" popup that appears when opening an older-format lib: **always Cancel** (the MCP cancels it
  itself: Close + "Confirm Cancellation" OK).

## Saving

- **`SaveProject`** saves to the current file; **`SaveProjectAs(projectName, filePath)`** to a new one.
  Fallback if it fails: `RunScript` → `projects.primary.save_as(r'<full path>')`. Save-as repoints the active project
  to the new file and leaves the previous file frozen at its last save — this is exactly the temp-then-newlibs flow
  (save the temp version, then edit + save-as to New libs; the temp file keeps the earlier state).
- After a rename via save-as, delete the old `.library` (+ its `.autosave` / `-*.opt`) files on disk.

## Editing code

- **`CreateCode`** — create POUs/DUTs/FUNCTIONs/METHODs/INTERFACEs/FOLDERs. Notes:
  - The declaration may start with pragmas/attributes and modifiers (`{attribute 'hide'}`,
    `FUNCTION_BLOCK INTERNAL FB_x`, `ABSTRACT`, `FINAL`) — the validator skips them.
  - The target folder is looked up as an EXISTING folder first (full path, or the unique path ending in the given
    segments); only the missing part is created. Still check placement with `GetProjectStructure` after a big batch;
    `FindDuplicateObjects` reports stray duplicates.
  - A CreateCode batch is **transactional**: when a block fails, everything this call created is removed again.
  - Location `"POUs"`: Path `"POUs"` (or `""`) = the pool root, `"POUs;Sub"` = folder Sub under it.
- **`WriteCode`** finds a POU/GVL/DUT also by unique name (e.g. `ReleaseNotes` at the root of a `.library`).
- **`UpdateLibraryVersion(name, version)`** changes a reference in place in every library manager (keeps its
  parameters) and refuses a version that is not installed. `UpdateLibrariesToNewest` does it for a filter.
- **`SetProjectMetadata(projectName, version=…)`** sets the project version (the Library Information functions follow).

## `RunScript` (IronPython 2.7)

The workhorse. Access the project via `projects.primary`. Objects expose:

- `get_name()`, `get_children()`, `guid`, `parent`, `move(newParent)`, `remove()`, `rename(name)`
- `has_textual_declaration` / `has_textual_implementation` — **always guard** before touching
  `textual_declaration` / `textual_implementation` (some objects, e.g. empty/stub `ReleaseNotes`, lack them and raise
  `'ScriptObject' object has no attribute 'textual_declaration'`).
- `textual_declaration.text` (getter) / `.replace(newText)`; same for `textual_implementation`.
- `export_native([obj], path)` / `import_native(path)` — native XML export/import (imports at project **root**;
  then `move()` into place). Folder export does **not** include children — create child objects separately.
  The tools `ExportNativeObject` (with descendants) / `ImportNativeObject` (into the parent of a path, `replace`
  keeps the GUID) / `MoveObject` / `RemoveObject` do this without a script.
- `is_folder`, `is_device`.

Conventions:

- **Returning results:** `_mcp_out = "<text>"` → `Output`, `_mcp_data = {...}` → `Data`, `print` output is appended
  to `Output`. Large results: write them to a file with `System.IO.File.WriteAllText(path, text)` and read it back.
- **Scripting text uses `\n` (LF)**, not `\r\n`. When pushing text built elsewhere, do `.replace('\r\n','\n')` first.
- Errors surface as `Success:false` with the full traceback in `Error`.
- Long scripts: pass `timeoutSeconds`; `StopScript` stops a running script.
- `projects.primary` (the top `ScriptProject`) has **no** `get_name()` — start tree walks from
  `projects.primary.get_children()`, not from the project object itself.

## Attached external files (release notes)

An attached file object at the project root is named `00000000-…|<path>\<file>.txt`. It exposes no content accessor;
extract its embedded content with `export_native([obj], path)` — the resulting `<ExportFile>` XML has an
`<Array Name="Data" Type="byte">` element whose value is the **base64** of the file text. Decode it, use it, then
`remove()` the object. (See [[Team-Codesys--aut-libs]] → references/conventions.md for the release-notes handling rules.)

## Compiler version & visualization profile (project settings)

A library opened from an older ME format (`_ME20`/`_ME21`) keeps its old **compiler version** (e.g. `2.0.1.0`);
`SaveProjectAs`/`save_as` only renames the file, it does **not** update it. `CheckAllPoolObjects` then fails with
*"The configured compilerversion 'Machine Expert V2.0.1' is not available in your installation"* and stops before any
real check.

- **Do not reach for `proj.update_project()`** to fix it — that is the heavy variant, the aggressive "Update project"
  action: it bumps **all** Schneider library references to the newest installed versions, which can break code (e.g.
  the newest Robotic removed `ET_Transformation.Scara4AxCoupling`). Use it only deliberately, after the user agrees,
  and only when the right Schneider packages are installed. The user's rule: **always Cancel the "Update project"
  popup**, update library refs manually/controlled in the Library Manager.
- **Set only the compiler version + visualization profile:** `SetCompilerVersion('newest')` +
  `SetVisualizationProfile('newest')` (idempotent, empty = read only), or `NormalizeLibraryProject` without a
  library filter. Via scripting (no lib changes):
  ```python
  compiler_settings.active_compiler_version = list(compiler_settings.get_all_compiler_versions())[0]  # the installed 2.2.0.0
  visualization_settings.active_profile_name = 'Machine Expert V2.2'
  ```
  Read current values with the same properties; list options with `get_all_compiler_versions()` /
  `get_all_visual_profile_names()`. **Guard** — only set when the current value differs; *re-setting an already-correct
  profile* pops a spurious *"Object reference not set to an instance of an object"* dialog. Setting the compiler on a
  lib whose (Schneider) refs don't resolve may pop a *"Library Manager … Object reference not set"* dialog — non-blocking,
  the change still applies; dismiss it (see popups below).

## Popups / dialogs

- With `EnablePopupMonitoring` (default on) the MCP answers the known dialogs itself while a call runs (Update
  Project, the safety Warning, "already logged in", save changes → No, boot application not up to date, …) and lists
  them in `answeredDialogs`. Login and certificate questions come back as `userDecisionRequired` — ask the user.
- A RunScript/tool result may include an `unknownPopup` block (`hwnd`, `title`, `messageText`, `buttons`); a call
  that stays blocked returns "blocked by a dialog" after ~20 s.
- `GetPopup(projectName)` reports the current dialog; **`FormInfoMCP(hwnd, action='click_button', target='OK')`**
  dismisses it (also `set_text`, `check_box`, `send_keys`).
- The "Update project" popup on open: **always Cancel** (per user).

## Build check caveat

`CheckAllPoolObjects` is the way to build-check a `.library` (`Compile` on a library points you to it). It can be
**very slow** — after a compiler-version change it can exceed the request timeout: run it as
`StartBuildJob(kind='checkallpoolobjects')` and poll with `GetBuildJob(jobId, waitSeconds=600)`. A standalone
library build-check is still not the last word; the authoritative verification is compiling the library inside a
real application project.

## Useful other tools

- `GetProjectStructure(projectName, maxDepth)` — tree view; `ListObjects` — every object incl. special types.
- `GetProjectInfo(projectName)` — full Project Information (title, version, namespace, author, placeholder, …).
- `GetLibraries(projectName)` — every Library Manager with its references and placeholders.
- `GetAvailableLibraries` / `GetInstalledLibraryInfo` — repo versions / Project Information of an installed lib.
- `AddLibrary` / `RemoveLibrary` / `UpdateLibraryVersion` / `UpdateLibrariesToNewest`.
- `AddPlaceholder` / `ConvertReferenceToPlaceholder` / `SetPlaceholderResolution`.
- `GetLibraryParameters` / `SetLibraryParameter` — GPL values per reference: every declared parameter with type,
  default and `overridden`; `reset=true` removes an override (plugin 1.9.0.2+). The GPL object itself: Type `GPL`
  in `GetCode` / `CreateCode` / `WriteCode`.
- `GetCode` / `BatchFindInCode` / `FindInCode`.
- `CheckAllPoolObjects` (or `StartBuildJob`) — build/verify a library (not `Compile`).
- `ProcessLibrary` / `NormalizeLibraryProject` / `RefreshInstalledLibrary` — the macro steps of the library cycle.
- `CompareProjects` — object-by-object diff of two projects/libraries; `FindDuplicateObjects` — stray duplicates.

## Recurring pitfalls (checklist)

- [ ] Guarded every `textual_*` access with `has_textual_*`.
- [ ] `FindDuplicateObjects` clean after a big `CreateCode` / import.
- [ ] Deleted the old `.library` (+ sidecar files) after a version rename.
- [ ] Converted `\r\n` → `\n` before pushing externally-built text.
