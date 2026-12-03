# Hardware-error knowledge base

An internal collection of hardware incidents — **what happened, what the cause was, what solved it** — so a second
occurrence (same machine or another one) is recognised fast. Unlike skills, **it may contain customer and machine data.**

**Location:** the shared Tech SharePoint library, folder `AI Knowledge Base\Hardware Troubleshooting`. The local path
differs per PC, so each user's global `CLAUDE.md` holds one line: ``De hardware-kennisbank (Team-Codesys--hardware-debug)
staat op deze machine in `<local path>`.`` Line missing → ask the user for the path of their synced Tech library, check the
folder exists, and offer to add the line. Never create the knowledge base anywhere else. Links from an entry to a project
folder are written **from the SharePoint library name down** (`Projecten - Documents\<customer>\…`), never as a local
drive path.

**Layout:** one file per incident plus `00_Index.md`.

**Index** — one table, newest at the top, so a colleague can scan by what *our* system showed. What recurs is mostly
**our error numbers and the impacted hardware** (and the impacted hardware is often the same: all drives of a PLC, one
TM5/TM7 island, the SLC) — those two columns are the main search keys:

| Date | Customer / machine | Error numbers | Impacted hardware (ours) | Cause category | Cause (our terms) | Solution | Status | Entry |
|---|---|---|---|---|---|---|---|---|

Impacted hardware in **our** terms and types: "all LXM62 drives of one PLC", "TM7 island BC_x", "SLC TM5CSLC", "ATV320 on
CANopen" — not the third-party device that failed.

**Cause categories** are an **open list** kept in the index file, not fixed here: use one that fits, and when a case
doesn't fit any well, **add a new category** rather than forcing it. A starting set: 24 VDC supply · 400 V mains / power
stage · Sercos cabling / connector · drive hardware · motor / encoder · safety chain (door, E-stop, SLC) · TM5/TM7 IO
module · controller · HMI / network · mechanical · operator action · our software. The category is for grouping; the
cause line itself can be as specific as needed.

**One entry per incident.** Several events that share a cause (e.g. a breaker trip and, an hour later, a dip from the
same electrical fault) stay **in one entry** with a sub-point per event — don't sever the link. File name
`YYYY-MM-DD_<customer>_<machine>_<short-symptom-in-our-terms>.md`, sections:

```
# <date> <customer> <machine> — <symptom in our terms>
## What our system showed      error numbers + texts, impacted hardware (ours), where seen (.pdi, DiagViewer, SLC)
## Root cause (our terms)      per event; category + one plain sentence; verified / presumed / unknown
## Chain: cause → consequences what followed from what (e.g. 24 VDC lost → topology change → 8506 all drives → E-stop)
## Machine-specific detail     third-party devices, tags, brands, drawing pages, LEDs seen — the evidence
## How it was found            which source gave what (errors → software → drawing → technician on site)
## Solution                    what actually fixed it on site, by whom, when — or "not known yet" + whom to ask
## Actions                     what we did / will do (code, logging, advice to the customer) — done or planned
## Status                      open / closed; link to the project's investigation file
```

**The solution is often not known at first** (the customer fixes it later, or never tells). Then write "not known yet",
mark the entry `open — solution unknown`, and note whom to ask. When the solution turns up later (a follow-up call, the
next visit, a second occurrence), update the entry and its index line. A solution is what fixed the root cause on site
(replaced a supply, repaired a short); our extra logging is an **action**, not the solution.

**It may never be known.** When the fault does not come back and nobody found the cause, close the entry as
`closed — did not recur, cause unknown`, with the date and who reported it. Keep the evidence and the open questions in it.
If it comes back, reopen the same entry and add the new event as a sub-point instead of starting a new entry.

- **Before investigating:** scan the index and grep the entries for the codes (`8957`, `8999`, `0xC089`, …), module types
  and symptoms.
- **After an incident** (also while still open): propose the entry and the index line — show the text, write after the OK.
  Update it when the cause becomes known.
- Keep the generic lesson out of the entry and in this skill.
