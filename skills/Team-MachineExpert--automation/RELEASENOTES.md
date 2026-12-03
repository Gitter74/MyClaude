# Release notes — Team-MachineExpert--automation

Nieuwste versie bovenaan. CheckUpdates voegt bij elke commit van deze skill een entry toe;
de versie staat in de info-regel onderaan `SKILL.md`.

## 1.0.3 — 2026-11-17 — Matthias Verhooghe
- installer-repair: Python vereist; eerst --dry-run tonen en akkoord vragen, dan pas herstellen

## 1.0.2 — 2026-11-13 — TG
- Verwijzing volgt de hernoeming library-compare -> version-compare

## 1.0.1 — 2026-11-09 — BG
- Nieuwe route: een (oudere) ME-versie van een offline medium naast de andere installeren via de installer-CLI (`references/side-by-side-install.md`, `scripts/Install-MEVersion.ps1`); gebruikt voor V1.2 en V2.0.

## 1.0.0 — 2026-10-29 — BG
- Start versiebeheer.

## Historiek

Commits van vóór het versiebeheer (uit `git log`), nieuwste eerst.

- 2026-10-29 — AutJefBot — Skills: beschrijvingen van de herwerking + aanpassing aan de native MCP-plugin (`33e73f1`)
- 2026-10-29 — AutJefBot — Skills geherstructureerd: 40 -> 20 skills, minder context per sessie (`a677c1f`)
- 2026-10-23 — AutJefBot — Skill to let Claude open Machine Expert autonomously (so he can do a lot of tests himself) (`2b7e49e`)
- 2026-09-14 — Thomas Goemaere — Headless gebruik van ME (`7d52003`)
- 2026-08-19 — Jonas Guns — A skill added to fix lost Machine Expert versions in the Schneider Electric Software Installer. When a version is indicated as not installed in the Schneider Electric Software Installer, it is not possible to install add-ons to this version. (`4312fa2`)
