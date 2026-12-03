# After a regeneration (Template Generator)

The user runs the generator; you check what it did.
1. **Before** the user generates: a full text dump of each project (all roots — `LMC_PacDrive`/user code,
   `TemplateBase`, `TemplateBaseLib`, `LIBS`, …) with [dump_project.py](dump_project.py). A dump of only
   some roots leaves the others without a baseline.
2. **After:** dump again in the same format and diff **by object path**. Expected: **user code 0 changes**
   (the generator does not touch it — anything else is a finding). Then **classify the base changes**: known
   per-generation regressions (e.g. a project's hand-applied rename coming back), the intended template
   change, and the rest — only the rest needs reading.
3. **Compile in layers.** The compiler stops at the severe errors; fixing one layer shows the next (e.g.
   missing user constants first, then robot drive lines). Repeat until 0, then **clean + rebuild**
   (`app.clean()` + `app.rebuild()` via RunScript, messages to a file — see [[Team-Codesys--mcp]]).
4. **Generator leftovers are often documented in the template itself** — read the template object's comment
   before calling it a bug (e.g. "a robot without ifDriveC or ifDriveD gives one compile error per missing
   line, to be deleted by hand").
5. **User code that depends on the new base** (a GVL/struct the template change expects) is a normal
   follow-up: same shape as in the project where the template change was made first, keeping this
   project's own sizes/values.
6. **Script the follow-up, with proof:** generate the new texts from the post-generation dump, require each
   base object to come out equal to its **pre-generation text** (apart from the intended template change),
   write with a guard (current text = post-generation dump), read back. Keep the scripts in `scratch\` and
   name the per-generation steps in `00_ProjectRules.md` — they are needed at every generation.
