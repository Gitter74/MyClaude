---
name: reference_assistantgateway-combi3
description: "Remote CombiLaser Machine3 analyseren via AssistantGateway (profiel Combi_Machine3, VPN 7.134.41.29) - boschert__GetState, fs_*, diagviewer via de gateway; HMI op B:\\BoschertCNC2."
metadata:
  node_type: memory
  type: reference
  originSessionId: a1b137c4-0e7f-41fb-b3e9-1048739ede49
  modified: 2026-12-02T15:56:43.430Z
---

- AssistantConnector-profiel **`Combi_Machine3`** (machine BOSCHERT26-201, gateway `7.134.41.29:47830` via VPN). Profielnamen max. 16 tekens. Toegevoegd 2026-12-02.
- PLC van die machine: CODESYS-instantie poort 52301 (`CombiLaser_ME2.2.2_V2.29.0.6`), gateway `Gateway_7-134-41-29_1217`, PLC 10.0.0.110.
- HMI-map op de remote PC: `B:\BoschertCNC2` (alleen-lezen), `B:\BoschertCNC2\Output` (lezen/schrijven). Settings in `B:\BoschertCNC2\Settings`.
- Via de gateway komen ook `boschert__GetState`, `boschert__GetCommStruct`, `diagviewer_sources/fetch`, `fs_list/fs_read/fs_stat/fs_roots`, `plc_info`. Die verschijnen pas na een `tools/list_changed` van de connector; de proxy `~/.claude/mcp-servers/agw_proxy.py` moest daarvoor aangepast worden (refresh op aparte thread, 2026-12-02).
- `diagviewer_sources` gaf AccessDenied op `C:\ProgramData\Automotion\DiagViewer` (account van de gateway heeft geen leesrecht); `diagviewer_fetch` met een bekende bronnaam zou wel werken.

Zie ook [[reference_diagviewer-bron-m4020]].
