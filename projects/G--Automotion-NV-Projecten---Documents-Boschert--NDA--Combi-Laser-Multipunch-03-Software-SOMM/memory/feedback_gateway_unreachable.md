---
name: feedback-gateway-unreachable
description: "Boschert remote sessions - if AssistantGateway is unreachable, tell the user immediately before doing other analysis"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 41e6e5f0-d326-4c2b-bb11-6f9623510f68
  modified: 2026-12-03T07:54:31.234Z
---

When working remotely on a Boschert machine via AssistantGateway (e.g. profile Combi_Machine3, 7.134.41.29:47830) and `gateway_status` reports unreachable, inform the user **immediately** (first thing, stop and wait) so they can check VPN / "Remote assistance on" at the machine. Don't continue with offline code analysis first.

**Why:** On 2026-12-03 I did a long offline code comparison while the gateway was down; the user only needed to switch remote assistance on, which would have given live data right away.

**How to apply:** connect_machine → gateway_status (or first tool call). If unreachable: one short message to the user asking to check VPN/remote assistance, then wait for the answer.
