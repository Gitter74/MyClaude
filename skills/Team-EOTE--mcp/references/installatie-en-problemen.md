# EOTE MCP — installatie en problemen

Hoort bij [[Team-EOTE--mcp]].

Installatie en updates: `Programs\EoteMCP\Install.bat` in AUT_Claude (README ernaast). Werkt
enkel met EOTE **4.4.20.x**.

## Werkt de MCP niet?

| Symptoom | Oorzaak / oplossing |
|---|---|
| Geen `mcp__eote__*`-tools | `eote` staat niet in `.mcp.json` of de user-config; zie `Programs\EoteMCP\.mcp.json`. Daarna `/mcp`. |
| `/mcp`: eote failed | Server niet geïnstalleerd (`Install.bat`) of .NET 8 runtime ontbreekt. |
| `ListInstances` leeg / `no_instance` | EOTE draait niet, plugin niet geïnstalleerd, of statusvenster op *Stopped* → *Start*. |
| Statusvenster "Unsupported EOTE" | Andere versie dan 4.4.20.x: enkel `ListInstances` werkt. |
