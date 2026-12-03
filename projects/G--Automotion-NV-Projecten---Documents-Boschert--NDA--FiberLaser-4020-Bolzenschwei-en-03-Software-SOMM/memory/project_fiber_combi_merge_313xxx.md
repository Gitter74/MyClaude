---
name: project-fiber-combi-merge-313xxx
description: Merge Fiber ExecuteCode 313xxx (close clamps/nozzle/loader/plaatsensor) in Combi-project — CMD-migratie + gedupliceerde 313200-handler gefixt; nog machine-beslissingen open + downloaden/testen
metadata: 
  node_type: memory
  type: project
  originSessionId: 18576fb7-a688-4477-b889-901ade0a5bde
---

Project `CombiLaser4020_ME2.2.2_V2.22.0.6` (port 52301). De Fiber-sequentie `313000..313310`
(nozzle change, loader, sluit-klemmen, plaatsensor/zero-bolts) is in de Combi-`FB_UserCode.ExecuteCode`
gemerged (Combi had origineel enkel 313000..313040), met Combi's plate-rotation-feature erin geënt.
Bronbestanden: `...\SOMM\ExecuteCode_Fiber.txt` en `ExecuteCode_Combi.txt`.

**Gefixt (compileert schoon):**
- 16 directe `CMD[ax.Z]/CMD[ax.X]`-writes (stap 313000/313260/313270/313280) → FB_AXIS_CMD_TPL
  method-API (zie skill `codesys-cmd-tpl-migratie`).
- **Stap 313200 gedupliceerde answer-handler**: bevatte twee volledige `etMsgBoxAnswer`-blokken
  (nieuw Combi plate-rotation + achtergebleven oud Fiber-blok). Beide liepen; het tweede overschreef
  de `udiStepNr` van het eerste. Tweede blok (17 regels) verwijderd via RunScript. Zie
  [[reference_mcp_multiline_edits_runscript]].
- **Niet-geremapte referenties in eerste blok**: `313030`→**313220** (finalization; live 313030 = Fiber
  nozzle-Y-move), `313010`(3×)→**313190** (show-clamp-msgbox; live 313010 = Fiber nozzle-wait).
  Delay `313040`→`313205` was al goed geremapt.

**Nog open (machine-beslissing gebruiker, niet blind aan te passen):**
- Stap 313220: dubbele identieke `ELSIF (Gi_xLargeLaserFlipTableOpen=TRUE)` (regel ~2569/2571) →
  tweede branch ('table up') is dead code.
- Gemengde conventies door de hele zone: `q_stFeedback.sStatus`/`FC_TRANS`/`fbdiag.AddToList` (Fiber)
  vs `Status`/`FC_TransP`/`AddToDiagList` (Combi) — compileert, maar UX-inconsistent (bv. 313180 zet
  beide statusvars).
- Horen nozzle-change (313000-313050), loader (313060-313170) en plaatsensor/zero-bolts
  (313260-313310) functioneel op deze Combi? Compileren nu, maar bedrading/gedrag niet gevalideerd.

**Nog te doen:** SaveProject (gebruiker onderbrak eerder een save — vraag eerst), daarna downloaden + testen.
