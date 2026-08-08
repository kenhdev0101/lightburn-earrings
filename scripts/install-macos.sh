#!/bin/zsh
set -eu
ROOT="${0:A:h:h}"
DRY=0
UNINSTALL=0
for arg in "$@"; do
  [[ "$arg" == "--dry-run" ]] && DRY=1
  [[ "$arg" == "--uninstall" ]] && UNINSTALL=1
done
DEST="$HOME/Library/Application Support/LightBurnEarrings"
SKILL="$HOME/.agents/skills/lightburn-earrings"
SETUP_SKILL="$HOME/.agents/skills/lightburn-earrings-setup"
run() { if (( DRY )); then print -- "would: $*"; else "$@"; fi }
if (( UNINSTALL )); then
  run rm -rf "$DEST" "$SKILL" "$SETUP_SKILL"
  print "Removed local CLI support files and both companion skills."
  exit 0
fi
run mkdir -p "$DEST/bin" "$HOME/.agents/skills"
run cp -R "$ROOT/src" "$DEST/"
run cp "$ROOT/pyproject.toml" "$DEST/"
if (( DRY )); then print -- "would: write $DEST/bin/lightburn-earrings"; else
cat > "$DEST/bin/lightburn-earrings" <<EOF
#!/bin/zsh
export PYTHONPATH="$DEST/src\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 -m lightburn_earrings.cli "\$@"
EOF
chmod +x "$DEST/bin/lightburn-earrings"
fi
run rm -rf "$SKILL" "$SETUP_SKILL"
run cp -R "$ROOT/.agents/skills/lightburn-earrings" "$HOME/.agents/skills/"
run cp -R "$ROOT/.agents/skills/lightburn-earrings-setup" "$HOME/.agents/skills/"
print "Install complete. Invoke: $DEST/bin/lightburn-earrings (or add $DEST/bin to PATH)."
print "Uninstall: $0 --uninstall"
