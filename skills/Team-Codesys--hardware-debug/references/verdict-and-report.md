# Verdict, report, and logging for next time

In the investigation file ([[Team-Codesys--debug-session]] → references/investigating.md):
- a **timeline per event** with the source and clock of each line, first line marked;
- the **verdict per event**, each claim verified / inferred, and what would prove it;
- the **live snapshot** as "state now", never "state then";
- **what to check on site**: which supply/fuse/island, Sercos cabling and ports, LEDs, the drawings;
- a **status table per reported item** so the customer reply follows from it.

Repeated drops in a short time point to a supply or wiring problem that will come back — say so.

If the fault left no trace in the application (no IO-check FB on that PLC, status channels unmapped or unused), propose —
as a plan for the next download — an IO-check FB that raises a message per module/power slice **and** logs, under one
searchable header, every change of the warning bits and the supply current/voltage. Check an existing copy of such an FB
before porting it: a registration loop without `EXIT` silently registers only the first power slice.
