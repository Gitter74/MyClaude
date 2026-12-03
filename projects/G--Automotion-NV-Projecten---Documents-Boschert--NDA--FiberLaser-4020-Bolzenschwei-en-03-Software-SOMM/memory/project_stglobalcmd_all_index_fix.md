---
name: project-stglobalcmd-all-index-fix
description: "ST_GlobalCmd [All]-index refactor — arrays [1..2]; UpdateGlobalCmdBits MOET blijven (is een noodzakelijke adapter, geen restant)"
metadata: 
  node_type: memory
  type: project
  originSessionId: 7ee71953-6d7c-4baf-9597-7c3f12d777e4
---

Refactor in `CombiLaser4020` om de latchende/self-triggerende stop te fixen.

**Oorzaak (live bevestigd):** `ET_GlobalCmdAxes.All = 0`, maar `ST_GlobalCmd`-command-arrays waren `ARRAY[1..2]`; setters schreven `[Laser]/[Portal]` (1/2) terwijl handlers lazen/resetten via `[All]`=0 → `xStopAll[1]` bleef permanent TRUE.

**Regel:** arrays blijven `ARRAY[1..2]`; nergens `[All]` op de command-arrays. **Lezen** `arr[All]` → `(arr[Laser] OR arr[Portal])`; **schrijven** → beide indexen. `PRG_GlobalCmd`-methods mógen `.All` als parameter krijgen en klappen intern uit naar 1/2. Status-arrays `q_x...` en lokale `bTemp...` zijn `ARRAY[0..2]` — [All] daar is wél geldig en bewust behouden.

**BELANGRIJKE CORRECTIE (17-07-2026, geverifieerd tegen de code):** een oudere versie van deze notitie stelde dat `UpdateGlobalCmdBits` obsoleet was en handmatig verwijderd moest worden. **Dat is fout.** De actie `PRG_GlobalCmd;private;UpdateGlobalCmdBits` bevat echte, load-bearing logica en wordt aangeroepen aan het eind van de PRG_GlobalCmd-body:
- `xEnableAllAxesWithoutCam[Portal]` → `xEnableAllAxes[Portal]` (het portaal heeft geen camming)
- `xDisableAllRealAxes[Portal]` → `xDisableAllAxes[Portal]` (het portaal heeft alleen echte assen)
en reset beide zelf weer. `CheckAllEnabled_Portal` zet `DisableAllRealAxes(Portal)` en leunt hierop; `DisableAll_Portal` leest `xDisableAllRealAxes[Portal]`. **Verwijderen latcht die bits permanent → de loader is dan nooit meer te enablen.** Laten staan.

**Why:** deze notitie heeft me bijna een werkende adapter laten slopen. Verifieer memory-claims over "nog te verwijderen" altijd tegen de code.

**How to apply:** bij werk aan PRG_GlobalCmd: UpdateGlobalCmdBits met rust laten, tenzij je tegelijk `xEnableAllAxesWithoutCam`/`xDisableAllRealAxes` weer scalair (laser-only) maakt zoals in de Fiber, én CheckAllEnabled_Portal laat overgaan op DisableAllAxes(Portal).

Zie [[project-portalloader-52301-integratie]] en [[project_fb_crash_detection]].
