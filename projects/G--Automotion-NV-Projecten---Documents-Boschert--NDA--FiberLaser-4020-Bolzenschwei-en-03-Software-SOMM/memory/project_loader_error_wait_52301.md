---
name: project-loader-error-wait-52301
description: Loaderfout tijdens cyclus → cyclus wacht/stopt correct (WaitLoaderCommand/ReadyFor) op 52301; 52302 nog niet; 990000=DONE niet fout
metadata:
  node_type: memory
  type: project
  originSessionId: 2da9e57e-7764-4ad9-a36d-f789e73a23f7
  modified: 2026-11-02T13:43:07.853Z
---

**Probleem (52302, 2026-11-02):** punch/laser-cyclus liep door zonder plaat nadat de PortalLoader in fout ging (meetcilinder-fout 181 in Pick_Plate_2000 stap 2110). Oorzaak in `FB_UserCode.ExecuteCode`: `udiStepNr:=990000` bij loaderfouten. **990000 = "usercode DONE" (normaal), 999000 = fout/wacht.** Plus stap 200200 overschreef 990000 door `udiStepNr:=200220` (geen RETURN).

**Wat er op 52301 (`..._temp2`, offline, niet opgeslagen) is gebouwd:**
- Loader: `ReadyFor(ID,type,regel)` + `WaitState(...)` (ET_LoaderWaitState), done-log `astDoneLog` (ring van 8, geschreven in stap 8000). `Ready(ID)` ongewijzigd (Homing-callers).
- FB_UserCode\Loader: `WaitLoaderCommand`, `WaitLoaderAccept`, `WaitLoaderResume`, `SetLoaderCommandError`, `ResetLoaderWait`, `LoaderWaitScanCheck`. Regels: busy = 5 min timeout; fout+recoverable = wachten; niet-recoverable of verloren commando = 2 s dan SetError + 999000.
- Nieuwe foutcodes ET_Error_PRG 201/202/203; nieuwe enums ET_LoaderWaitState, ET_UCWaitResult; DUT ST_LoaderDoneEntry.
- ExecuteCode: ~30 regel-edits via RunScript (edit-lijst + verificatie per regel). 200200 heeft een loader-gate vóór de bijwerkingen.

**Why:** 52301 wist loaderfout al in stap 9120; 52302 heeft die regels (q_xError/q_sError/ClearError) uitgecommentarieerd en alleen een `RETURN` na de AddCommand-fout (door user).
**How to apply:** 52302 krijgt dezelfde wijzigingen pas na akkoord van de user (inclusief beslissing over 9120). Eerst nog testen op 52301 met `SimulateErrors.xSimulateRotationCilinderError`.

**Valkuil gevonden:** de bestaande `tWait*`-timers in 52301 (niet van mij) zijn gedeclareerd in de VAR van de *methode* ExecuteCode → methode-locals blijven niet bewaard, die timeouts vuren waarschijnlijk nooit. Mijn nieuwe timers staan op FB-niveau. Voorstel aan user gedaan: de oude declaraties naar FB-niveau verplaatsen.

Zie [[reference_mcp_multiline_edits_runscript]] voor de edit-methode.
