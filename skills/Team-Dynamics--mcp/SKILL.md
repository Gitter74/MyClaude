---
name: Team-Dynamics--mcp
description: Werken in Dynamics 365 via de Dynamics MCP (server `dynamics`) met je eigen account - uren lezen en juistzetten, supportcases en mails lezen, records aanmaken of wijzigen.
when_to_use: Bij Dynamics, urenregistratie of `mcp__dynamics__*`-tools - uren inschrijven of corrigeren, case opzoeken (CAS-...), mailverloop van een case, "Niet aangemeld", HTTP 403.
---

# Dynamics MCP

De `dynamics`-MCP werkt met de rechten van de aangemelde gebruiker. Installatie en instellingen:
`Programs\Dynamics-MCP\README.md` in AUT_Claude.

## Schrijven

Schrijven gebeurt op afroep: enkel wanneer de gebruiker erom vraagt. Toon vooraf de exacte `pad` en `data` en wacht op het
akkoord van de gebruiker. Lees het record daarna terug en meld wat er nu staat.

`dynamics_schrijven` is begrensd door een allowlist in de server (`SCHRIJFREGELS` in `server.mjs`): eigen urenregels
aanmaken en wijzigen, een vaste lijst casevelden wijzigen, en mails aan een case hangen. Andere tabellen of velden, acties, `$batch` en verwijderen
weigert de server vóór er iets naar Dynamics gaat; de foutmelding noemt wat wel mag. Moet er iets bij, dan gebeurt dat in
`SCHRIJFREGELS`, met akkoord van de gebruiker, niet met een omweg.

## Vaste volgorde

1. `dynamics_status`. Niet aangemeld of verlopen: `dynamics_aanmelden`, en de gebruiker geeft de code zelf in.
2. `dynamics_uren`, `dynamics_cases_zoeken` of `dynamics_case` als die de vraag dekken.
3. `dynamics_velden {tabel, filter}` vóór elke `dynamics_query` op een veld dat je niet net zag. In queries heet een lookup
   `_<naam>_value`.

## Uren

Tabel `msdyn_timeentries`, duur `msdyn_duration` in **minuten**, datum `msdyn_date`.

- **Status** (`msdyn_entrystatus`): Draft 192350000, Approved 192350002, Submitted 192350003.
- **Type** (`msdyn_type`): Work 192350000.
- **Teksten:** `msdyn_description` en `aut_externalcommentscustom`.
- **Lookups:** `msdyn_project`, `msdyn_projectTask` en `aut_caseid` (let op de hoofdletter T). Bij het binden:
  `"msdyn_projectTask@odata.bind": "/msdyn_projecttasks(<guid>)"`.
- **Klantsupport:** project "Support <klant>", taak "Support 2026 Free", met de case erbij.

Een nieuwe regel (POST op `msdyn_timeentries`) heeft genoeg aan datum, duur, type, omschrijving, project en taak: Dynamics
zet zelf de status op Draft en vult eigenaar en resource in met de aangemelde gebruiker. Wijzigen: PATCH op
`msdyn_timeentries(<id>)` met enkel de velden die veranderen. Wissen doet de gebruiker in Dynamics.

Haal project- en taak-GUID's bij voorkeur uit een bestaande urenregel van dezelfde klant via `dynamics_uren`.

## Cases en mails

- **Richting van een mail:** leid ze af uit `sender` en `torecipients`. `directioncode` volgt de mailbox die logde, dus ook
  mails van een Automotion-adres kunnen als inkomend staan.
- **Tijd van een mail:** `actualend`. `createdon` is het logmoment, vaak dagen later.
- **Cc:** het veld `ccrecipients` bestaat niet. Een "interne" mail die de klant aanspreekt had de klant waarschijnlijk in cc.
- **Status:** Resolved of Closed bewijst geen oplossing; in 2025 en op 30-06-2026 zijn veel cases in bulk gesloten. Een case
  met statusreden "Closed" kan ook nog op `statecode` Active staan.
- **Mail aan een case koppelen:** staat de mail nog niet in Dynamics, dan trackt de gebruiker ze zelf in Outlook
  (Dynamics 365-invoegtoepassing → Set Regarding de case → Track). Zo komen de bijlagen mee en toont Outlook "Tracked".
  Zeg welke case, en lees daarna terug. Maak geen mail aan met POST `emails`: die is voor Outlook onzichtbaar
  (geen Message-ID), heeft geen bijlagen en geeft een dubbel zodra iemand ze alsnog trackt. Verwijderen kan de MCP niet.
  Staat de mail al in Dynamics maar aan de verkeerde of geen case: PATCH `emails(<id>)` met enkel
  `regardingobjectid_incident_email@odata.bind`, na akkoord per mail met casenummer en titel erbij.
- **Mails van meerdere cases:** query per case met `_regardingobjectid_value eq <id>`. Filteren op de navigatie
  (`regardingobjectid_incident_email/incidentid ne null`) hangt.

## Rechten

Een 403 komt van Dynamics en hangt af van de rechten van de gebruiker. Gezien op één account (03-11-2026): uren en onkosten
enkel de eigen, verkoop enkel lezen, geen facturen, cases/accounts/contacten/activiteiten org-breed schrijven. Dat kan per
persoon verschillen.

---
*Versie 1.1.0 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
