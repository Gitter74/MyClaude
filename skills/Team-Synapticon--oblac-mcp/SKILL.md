---
name: Team-Synapticon--oblac-mcp
description: Meekijken in een Synapticon-drive (ACTILINK-S, SOMANET) via de OBLAC MCP (server `oblac`) terwijl OBLAC Drives verbonden is — enkel lezen - status, parameters, traces, drivefouten en problem reports.
when_to_use: Bij OBLAC Drives of `mcp__oblac__*`-tools — statusword lezen, trace nemen, problem report, drive in fout, komt de PLC-sturing aan; 0x7500 CyclicHb, 0x6320 UsOvf, time-out of trage trace.
---

# OBLAC MCP

De `oblac`-MCP kijkt mee via de **Motion Master die OBLAC Drives zelf start** (127.0.0.1:63524/63525). Hij leest
enkel. Installatie en instellingen: `Programs\OBLAC-MCP\README.md` in AUT_Claude.

## Harde regels

- **Enkel lezen.** Deze MCP schrijft niets en beweegt niets. Een parameter wijzigen, een fout resetten of bewegen
  gaat **nooit via deze MCP**, maar via een andere weg: de gebruiker in OBLAC Drives, of de PLC. Wordt er bewogen,
  dan altijd pas na akkoord van de gebruiker (afstand, snelheid, versnelling, eindtoestand).
- **Nooit een eigen Motion Master of SPoE-verbinding** naast OBLAC: de drive neemt er maar één aan.
- **De HTTP-API op poort 63526 niet gebruiken**: geen authenticatie, quick stop en factory reset zijn gewone GET's.
- **Staat `pdoMode` op `control` en stuurt er een PLC?** Meld het meteen: OBLAC heeft dan de PDO-besturing overgenomen
  zonder dat de PLC het merkt. Zolang een PLC stuurt, hoort OBLAC op *Monitor data*.

## Vaste volgorde

1. `oblac_status` — PDO-modus, drives, CiA 402-toestand, veldbus.
2. `oblac_read {ids}` voor gerichte waarden; `oblac_parameters {zoek}` om een object te vinden (naam, groep of id).
3. `oblac_trace {kanalen, duur_s}` voor het verloop in de tijd (max. 60 s; CSV in `OBLAC_TRACE_DIR`).

## Wat je wel en niet ziet

- **In Monitor data zie je niet wat de PLC cyclisch stuurt.** 0x6040 (Controlword), 0x6060 (Modes of operation) en
  0x607A (Target position) bleven op 0 terwijl de PLC de drive liet bewegen — in de MCP, in de Playground van OBLAC én in
  een problem report. Gebruik de reactie van de drive: 0x6041 (Statusword), 0x6061 (Mode display), 0x6064, 0x606C.
  Wat de PLC stuurt, lees je in de PLC. *(Gemeten over EtherNet/IP, fw 5.6.5.)*
- **Wat de PLC acyclisch schrijft** (bv. 0x6081/0x6083/0x6084) zie je wel. Een PLC die ze schrijft, overschrijft wat in
  OBLAC bewaard staat.
- **Een drivefout** lees je met `oblac_read` op **0x603F** (code) en **0x203F:01** (korte naam). Het systeemlog
  (`oblac_log`) is de hostkant en bevat geen drivefouten.
- **Het devicelog** (wanneer ging de drive in fout, wanneer kwam een reset aan) zit in een problem report:
  `oblac_report {pad, bestand: "logging_curr"}`.

## Gekende fouten en wat ze betekenen

- **0x7500 CyclicHb** — de master stuurt geen PDO's binnen 100 ms. Verwacht bij elke opstart van een drive op een veldbus
  zolang de PLC nog niet verbonden is. Wist pas bij een fault reset als **flank** (bit 7 van 0 naar 1) met de verbinding
  actief; een PLC die bit 7 al hoog houdt, wist hem niet.
- **0x6320 UsOvf…** — overloop bij het omrekenen naar gebruikerseenheden, meestal na een wijziging van de feed constant
  (0x6092). De korte naam in 0x203F:01 zegt welk object (bv. UsOvfP07 = 0x607A, UsOvfV18 = 0x2012:4).

## Als een tool niet antwoordt

- Na een herstart van OBLAC probeert de MCP zelf één keer opnieuw. Meldt hij daarna nog een time-out, dan antwoordt
  Motion Master zelf niet: vraag de gebruiker OBLAC te herstarten (dat herstart ook Motion Master).
- **OBLAC toont "No devices attached" en de drive antwoordt wel op ping?** Dan is SPoE weggevallen (TCP 8080 blijft dicht)
  en komt het pas terug na een power cycle van de drive. Op een laptop gebeurde dat vaak vlak na het uittrekken van de
  lader. Vraag de gebruiker de drive uit en aan te zetten; een herstart van OBLAC volstaat dan niet.
- **Trace-tempo:** in Control devices ±870 Hz bij een vers gestarte OBLAC; zakt het fors, OBLAC herstarten. In Monitor
  data wisselend (15–30 Hz bij stilstand, ±800 Hz tijdens een beweging vanuit de PLC).

---
*Versie 1.0.1 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
