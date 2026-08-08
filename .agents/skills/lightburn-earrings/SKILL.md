---
name: lightburn-earrings
description: Safely create and organize editable LightBurn earring projects using the local lightburn-earrings CLI.
---

# LightBurn Earring Workflow

Use this local skill when a maker asks to turn earring mockups into LightBurn work. Locate the CLI by trying `lightburn-earrings`, then `~/Library/Application Support/LightBurnEarrings/bin/lightburn-earrings`; for a repo checkout use `python3 -m lightburn_earrings.cli` with `PYTHONPATH=<repo>/src`.

1. Create or open the canonical `.lbear` project.
2. Create/list the **whole earring design first**. Only then add or list its anatomy shapes (hook hole, body, cut-outs, engraved detail). Keep names clear.
3. Model cutting and engraving as `cut` / `engrave` operations; do not bury them in style notes.
4. Convert structured mockups with `mockup`, or use `add-earring` followed by `add-shape` for explicit anatomy. Use `edit-shape` and `delete-shape` by earring plus anatomy name/ID for follow-up changes.
5. Run `validate --json` before every `build`. On a failure, use `guide repair` and `repair-scaffold` with the returned `LBE` diagnostic. Collect the profile checksum, LightBurn version and reproducible command in evidence; do not ask a nontechnical user to diagnose XML or controller quirks.
6. Build grouped SVG for the reliable handoff: LightBurn imports it as individually editable vector anatomy objects inside earring groups. Retain `.lbear` as source of truth. `.lbrn2` is experimental only because its schema is unpublished.
7. Use `open` (LOADFILE) for a new document or `append` (IMPORT) for the current document. If `open` returns `possible_modal: true`, LightBurn may be awaiting a Save Project response for the old document: have the user dismiss that dialog, then run `ping`; treat it as unacknowledged and do not claim success. Tell the user to verify each editable object, then use Preview and Frame. Never invoke `START`, Send, machine upload, jog, or any laser-running action.

Prefer `--json` when another tool/agent consumes output (it is accepted before or after the command). Explain the validation result in maker language.
