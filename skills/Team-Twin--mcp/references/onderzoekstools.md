# Onderzoekstools en de MCP buiten Claude om

## Onderzoekstools

`twin_motor_inspect/invoke/set` en `twin_assembly_inspect/invoke/set` lezen en zetten via reflectie, ook niet-publieke
leden. Ze zijn bedoeld om uit te zoeken hoe een Twin-object werkt, niet voor gewone bediening.

- `Assembly.Move(Vector3)` verplaatst de assembly zelf. Een Vector3-argument geef je sinds laag2-0.12 als `"(x,y,z)"` of als drie
  losse getallen; laag 2 probeert elke overload en noemt ze in de fout als niets past. `twin_assembly_set` neemt een
  Vector3-eigenschap ook als `"(x,y,z)"`.
- Op een P4 geeft `GetGripperPosition()` de positie in m ten opzichte van de robotvoet, lokaal.
- `twin_mesh_info` werkt enkel op de mesh-id van een assembly zelf (een as, een band); op een lichaam (balk, CAD) geeft Twin
  404 en verwijst de MCP naar `twin_assembly_inspect`. De crash van 22-10-2026 op zo'n lichaam was op 30-10 niet te herhalen.
- `twin_assembly_inspect` zoekt sinds laag2-0.8 ook diep in een Kinematization-boom op naam (bv. "Pusher plaat"). Oudere
  modellen (0.7) kennen enkel het hoogste niveau; daar ga je met een pad door de kinderen, bv. `Assemblies.6.Assemblies.0.…Position`.
  Een `Vector3` komt sinds laag2-0.12 terug als `{x, y, z}` (bij `inspect` en in `args`); in oudere modellen als `fields` (`Vector3.X/Y/Z`).
- `twin_l2 {method, path}` bereikt elk eindpunt van het script, ook een nieuw waarvoor de lopende sessie de tool nog niet
  kent. Zonder `path` geeft het de lijst van eindpunten van het geladen model. Spaties in namen mogen gewoon in het pad.

## Buiten Claude om

`node Programs\TwinMCP\mcp-call.mjs <tool> '<json>'` roept één tool aan. Met `--script reeks.json`
(`[{"tool":…,"args":{…},"sleep":s}]`) voer je een hele reeks uit in één serverproces. Dat is handig om te testen na
een wijziging, want een lopende Claude-sessie laadt de server enkel bij de start. Vanuit PowerShell 5.1 gaan
JSON-aanhalingstekens in een argument verloren: gebruik dan altijd `--script`.
