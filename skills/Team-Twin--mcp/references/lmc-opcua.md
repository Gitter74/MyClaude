# Werkwijze 3 — een model koppelen aan een LMC (fw 1.80) over OPC UA

Alles hier raakt een echte controller: pas na akkoord van de gebruiker (zie de harde regels in SKILL.md).
`scripts\…` staat onder `Programs\TwinMCP\` in AUT_Claude.

Een LMC uit de doos eist **SignAndEncrypt + login**, en vertrouwt geen onbekend clientcertificaat. De generator schrijft
standaard al `SignAndEncrypt`, `Basic256Sha256` en `useCredentials`.

1. Genereer met `opcua:{address:"opc.tcp://<ip>:4840", autoconnect:true}` en de juiste `paths`. Kijk in `controle` dat
   `uitgangen_met_pad` leeg is; anders weigeren `twin_start` (bij autoconnect) en `twin_opcua connect*` het model, en terecht.
2. **Eerste verbinding**: die mislukt met `BadSecurityChecksFailed`. Het certificaat van Twin staat dan in
   `pki/rejected` op de controller.
   - Laat het naar `pki/trusted` zetten met `scripts\lmc-trust-twin-cert.py` via `RunScript` van de CodesysServer-MCP,
     met het project van die controller open (details in stap 7). Of de gebruiker doet het in ME: *OPC UA Server
     Configuration* → *Client certificate management*.
   - Dat is een wijziging op de controller: eerst vragen.
3. **Servercertificaat** vooraf vertrouwen, zodat Twin niets vraagt: `twin_start {model, trustServerCertificate:"<SHA1>"}`.
   - De SHA1 vind je in de bestandsnaam onder `C:\ProgramData\Machine Expert Twin\pki\rejected\certs\`, na één poging
     (of zonder poging: stap 6).
   - **Nooit** het venster "Untrusted Certificate" laten wegklikken: de focus staat op *Yes*.
4. Login:
   - met venster: `twin_start {opcuaCredentials:{username, password}}`
   - zonder venster: `twin_opcua {action:"connect_secure", id:0, username, password, certificateHash:"<SHA1 server>"}`

   De login is de gebruiker die het PLC-programma aan `FC_OpcUaStart` geeft.
5. `twin_opcua {action:"status"}` moet `Connected` geven.
6. Het servercertificaat hoeft niet via een mislukte poging in `pki\rejected` te komen: `D:\Werk\Twin\opcua-probe\cert-sha1.mjs
   opc.tcp://<ip>:4840` haalt het uit de endpointbeschrijving (GetEndpoints, geen sessie) en geeft de SHA1; het .der kan dan
   rechtstreeks in `%ProgramData%\Machine Expert Twin\pki\trusted\certs` als `UaServerCpp@<ip> [<SHA1>].der`, ook terwijl Twin draait.
7. Het clientcertificaat van Twin op de LMC vertrouwen: `scripts\lmc-trust-twin-cert.py` via `RunScript` van de CodesysServer-MCP
   (`execfile(pad, {'DEVICE': '<controller>', 'RESULT': '<txt>'})`), met een kopie van het machineproject open in de LogicBuilder van die
   ME-versie (Launcher: `Launcher.exe open --path=<kopie>`; een bare pad aan LogicBuilderShell start niets) en de controllerkeuze gezet
   met `SetCommunicationSettings {ipAddress}` (de kopie draagt die niet: ze staat in het .opt-bestand). Geen herstart van de LMC nodig.
8. Een cobot in het model volgt de live gewrichten pas als `Power ON` en `Enabled` 1 zijn; die ingangen hebben geen PLC-pad, zet ze
   met `twin_set_input`.

## Fouten

| Fout | Betekenis |
|---|---|
| `BadIdentityTokenRejected` | model op `None`/anoniem, en de server wil een login |
| `BadSecurityChecksFailed` | clientcertificaat nog niet vertrouwd op de controller |
| 500 `CertificateDidNotMatchException` | verkeerde `certificateHash`; het juiste certificaat staat in base64 in `RawData` |
| `Could not connect` na ±2 s | controller niet bereikbaar (netwerk, IP) |

## Paden naar PLC-variabelen

Een pad naar een bibliotheekvariabele is `Application.<Naamruimte>.<GVL>.<var>`, bv. `Application.DTC.GVL_…`. Een
variabele die het programma nergens gebruikt, krijgt geen symbool.
