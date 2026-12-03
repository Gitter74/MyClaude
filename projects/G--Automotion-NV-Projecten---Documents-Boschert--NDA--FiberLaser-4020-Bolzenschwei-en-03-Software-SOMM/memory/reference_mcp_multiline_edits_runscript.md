---
name: reference-mcp-multiline-edits-runscript
description: "Grote CODESYS-blokken multiline bewerken via MCP: ChangeCode faalt op CRLF/multiline; RunScript-output wordt niet gecaptured → schrijf resultaat naar een bestand en Read dat."
metadata: 
  node_type: memory
  type: reference
  originSessionId: 18576fb7-a688-4477-b889-901ade0a5bde
---

Werken met grote POU's (bv. `FB_UserCode;ExecuteCode`, ~190KB) via de CODESYS MCP.

**ChangeCode:**
- Single-line matches werken perfect (ook met tabs — geef de exacte tabs mee).
- **Multiline matches falen**: de opgeslagen code gebruikt CRLF en je kan geen `\r` in de `oldString` typen (LF matcht niet → "oldString not found"). Dus geen multiline delete/replace via ChangeCode.

**GetCode/WriteCode:** blokken >15KB worden door GetCode naar een temp-JSON weggeschreven (niet inline). WriteCode vereist de volledige Code inline → onpraktisch voor 190KB.

**Oplossing voor multiline edits = `RunScript` (IronPython 2.7 in Machine Expert):**
- **Let op:** `_mcp_out`, `_mcp_data` en `print` worden in deze omgeving **niet** teruggegeven (Output blijft ""). Workaround: laat het script zijn resultaat naar een bestand schrijven (`open(path,'w').write(...)`) en lees dat met de Read-tool.
- Object vinden: `o = projects.primary.find('ExecuteCode', True)[0]` (parent = FB_UserCode).
- Tekst lezen: `o.textual_implementation.text` — **gebruikt `\n` (geen CRLF)** intern.
- Tekst zetten: `o.textual_implementation.replace(newtext)` (vervangt volledige body).
- Doe transformaties line-based op de live tekst (`.replace('\r\n','\n').split('\n')`), met anchor-strings i.p.v. absolute regelnummers, en bouw guards in (verwachte counts) vóór je `replace()` aanroept. Verifieer daarna met `Compile` (filter errors) — die tool werkt wél normaal.

Zie [[project_fiber_combi_merge_313xxx]] en de skill `codesys-cmd-tpl-migratie`.
