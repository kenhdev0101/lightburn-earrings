# LightBurn Earrings

`lightburn-earrings` is a small, local macOS-first CLI for turning structured earring mockups into organized LightBurn projects. It is intended for a ChatGPT/Codex agent working alongside a LightBurn-fluent maker, not for controlling a laser.

## Safety boundary

The tool **never sends `START`**, machine commands, or uploads machine files. `open` sends only LightBurn's documented localhost `LOADFILE` UDP command. In LightBurn, inspect the result, use **Preview**, and **Frame** with the real material before any manual laser action.

## Install (local clone)

Requires Python 3.9+ already present on macOS:

```zsh
python3 -m pip install --user .
lightburn-earrings --help
```

There are no runtime dependencies beyond Python's standard library. `scripts/install-macos.sh --dry-run` shows the combined CLI/two-skill install without changing anything. The default install copies the runtime into `~/Library/Application Support/LightBurnEarrings` and complete companion skill directories (including their UI metadata) into `~/.agents/skills/`; `--uninstall` removes those exact paths, including the fixed source clone at `~/Library/Application Support/LightBurnEarrings/source`.

## Give your agent this GitHub URL

After publishing this standalone repository to GitHub, give your agent its HTTPS URL and this prompt (replace the URL):

```text
Use the lightburn-earrings-setup skill to safely inspect and install https://github.com/OWNER/lightburn-earrings. Show the dry-run writes first; install only after I confirm.
```

The setup skill requires a GitHub HTTPS URL, clones only to `~/Library/Application Support/LightBurnEarrings/source`, and does not require a GitHub plugin. It checks an existing clone's origin and cleanliness before a fast-forward-only update; it will not overwrite an arbitrary folder or a dirty clone.

### Manual clone and setup

```zsh
git clone https://github.com/OWNER/lightburn-earrings "$HOME/Library/Application Support/LightBurnEarrings/source"
cd "$HOME/Library/Application Support/LightBurnEarrings/source"
scripts/install-macos.sh --dry-run
scripts/install-macos.sh
"$HOME/Library/Application Support/LightBurnEarrings/bin/lightburn-earrings" --help
```

The installer writes the runtime and callable wrapper under `~/Library/Application Support/LightBurnEarrings`, plus these two local Codex skills:

- `~/.agents/skills/lightburn-earrings`
- `~/.agents/skills/lightburn-earrings-setup`

Update a clean clone with `git fetch origin` followed by `git merge --ff-only @{u}`, then rerun `scripts/install-macos.sh`. Uninstall exactly those runtime/skill paths (including the fixed source clone) with `scripts/install-macos.sh --uninstall`.

This is macOS software requiring Python 3.9+ and `git` for clone/update. Review the repository and dry-run output before installing. The tool never starts a laser, frames, jogs, uploads a machine file, or transmits `START`/force commands.

## Core workflow

```zsh
lightburn-earrings new earrings.lbear --name "Autumn collection"
lightburn-earrings add-earring earrings.lbear --name "Willow drop"
lightburn-earrings add-shape earrings.lbear --earring "Willow drop" --name "Top hole" --kind circle --operation cut --x 10 --y 10 --radius 1
lightburn-earrings add-shape earrings.lbear --earring "Willow drop" --name "Leaf outline" --kind ellipse --operation cut --x 10 --y 25 --width 8 --height 18
lightburn-earrings add-shape earrings.lbear --earring "Willow drop" --name "Leaf veins" --kind line --operation engrave --x 10 --y 18 --x2 10 --y2 32
lightburn-earrings edit-shape earrings.lbear --earring "Willow drop" --shape "Leaf veins" --operation cut
lightburn-earrings delete-shape earrings.lbear --earring "Willow drop" --shape "Leaf veins"
lightburn-earrings list earrings.lbear
lightburn-earrings validate earrings.lbear --json
lightburn-earrings build earrings.lbear --format svg --output willow.svg
lightburn-earrings open willow.svg       # new LightBurn document
# or: lightburn-earrings append willow.svg # add to current LightBurn document
lightburn-earrings ping --json           # checks the LightBurn UDP listener
lightburn-earrings status --json         # checks whether LightBurn reports idle
```

When `open` loads an SVG as a new document, LightBurn can show a **Save Project** dialog for the previously open work before replying to UDP. The command reports this as `dispatched: true`, `acknowledged: false`, and `possible_modal: true` while still exiting nonzero. Dismiss the dialog in LightBurn, then run `ping` again. Use `append` to import into the current document instead.

`list` deliberately displays each complete earring before its anatomy shapes. Operations `cut` and `engrave` are included by default and stay first-class in the canonical `.lbear` JSON.

### Coordinates and editable geometry

All geometry is in millimetres and uses the intended LightBurn work-area coordinates: circles and ellipses use `x,y` as their center; lines use `x,y` and `x2,y2` endpoints; rectangles use `x,y` as their lower-left corner with positive width/height; polygons use `--points "x,y x,y x,y"` and need three non-collinear points. The SVG writer applies `scale(1,-1)` on each sibling earring group and computes a millimetre `width`, `height`, and `viewBox`, correcting LightBurn SVG import's Y inversion for both new-document and append workflows.

## Mockup input

Give an agent a concise visual description, dimensions, or a structured mockup. For deterministic construction, use JSON:

```json
{"earring":"Sunburst drop","notes":"3 mm birch","anatomy":[
  {"name":"Hook hole","kind":"circle","operation":"cut","x":12,"y":8,"radius":1.2},
  {"name":"Body","kind":"ellipse","operation":"cut","x":12,"y":25,"width":14,"height":30},
  {"name":"Ray","kind":"line","operation":"engrave","x":12,"y":15,"x2":12,"y2":35}
]}
```

Run `lightburn-earrings mockup collection.lbear mockup.json` to append it. Grouped SVG is the reliable editable handoff: LightBurn imports its groups and individual vector anatomy objects for follow-up editing. It is not a flattened bitmap or static preview. `.lbrn2` output is available only with `--experimental-native`.

## Profiles and repairs

`profile-add` copies the bundle into the local profile store and records both original path and checksum; use `profile-list` and `profile-show`. Validate with `--profile`. Errors carry stable `LBE` codes; use `repair-scaffold`, `repair-propose`, `repair-validate`, `repair-apply`, and `repair-test`. Applying a patch is explicit and constrained to a reviewed local override; the copied source bundle is never changed.

## Native-project limitation

LightBurn does not publish a stable `.lbrn2` schema. Therefore native project output is marked experimental and not presented as a guaranteed recognizable format. The supported, reliable interchange is grouped SVG, which LightBurn imports as editable vector objects. Keep the `.lbear` file as the authoritative, versioned source.

For LightBurn questions use `lightburn-earrings guide preview`, `guide frame`, or `guide repair`.
