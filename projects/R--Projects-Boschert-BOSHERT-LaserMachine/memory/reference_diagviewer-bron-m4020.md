---
name: reference-diagviewer-bron-m4020
description: "Logs van BoschertCNC (Program.Log) staan in de lokale DiagViewer, connection \"local\", bron \"m4020\" (niet \"realtime\")"
metadata:
  node_type: memory
  type: reference
  originSessionId: db10f57d-3cb9-4972-a898-04f6d26e2e04
  modified: 2026-11-03T16:10:48.082Z
---

De logregels van de HMI (`Program.Log.Add`) lees je uit de lokale DiagViewer: `mcp__diagviewer__fetch_diagviewer_data` met `connection: "local"` en `source: "m4020"`.

**Why:** `realtime` gaf 0 records en `get_diagviewer_sources` op local faalt (Lucene-map ontbreekt), dus de bronnaam moet bekend zijn; de gebruiker gaf hem op. Zelf een HTTP-listener op poort 5000 opzetten of de app sluiten om het logbestand te krijgen is niet nodig.

**How to apply:** tijdstippen zijn UTC (Brussel winter = lokaal - 1u, zomer - 2u). Gebruik geen andere bronnaam te gokken.
