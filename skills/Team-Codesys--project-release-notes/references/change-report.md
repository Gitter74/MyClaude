# Wat het change report vergelijkt — en wat niet

## Instellingen zijn geen code

Sinds 2026-08-12 dumpt de snapshot ook wat als **instelling** in de boom zit, en krijgt dat een
eigen sectie bovenaan het report, vóór de codediffs:

- **Task configuration** — per taak prioriteit, interval, watchdog en de POU-calls in
  uitvoeringsvolgorde. Intervallen staan canoniek in ms, want ME geeft ze door elkaar als `25`
  (met `interval_unit`) en als `t#100ms`; zonder canoniseren leest een andere notatie als een
  gewijzigde cyclustijd.
- **Device settings and I/O mapping** — per device de identificatie (type/id/versie), elke
  parameterwaarde als `[id] naam = waarde` en de gemapte kanalen als `-> %adres := variabele`.

Aanleiding: een release van een machineproject wijzigde de sercos-taak van 10 naar 25 ms en niets
anders, en het report meldde toen "geen functionele wijziging". Reken erop dat dit soort release bestaat.

**Noem altijd bij welke controller een instelling hoort.** Een project met twee controllers heeft vaak
dezelfde taaknamen op beide, dus "de sercos-taak staat op 25 ms" is onvolledig. Elke hunk in het report
begint daarom met zijn sectiekop (`in: /<controller>/… > Sercos`); neem die informatie over in de
notes, met een tabel als de waarden per controller verschillen.

Twee dingen om te weten bij het lezen: een ingevoegde I/O-module verschuift alle adressen erachter,
dus dan is een lange devicediff normaal (het report kapt af op 400 regels en zegt dat ook). En
parameters zonder waarde, default én mapping staan er niet in — dat zijn containers en
online-only diagnosewaarden, leeg in een offline project.

## Wat het change report nog niet ziet

- de inhoud van de tekstlijsten, dus de vertalingen — **bewust**, want tegen vertaalde tekst
  vergelijken we niet (zie [[Team-Translation--overview]]);
- de symbol configuration;
- visualisaties worden wel vergeleken, maar niet regel per regel weergegeven (`--full-visu`
  forceert dat).

Wat het wél goed doet: objecten toegevoegd / verwijderd / hernoemd / verplaatst, elke code- en
declaratiewijziging, de library-referenties, de taakconfiguratie en de deviceparameters.
