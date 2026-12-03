# Release notes — Team-Codesys--programming

Nieuwste versie bovenaan. CheckUpdates voegt bij elke commit van deze skill een entry toe;
de versie staat in de info-regel onderaan `SKILL.md`.

## 1.0.2 — 2026-11-20 — SM
- Nieuwe stijlregel: signalen bij voorkeur in de stap van de cyclus schrijven, buiten de CASE enkel wat elke scan moet kloppen; bestaande code hiervoor niet ongevraagd herschrijven.
- Bugfixcommentaar door Claude krijgt de naam of initialen van de gebruiker, nooit 'Claude'; bij twijfel over de naam eerst vragen.
- Nieuw handshakepatroon Request/Granted/Done voor product doorgeven tussen transportunits (pauze, productdata verplaatsen, herstart op data, relais).

## 1.0.1 — 2026-11-05 — SM — ⚠️ GEFORCEERD
- Uitzondering op 'geen getallen in code': tijden (T#…) mogen letterlijk in de code staan.
- Een tijd wordt pas een constante als dezelfde waarde op meerdere plaatsen gebruikt wordt.
- **Geforceerd ondanks tegenstrijdigheid met de vorige versie:**
  - SKILL.md: de harde regel 'Geen getallen in code (enum/constante)' wordt afgezwakt met een uitzondering die tijden (T#…) letterlijk toelaat.
  - references/style-rules.md: de regel 'Geen getallen in code — vervang ze door een enum of constante' wordt afgezwakt: tijden (T#…) mogen letterlijk, en een constante is pas nodig als dezelfde tijd op meerdere plaatsen voorkomt.
- **Reden:** Bewuste uitzondering: een tijd lezen in de code is duidelijker dan een constante die maar op één plek gebruikt wordt.

## 1.0.0 — 2026-10-29 — BG
- Start versiebeheer.

## Historiek

Commits van vóór het versiebeheer (uit `git log`), nieuwste eerst.

- 2026-10-29 — AutJefBot — Skills geherstructureerd: 40 -> 20 skills, minder context per sessie (`a677c1f`)
- 2026-10-13 — Stijn Mannaerts — Projectdata-check bij commit, dump-script en kortere skillbeschrijving (`efa93ea`)
- 2026-10-13 — Stijn Mannaerts — Team-skills aangevuld en ontdaan van projectdata (`58d51a3`)
- 2026-09-21 — Bart Guns — Codesys--programming (`f49f232`)
- 2026-09-18 — Koen Lagrou — Visu-generation skill, visu-builder tool en extra CodesysMCP-feedback (`94d4e29`)
- 2026-08-21 — Thomas Goemaere — documentation error handling lib (`bcef8ca`)
- 2026-07-28 — Simon De Reuck — New skill to use CAA file functions (`c46d3f6`)
- 2026-07-15 — Bart Guns — Update MCP libraries after testing Introduction of a new skills system (`4c8bb25`)
