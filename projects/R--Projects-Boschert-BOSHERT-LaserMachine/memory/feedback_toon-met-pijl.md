---
name: toon-met-pijl
description: "Als Bart vraagt \"toon mij waar X staat\" in BoschertCNC via PcApp: navigeer en wijs aan met de TestHook-pijl (pijl + tekst + kader rond de control), niet met screenshots."
metadata:
  node_type: memory
  type: feedback
  originSessionId: 6c4a9e99-d686-434e-88ed-812e64027289
  modified: 2026-11-13T10:23:28.175Z
---

Bart wil bij "toon mij waar ... staat / waar moet ik klikken" in BoschertCNC dat ik de pijl van de TestHook gebruik: bij elke klikstap eerst de pijl met "Klik hier" ~2 s tonen, dan pas klikken; op het einde de pijl laten staan op het invulveld (de pijl tekent zelf al een kader rond de control + tekst, bv. "Geef hier ... in").

**Why:** Hij wil zelf zien waar hij moet klikken; dit is in sessie cbfa5225 (okt 2026) gebouwd en hij verwacht dat ik het onthoud.

**How to apply:**
- Hookcode: `BOSCHERT_Common/1_Classes/Static/TestHookArrow.cs` + `TestHook.cs` (commando's `arrow <control> <tekst>` en `arrowoff`, ingecheckt in cb2882f). De pijl verdwijnt vanzelf bij een actie, invoer of schermwissel.
- De PcApp-MCP staat ENKEL op `R:\Tools\PcAppMCP` (Bart: "de enige goede locatie"). Sinds commit 945c217 (13 nov 2026) heeft die de tools `arrow`, `arrow_off` en `sequence` (meerdere stappen in één call, pijl 2 s vóór elke actie). Ontbreken ze toch: fallback `mcp__PcApp__command` met `arrow <name> <tekst>` / `arrowoff`.
- Herbouwen kan pas als alle `PcAppMCP.exe`-processen gestopt zijn (exe vergrendeld); daarna `/mcp` reconnect.
- Pijltijd: 2 s (korter was "veel te kort").
