# Improving this skill — critically

Each investigation may teach something new. At a natural moment (end of the investigation, not mid-task) list what was
new and sort **every item** into one of three places — most items do **not** belong in the skill:

| Goes to | What | Example |
|---|---|---|
| **This skill** | a method, source, code meaning or pitfall that holds on **any** PacDrive / Machine Expert line | "8957 with no warning before it → suspect a tripped 24 VDC protection channel"; "drawing text can swap tags — check the role of a tag before concluding" |
| **Knowledge base** ([knowledge-base.md](knowledge-base.md)) | the incident itself: what our system showed, cause, solution | "customer X, date: 24 VDC to the drives dropped twice" |
| **Project debug folder** ([[Team-Codesys--debug-session]]) | this machine's facts: which supply feeds which island, drawing pages, device tags, polarity of an input, the investigation | "supply 3 in the main cabinet feeds all drives of PLC n" |

Test before proposing a skill change:
- **Would it help on a machine I have never seen?** If it only holds for this cabinet, this customer or this drawing → project folder.
- **Is it verified, or seen once?** Seen once → it may go in, marked *(seen once)*; upgrade it when it shows up again, remove it
  when it is contradicted. A hunch stays in the investigation as *skill candidate*.
- **Is it already covered?** Sharpen the existing line instead of adding a new one. The skill must stay short enough to read
  at the start of a session — cut what turned out wrong or useless.
- **No customer data in the skill** (names, tags, measured values, paths) — that is what the knowledge base and the project
  folder are for. Same rule as [[Team-Codesys--debug-session]] → references/skill-maintenance.md.

Propose the **exact text** per item (skill / knowledge base / project folder) and write after the user's OK.
