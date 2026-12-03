# Interface changes across PLCs and bulk changes across many POUs

## Interface changes across PLCs (renames, retyped GVLs, new link structs)

- **Keep one source on disk** (`scratch\<topic>\src\`) for every new object and write it into all projects
  with an idempotent script (create or replace text, exact names). A lost/restored project is then rebuilt
  in seconds, and "identical in all PLCs" is provable by diffing project read-backs against the sources.
- **A rename is not done when the ST compiles.** `FindInCode`, `GetCode` and text dumps only see ST. Also
  search **ladder/FBD/SFC POUs, the symbol configuration and visualisations**: export every object without a
  textual implementation with `export_native` (one file each) and grep them. Ladder operands sit there as
  `<Single Name="Operand" …>GVL.x.y</Single>`. Editing ladder: no reliable MCP route (`import_native` adds a
  copy instead of replacing) → the user does Edit → Replace (entire project); verify by export diff.
- **A clean compile can hide errors** (severe errors stop the compiler early; an incremental build does not
  recompile library code). Before calling a project clean: clean + rebuild via RunScript and read the
  messages — mechanics in [[Team-Codesys--mcp]] (compiler messages, `Compile` is incremental).
- **Missing device / firmware on this PC** ("Device not installed to the system") → no compiler at all;
  ask the user to install the matching device version, don't convert the device. Until then: static check
  (every `GVL.var.member` reference resolved against the struct definitions) and say it is unverified.
- **Converting the device** (for a bench PLC) also upgrades libraries to the newest installed versions —
  keep that in a separate project copy, never in the machine version.
- **After a crash / "restore from autosave":** the autosave can be older than the last edits. Re-verify
  the project against the sources before going on.
- **Save/Save As via the MCP** only if the folder's session settings allow it, and then only when the user
  asks for it at that moment (with the new version name).

## Bulk changes across many POUs (e.g. one refactor in every module)

Proven on a refactor of ~80 methods over 3 PLCs into one FB. The goal is "spotless": nothing typed by
hand, every deviation seen and decided by the user.
1. **Dump** every affected POU to `scratch\<topic>\<PLC>\` with one read-only `RunScript` per project
   (text straight to files, not through the chat).
2. **Shape report** (script): tokenize (comments stripped), cut out the parts that are meant to differ
   per POU, group the remaining skeletons, and list each **variant with its diff** against the most
   common one. The user decides per variant (fold in, fix, keep). Deviations are often forgotten updates
   or real bugs — this step found two wrong-variable bugs and five modules without a later fix.
3. **Content check** of the specific parts: only expected assignment targets, no reads of variables whose
   meaning changes when the part is moved, no side-effect calls, no newly exposed references.
   **Moving code out of a branch changes when it runs:** a block that used to run only in auto may now run
   in the first cycles after boot, before pointers/references are set. Check every moved block for `^`
   dereferences and array indexes and guard them (`p<>0 AND_THEN …`) — a pointer deref moved out of the auto
   branch has stopped a PLC at its first boot.
4. **Converter** (script): copy each specific part from the **original source text** (comments kept),
   change only what the plan says; agreed exceptions are an explicit list; anything unexpected →
   refuse. **Proof per part:** the text edit, re-tokenized, must equal an independent token-level
   transformation of the original. Whitelist the reviewed skeleton variants — an unknown one is refused.
5. **Write** from the generated files with `RunScript` (no retyping), with a **guard**: replace a POU
   only if its current text still equals the dump (the user may have edited meanwhile).
6. `Compile`, then **read back** every written POU and diff against the generated files.
7. First one candidate POU for the user to review in the IDE, then all of them.

Keep the scripts in `scratch\<topic>\` so the run can be repeated (e.g. after a regeneration).
