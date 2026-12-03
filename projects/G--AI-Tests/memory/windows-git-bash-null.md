---
name: windows-git-bash-null
description: "On Windows with Git Bash use /dev/null for discarding output, never \"nul\", and never create files with reserved Windows names"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 0cf8cbcf-4fcf-4c3d-9548-1eedde6e8ba3
  modified: 2026-11-17T07:46:45.167Z
---

Je werkt op Windows met Git Bash. Gebruik in Bash-commando's altijd `/dev/null` om output te onderdrukken (`> /dev/null`, `2> /dev/null`). Gebruik nooit `> nul` of `2> nul`. Maak geen bestanden met gereserveerde Windows-namen (CON, PRN, AUX, NUL, COM1–COM9, LPT1–LPT9, ook niet met extensie zoals `nul.txt`).

**Why:** In Git Bash maakt `> nul` een echt bestand `nul` aan, en bestanden met gereserveerde Windows-namen zijn in Verkenner/Windows nauwelijks te verwijderen.

**How to apply:** Bij elk Bash-commando dat output wegschrijft of onderdrukt, en bij het kiezen van bestandsnamen.
