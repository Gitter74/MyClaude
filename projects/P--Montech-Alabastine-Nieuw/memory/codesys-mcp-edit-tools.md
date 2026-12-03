---
name: codesys-mcp-edit-tools
description: In deze CODESYS-MCP-server faalt ChangeCode altijd; gebruik WriteCode/CreateCode (CreateCode vereist uitloggen van de PLC)
metadata: 
  node_type: memory
  type: reference
  originSessionId: d124b827-ab16-4edd-bfcc-68ba6b6d3465
---

In de MachineExpert-MCP-server van dit project (Pecker_ME22_*) faalt `mcp__CodesysServer__ChangeCode` systematisch met "An error occurred invoking 'ChangeCode'." — zowel online als offline, voor POU's én acties. Niet blijven proberen.

**Werkt wel:**
- `WriteCode` om bestaande blokken te wijzigen (ook terwijl online; wijziging staat dan in de broncode, pas actief na download/online-change die de gebruiker zelf doet). Voor een ACTION moet je `Type:"ACTION"` meegeven; voor een POU (PROGRAM/FB) niet.
- `CreateCode` om nieuwe objecten (acties/methodes/POU's) aan te maken — **maar enkel wanneer de PLC NIET ingelogd is**. Online geeft het: "Cannot add an object because it affects a device you are currently logged into." → vraag de gebruiker eerst uit te loggen.

**Lezen:** `ReadVariables` splitst de variabelenlijst op komma's, dus multidim-array-indexen (`arr[1,1]`, `Cycle[1,1,2]`) kunnen niet gelezen worden (ook `[1][1]` niet), en hele arrays auto-expanden geeft "not a literal type". Lees enkel scalairen / single-dim elementen; gebruik desnoods single-dim spiegelvariabelen.

**GetCode op de 2.1-build (Pecker_ME21_*):** `GetCode` faalt voor POU-/object-nodes (PROGRAM, FUNCTION_BLOCK, FUNCTION, **DUT**, **GVL**) met `MissingMethodException` in `PopulateExcludeFromBuild` → `get_ExtendedScriptObject`. **Werkt wel** voor ACTIONS en METHODS (target met `Parent;Naam` of gewoon `Naam`). Gevolg: je kan FB-/PRG-bodies en struct/GVL-declaraties niet lezen — reconstrueer de werking via leesbare acties/methodes + runtime (`ReadVariables`).

**Betrouwbare workaround voor lezen ÉN schrijven op de 2.1-build (juni 2026, Pecker_ME21_20):** `RunScript` **voert wel correct uit** maar geeft géén output terug — zowel `_mcp_out` als `_mcp_data` komen leeg terug (Output: ""). Oplossing: laat het IronPython-script zijn resultaat naar een bestand op schijf schrijven (`open(r'...scratchpad\dump.txt','w').write(txt.encode('utf-8'))`) en lees dat met de Read-tool. Zo kan je FB-bodies dumpen (node zoeken op naam → `node.textual_implementation.text` / `node.textual_declaration.text`) én bewerken. Dit omzeilt de kapotte GetCode/WriteCode-JSON-route volledig. `FindInCode`/`Compile`/`SaveProject` werken normaal. Let op: CODESYS normaliseert regeleindes, dus verifieer een toegepaste edit door de regio terug te dumpen i.p.v. op `\r\n` te matchen.

**`ScriptTextDocument` API (juni 2026):** `dir()` geeft o.a. `text`, `get_text`, `get_line`, `length`, `linecount`, `insert`, `remove`, `replace`, `replace_line`, `append`. `replace` is `(offset, length, text)` — NIET `replace(volledige_tekst)`. Hele body overschrijven: `doc.replace(0, doc.length, nt)`. Punt-splice: zoek substring in Python (`t=doc.text; i=t.find(old)`), `doc.replace(i, len(old), new)`. Schrijf met `codecs.open(...,'utf-8')` (anders `'ascii' codec can't encode` op é/ë). MCP `ChangeCode` faalt hier bovendien met "oldString not found" door whitespace-mismatch (tabs vs spaties) — gebruik liever de Python-splice.

Zie ook [[pecker-spider-cyclus-pauzeren]].
