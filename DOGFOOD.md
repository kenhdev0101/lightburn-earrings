# Dogfood record — 2026-08-08

- macOS system Python verified: **3.9.6**.
- LightBurn verified: **2.1.03**.
- `ping` and `status` returned `OK` using the documented UDP ports (outgoing 19840, reply 19841).
- A grouped SVG containing two earrings loaded visibly through `LOADFILE`; LightBurn showed both earring designs and separate black (cut) / blue (engrave) layers. The SVG was independently verified to contain two top-level groups; LightBurn group selection behavior still needs a manual UI check.
- LightBurn opened a **Save Project** modal after the SVG load and did not return a UDP acknowledgment before the CLI timeout. The CLI reports this particular case as dispatched but unacknowledged, with a possible-modal explanation; it remains a nonzero result until confirmed.
- macOS denied synthetic Escape, so the modal was left for the user to dismiss.
- `IMPORT` / append returned `OK` and visibly preserved the existing earrings while adding a distinct, individually selectable triangle on the black cut layer.
- The Y-axis correction kept the triangle on-bed, but LightBurn normalized the minimal SVG canvas: the requested absolute coordinates were not preserved. Profile-aware full-bed canvas dimensions remain a follow-up before absolute placement can be considered reliable.

## Append trial

- `IMPORT` returned `OK`, but the first 16 mm stud SVG circle centered at source `x=90,y=30` appeared at LightBurn `X=90,Y=-30`, off-bed. This confirmed LightBurn flips imported SVG Y coordinates.
- The SVG writer now emits an editable per-earring `scale(1,-1)` transform plus millimetre bounds/viewBox. Corrected append verification is pending.
