---
name: Image sizing preference
description: When asked to resize an image "half the size", apply literally (halve pixel dimensions). User prefers compact camera views.
type: feedback
originSessionId: d1aa82ca-aa77-41d4-ba65-96265dbb6439
---
When the user says "make it half the size", halve the current pixel dimensions directly.

**Why:** User confirmed this interpretation for the webcam image on Page_ZwembadPomp (480×360 → 240×180).

**How to apply:** For any image resize request phrased as a fraction ("half", "double", etc.), apply the multiplier to the current explicit pixel values.
