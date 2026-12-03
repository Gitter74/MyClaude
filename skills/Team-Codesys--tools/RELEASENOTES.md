# Release notes — Team-Codesys--tools

Nieuwste versie bovenaan. CheckUpdates voegt bij elke commit van deze skill een entry toe;
de versie staat in de info-regel onderaan `SKILL.md`.

## 1.0.2 — 2026-11-17 — Matthias Verhooghe
- Exitcodes van lineoutvars/casesteps/unusedvars rechtgezet (exit 2, exit 3 enkel waar het bestaat)
- version-compare: scriptpaden onder scripts/version-compare/, correcte links naar de detailpagina

## 1.0.1 — 2026-11-13 — TG
- library-compare hernoemd naar version-compare: het vergelijkt even goed twee versies van een project
- Scripts naar scripts/version-compare/, referentiebladen naar references/version-compare*.md
- Projectdata uit scripts en referenties gehaald; hardgecodeerde R:\-paden vervangen door het junction-pad onder %USERPROFILE%\.claude\skills

## 1.0.0 — 2026-10-29 — BG
- Start versiebeheer.

## Historiek

Commits van vóór het versiebeheer (uit `git log`), nieuwste eerst.

- 2026-10-29 — AutJefBot — Skills: beschrijvingen van de herwerking + aanpassing aan de native MCP-plugin (`33e73f1`)
- 2026-10-29 — AutJefBot — Skills geherstructureerd: 40 -> 20 skills, minder context per sessie (`a677c1f`)
- 2026-10-23 — Thomas Goemaere — skills werden niet altijd correct gelezen door ongeldige syntax tussen "description" en "when to use" (`1fbd2ed`)
- 2026-08-21 — Thomas Goemaere — documentation error handling lib (`bcef8ca`)
- 2026-08-06 — Thomas Goemaere — Added feedback and skills (`de7da4b`)
- 2026-08-04 — Bart Guns — Line-out-vars update : mogelijkheid om uit te lijnen zonder sorteren (`9cbadfa`)
- 2026-08-04 — Bart Guns — Line-out-vars update (Zie ook lineoutvars.json voor opties) (`f9e77c3`)
- 2026-07-24 — Bart Guns — Update Machine Expert MCP Views Script Command (shortcut naar POUs of visualisaties voor in Machine Expert) (`7489ad1`)
