---
name: assistantgateway-proxy
description: Global MCP server AssistantGateway is a self-built Python proxy so the machine (connector profile) is chosen in-session via connect_machine
metadata:
  node_type: memory
  type: project
  originSessionId: 2c44b13f-1a9e-4ffa-87fc-9f725b812e60
  modified: 2026-12-02T15:15:30.734Z
---

Global MCP `AssistantGateway` (user scope) = `C:\Python311\python.exe -I C:\Users\bart\.claude\mcp-servers\agw_proxy.py` (built 2026-12-02). It wraps `G:\AUT_AssistantConnector\AssistantConnector.exe serve <profile> --no-tray` and exposes list_machines / connect_machine / disconnect_machine plus the connector's tools (plc_read, plc_search, gateway_status, ...).

**Why:** Bart wants to pick the machine by name inside a Claude session, not through an env var or a fixed `serve machine1` config.
**How to apply:** for machine access, call connect_machine with the profile name first; new machines need `AssistantConnector add <profile> "<pairing>" --host <ip>` before they can be connected.
