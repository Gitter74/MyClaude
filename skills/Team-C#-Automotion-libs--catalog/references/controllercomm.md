# ControllerComm

De onderste laag, geschreven in **VB.NET**. Levert `class_ControllerCommunication` —
het object dat PD3Control gebruikt en dat een machineprogramma doorkrijgt via
`OnCommunicationReinitialisation`.

Bevat verder `class_ModbusTCPIP`, `SocketConnection`, `DataValue`,
`DiagnosticsData` / `ChannelDiagnosticData`, en `enumReadType` / `enumWriteType`.
De deelbestanden splitsen datatypeconversie, diagnose, laden/opslaan, logging en
structuren.

> Dit is de enige VB.NET-library in de set. Wijzigingen hier raken elke machine, en de
> Modbus-adressering is waar de `SOMM_*`-blokken uiteindelijk op uitkomen.
