# Een libupdate in een project

Regels uit een libupdate in een machineproject met twee controllers (2026-08-12), elk met bloed betaald:

1. **Begin met een nulmeting van de build, en bouw élk target apart.** Compileer **vóór** je iets
   aanpast — zonder dat weet je achteraf niet of de fouten van jou zijn of er al stonden. De
   MCP-tool `Compile` bouwde bij die update altijd de eerste controller, ook als je de actieve
   applicatie omzette (gemeten 2026-08-12: de header bleef `Build started: Application:
   <eerste controller>.Application` terwijl de tweede actief was). `Compile` kent intussen de parameter
   `application` (`'Controller.Application'` of de controllernaam; zie [[Team-Codesys--mcp]]): bouw
   daarmee elk target apart, met `rebuild=true` voor een volledige build, en controleer hoe dan ook in
   de buildheader welk target gebouwd werd. Terugval via het objectmodel:

   ```python
   for app in <alle objecten met is_application>:
       app.build()                     # ook rebuild(), clean(), generate_code() bestaan
       errs = system.get_message_objects('97f48d64-a2a3-4856-b640-75c046e37ea9', Severity.Error)
   ```

   De regel `------ Build started: Application: <naam> -------` uit `system.get_messages(<build-cat>)`
   is je bewijs welk target je gebouwd hebt. Zet je toch de actieve applicatie om, dan werkt
   `projects.primary.active_application = <app>` (controleer met `.guid`).
2. **Wijzig de versie in plaats — nooit verwijderen en opnieuw toevoegen.** `remove_library` +
   `add_library` zet elke library-parameter (GPL) terug op default; gemeten op een machineproject: alle 17 waarden
   naar `None`. Die GPL's dimensioneren arrays en stemmen gedrag af, en géén codediff toont het.
   `UpdateLibraryVersion` (MCP) wijzigt wél in plaats. Terugzetten uit een opname werkt, maar alleen voor
   waarden die de API laat zien — en die lijst is incompleet.
3. **Bewijs de GPL's vóór/na, en doe dat met twee ME-exports.** Exporteer in ME **vóór** de update de
   library parameters (Library Manager van het controller-device > Library Parameters > export) en
   **na** de update opnieuw, en vergelijk offline:

   ```
   python "%USERPROFILE%\.claude\skills\Team-Codesys--tools\scripts\version-compare\me_gpl.py" diff <GPL-voor> <GPL-na>
   ```

   Dat is het enige dat een **gewijzigde default** vindt. ME bewaart in het project namelijk alleen
   waarden die van de default afwijken, dus verandert een default in de nieuwe lib, dan verandert de
   machine terwijl er in het project niets wijzigt — het change report en de native export zien dan aan
   beide kanten niets. Waarden die je wil vastzetten pin je met `me_gpl.py apply` (schrijft ze expliciet
   in het project en leest elke waarde terug ter controle). De snapshot dumpt daarnaast de opgeslagen
   waarden, zodat het change report een verschuiving in wat wél opgeslagen is meteen toont.
4. **Eén controller ≠ het project.** Kijk in welke manager een lib zit voor je hem bijwerkt: een project
   met twee controllers heeft er drie (per controller + de gedeelde pool onder POU). `GetLibraries` toont ze alle drie;
   `UpdateLibraryVersion` werkt standaard op elke manager die de lib bevat en rapporteert per manager —
   beperk met `libraryManager` (bv. de controllernaam) als maar één manager mag wijzigen.
5. **Sla niet op bij een rode build.** Zet zo'n tussentoestand desnoods apart weg met `save_as` in
   `_Backups\`, zodat het werkbestand schoon blijft en iemand er wel in kan kijken.
