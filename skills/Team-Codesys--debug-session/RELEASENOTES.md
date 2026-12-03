# Release notes — Team-Codesys--debug-session

Nieuwste versie bovenaan. CheckUpdates voegt bij elke commit van deze skill een entry toe;
de versie staat in de info-regel onderaan `SKILL.md`.

## 1.0.4 — 2026-11-30 — Matthias Verhooghe
- dump_full.py geeft elk object nu een eigen dumpbestand: objecten op het hoogste niveau (controller, Library Manager, POU-mappen) kregen vroeger allemaal een leeg pad en kwamen samen in één bestand terecht. Nu krijgen ze '/' + hun naam als pad.
- Is een pad al bezet (bv. twee controllers met dezelfde onderliggende objecten, of drives met dezelfde naam onder twee objecten), dan wordt het volledige pad gebruikt en zo nodig de GUID. Gewone paden blijven gelijk, zodat nieuwe dumps vergelijkbaar blijven met oudere. Getest op een machineproject van 2187 objecten: alle oude paden en tekstbestanden identiek, 82 native objecten die vroeger overschreven werden nu apart.

## 1.0.3 — 2026-11-20 — SM — ⚠️ GEFORCEERD
- Nieuwe werkwijze om twee branches samen te voegen: volledige dump met grafische objecten (dump_full.py), vergelijking in drie richtingen per object (diff3.py) en regels voor conflicten, ruis in de XML en de controle achteraf.
- Harde regel 1 versoepeld: enkel wat later nodig is (documentatie, bewijs, herbruikbare scripts) moet in de debugmap, tijdelijke en grote tussenbestanden mogen naar een lokale tempmap.
- Verwijzingen naar code altijd als POU.Methode, regel N zoals ME telt, en bij de start nagaan of de projectnaam klopt en hoe ver het lezen van de code staat.
- **Geforceerd ondanks tegenstrijdigheid met de vorige versie:** SKILL.md: harde regel 1 ('alle bestanden in de debugmap, ook scratch en exports') is afgezwakt; tijdelijke bestanden en ruwe exports mogen nu naar een lokale tempmap.
- **Reden:** Bewust versoepeld na overleg met Stijn: in de debugmap hoort wat later nodig is (documentatie, bewijs, herbruikbare scripts). Tijdelijke en grote tussenbestanden (scratch, ruwe exports die enkel verwerkt worden, bv. de XML van dump_full.py) mogen naar een lokale tempmap.

## 1.0.2 — 2026-11-05 — SM
- Oudere debugmap zonder 00_Tracker.md: bij de start wordt 00_PendingDownload.md weer gelezen tot de map gemigreerd is.
- status.py stopt niet meer met een fout zonder tracker of zonder map investigations, maar zegt waar de open punten staan.

## 1.0.1 — 2026-11-05 — SM — ⚠️ GEFORCEERD
- Eén tracker (00_Tracker.md) met vaste statuswoorden en targets vervangt 00_PendingDownload.md; statusvragen worden enkel beantwoord vanuit de uitvoer van tools\status.py.
- Nieuw: tracker.md (gebruik, scope vóór een download, migratie van oudere mappen) en het script status.py; start, codewijziging en download verwijzen ernaar.
- Geen herinneringen meer om op te slaan; een klantantwoord vermeldt de contactpersoon die de gebruiker noemt, en klantbestanden krijgen opgekuiste documenteigenschappen.
- **Geforceerd ondanks tegenstrijdigheid met de vorige versie:**
  - references/changing-code.md: REMOTE zegt dat wijzigingen die een download nodig hebben samen bij de downloadvoorbereiding worden doorgevoerd, na het herlezen van de POU's in de dan geladen versie; NIEUW laat ze ook vroeger toe als de gebruiker ze in de komende download wil, en dan geldt het herlezen niet meer.
  - references/folder-setup.md en SKILL.md: bij de start van een bestaande map wordt 00_PendingDownload.md niet meer gelezen; in een oudere map zonder 00_Tracker.md waar de gebruiker de migratie weigert, worden de openstaande downloadwijzigingen dus niet meer bekeken (status.py stopt daar met een fout omdat 00_Tracker.md ontbreekt).
- **Reden:** Bewuste afspraak: de gebruiker beslist wat in de komende download gaat; de tracker houdt bij wat erin zit.

## 1.0.0 — 2026-10-29 — BG
- Start versiebeheer.

## Historiek

Commits van vóór het versiebeheer (uit `git log`), nieuwste eerst.

- 2026-10-29 — AutJefBot — Skills geherstructureerd: 40 -> 20 skills, minder context per sessie (`a677c1f`)
- 2026-10-14 — Stijn Mannaerts — DiagViewer MCP: verbindingen via MCP-tools, meerdere DiagViewers tegelijk (`96ad576`)
- 2026-10-13 — Stijn Mannaerts — Projectdata-check bij commit, dump-script en kortere skillbeschrijving (`efa93ea`)
- 2026-10-13 — Stijn Mannaerts — Debug-session: sessie-instellingen per debugmap (`17d7729`)
- 2026-10-13 — Stijn Mannaerts — Debug-session en project-framework van Personal naar Team (`9acac6d`)
