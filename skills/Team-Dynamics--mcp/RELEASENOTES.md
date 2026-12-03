# Release notes — Team-Dynamics--mcp

Nieuwste versie bovenaan. CheckUpdates voegt bij elke commit van deze skill een entry toe;
de versie staat in de info-regel onderaan `SKILL.md`.

## 1.1.0 — 2026-11-09 — Matthias Verhooghe
- Mails aan een case koppelen, telkens na akkoord per mail. Een mail die nog niet in Dynamics staat, trackt de gebruiker
  in Outlook; zelf aanmaken via POST `emails` gaf onzichtbare records zonder bijlagen (proef 09-11 op CAS-01517).

## 1.0.1 — 2026-11-09 — Matthias Verhooghe
- Schrijven volgt de allowlist van de Dynamics MCP 0.3: enkel eigen urenregels en een vaste lijst casevelden; acties, `$batch` en verwijderen weigert de server.

## 1.0.0 — 2026-11-06 — Matthias Verhooghe
- Eerste versie: werken in Dynamics 365 via de Dynamics MCP met je eigen account, schrijven op afroep.
