---
name: WinForms Designer compatibility rules
description: Rules for designing WinForms and UserControls so they are fully editable in the Visual Studio Designer and layout correctly at runtime
type: feedback
originSessionId: 7aa9be83-5e3f-43ae-bf01-a4f1d81a27f9
---
All WinForms forms and UserControls must follow these rules:

1. **No loops or arrays in `.Designer.cs`** — Every control must be declared and initialised individually. No `for` loops, no `controls[]` arrays, no programmatic repetition. The designer file must be parseable by the VS Designer without executing any logic.

2. **Limit runtime UserControl creation** — Prefer placing UserControls in the designer at design time. Avoid `new MyControl()` calls inside form constructors or `Load` events when the control could be added in the designer instead. If a fixed number of instances is needed (e.g. 6 axis controls), add all 6 in the designer.

3. **WYSIWYG**: The form must look in the VS Designer editor the same way it looks at runtime, as much as possible. Avoid hiding/showing panels dynamically in constructors; use the designer's `Visible` property to set initial visibility instead.

4. **Responsive layout** — Form layout must grow and shrink with the form size. Use `TableLayoutPanel` as the primary layout container. Avoid fixed pixel positions (no `Location` + `Size` without a layout panel parent). Use `Dock`, `Anchor`, or `Fill`/`Percent` column/row sizing in TableLayoutPanel.

**Why:** The user designs and inspects forms visually in the VS Designer. Forms that require runtime construction are invisible or broken in the designer, making layout work impossible without running the app.

**How to apply:** When writing `.Designer.cs` files, write out each of the N controls explicitly (e.g. `_axisControl1`, `_axisControl2`, ..., `_axisControl6`). When asked to design a form or UserControl, default to TableLayoutPanel for layout. Use the `/winforms` or `/usercontrol` skills when generating designer-compatible code.
