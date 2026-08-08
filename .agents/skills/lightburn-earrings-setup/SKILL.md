---
name: lightburn-earrings-setup
description: Safely clone, update, and locally install the LightBurn Earrings CLI and companion skills on macOS from a user-provided GitHub HTTPS repository URL. Use when a user shares this project's GitHub URL, asks to install or update it, or needs to bootstrap the local CLI without GitHub plugins.
---

# LightBurn Earrings Setup

Install only after the user explicitly asks to install. Do not need a GitHub plugin.

1. Accept a GitHub HTTPS URL only: `https://github.com/OWNER/REPO` with optional `.git`. Reject other hosts, credentials, query strings, or ambiguous paths. State the parsed owner/repository.
2. Use the fixed user-local clone path `~/Library/Application Support/LightBurnEarrings/source`; never overwrite arbitrary folders. For a fresh clone, run `git clone URL ".../source"`. If it exists, confirm its `origin` URL matches; if clean, run `git fetch origin`, verify `@{u}` exists and is the expected origin branch, then run `git merge --ff-only @{u}`. If dirty, diverged, or origin differs, report and stop.
3. Inspect `README.md`, then run `scripts/install-macos.sh --dry-run`. Explain its exact writes: runtime under `~/Library/Application Support/LightBurnEarrings`, wrapper in its `bin`, and skills under `~/.agents/skills/lightburn-earrings` and `~/.agents/skills/lightburn-earrings-setup`.
4. Only after an explicit installation request, run `scripts/install-macos.sh`. Verify the installed wrapper with `--help`, verify both runtime skill files exist, and run `guide workflow`. Run `ping --json` only when LightBurn is already running or the user asks to test it.
5. For uninstall, run the repository script with `--uninstall`; it removes only the exact runtime and two named skill paths. Never send START, frame, jog, upload, or other machine actions.
