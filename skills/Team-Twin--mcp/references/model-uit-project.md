# Werkwijze 2 — model uit een ME-project (`twin_from_project`)

1. `twin_from_project {project:"…\\X.project"}`. Dat duurt 2 à 3 min. Hij werkt op een kopie en opent het origineel
   nooit. De ME-versie komt uit de projectnaam (`ME222_`, `ME23_`, `ME26_`), en anders uit de Launcher.
2. Lees het **rapport** voor je genereert:
   - `online`: velden die enkel op de machine bestaan
   - `skipped`: overgeslagen cyclische code
   - `parseFailures`
   - `mpf`: Multipicker-framework, dus de **standaardsettings uit de code**, niet die van de machine
3. Zijn er online-velden, of is het een MPF-project? Stel dan voor de waarden van de machine te lezen, na akkoord:
   `twin_from_project {dump:<eerdere dump>, online:{endpoint, username, password, mode:"all"}}`. Dat vraagt
   `Install.cmd` (node-opcua, in `Programs\TwinMCP\`), en het certificaat `TwinProbe` moet op de controller vertrouwd
   zijn (zie [lmc-opcua.md](lmc-opcua.md)).
4. `generate:true` bouwt het model meteen, met dezelfde `controle` als `twin_generate` (in `model.controle`). Met
   `opcua:"opc.tcp://<ip>:4840"` zet je het adres van de controller. De carrier-uitgang `Collision` krijgt geen PLC-pad
   (het rapport zegt dat); enkel met `collisionPaths:true` schrijft de twin botsingen naar de PLC.

Een project zonder DigitalTwinCommunication-code geeft geen fout, maar een lege spec. Zeg dat dan.
