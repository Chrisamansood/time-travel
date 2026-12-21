#!/usr/bin/env bash
# Build dist/time-travel-agensi.zip: a stdlib-only, offline, single-folder skill package.
# Source of truth stays in src/ and the Claude Code plugin; this only stages + patches copies.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
HARNESS="$ROOT/harnesses/agensi/time-travel"
REFS_SRC="$ROOT/harnesses/claude-code/plugins/time-travel/skills/time-travel/references"
DIST="$ROOT/dist"
STAGE="$DIST/stage/time-travel"
ZIP="$DIST/time-travel-agensi.zip"

rm -rf "$DIST/stage" "$ZIP"
mkdir -p "$STAGE/references" "$STAGE/scripts/time_travel/schemas"

cp "$HARNESS/SKILL.md" "$STAGE/SKILL.md"
cp "$HARNESS/scripts/run.py" "$STAGE/scripts/run.py"
for f in __init__ assets claims cli models orchestrator render schema_check; do
  cp "$HARNESS/scripts/time_travel/$f.py" "$STAGE/scripts/time_travel/$f.py"
done
# Shared engine logic and schema: copied from the main engine so they cannot drift.
cp "$ROOT/src/time_travel/synthesis.py" "$STAGE/scripts/time_travel/synthesis.py"
python3 - "$ROOT/src/time_travel/schemas/claims-v1.json" "$STAGE/scripts/time_travel/schemas/claims-v1.json" <<'PY'
import json, sys                               # drop $schema/$id URLs; validator ignores them
s = json.load(open(sys.argv[1], encoding="utf-8"))
s.pop("$schema", None); s.pop("$id", None)
json.dump(s, open(sys.argv[2], "w", encoding="utf-8"), indent=2, ensure_ascii=False)
PY

cp "$REFS_SRC"/*.md "$STAGE/references/"
cp "$ROOT/docs/engine/classification.md" "$ROOT/docs/engine/synthesis.md" "$STAGE/references/"

# Strip repo/external pointers from references (Agensi rule: no external links).
python3 - "$STAGE/references" <<'PY'
import re, sys
from pathlib import Path
d = Path(sys.argv[1])
def sub(name, old, new):
    p = d / name
    t = p.read_text(encoding="utf-8")
    if old not in t:
        sys.exit(f"build: expected text not found in {name}: {old[:50]!r}")
    p.write_text(t.replace(old, new), encoding="utf-8")
sub("timeline-prompts.md",
    "(see the vendored schema at `scripts/time_travel/schemas/claims-v1.json`\nor `docs/handoff/time-travel-claim-schema.json` in the repo)",
    "(see the schema at `scripts/time_travel/schemas/claims-v1.json`)")
sub("anti-patterns.md", "see `time-travel synthesize`", "see `scripts/run.py synthesize`")
sub("grounding.md", "[Klarna walks back AI-only customer service](https://www.bloomberg.com/...)",
    "Klarna walks back AI-only customer service")
for p in d.glob("*.md"):                      # generic: markdown link -> its text
    t = p.read_text(encoding="utf-8")
    p.write_text(re.sub(r"\[([^\]]+)\]\(https?://[^)]*\)", r"\1", t), encoding="utf-8")
PY

find "$STAGE" \( -name '__pycache__' -o -name '*.pyc' -o -name '.DS_Store' \) -prune -exec rm -rf {} +

python3 "$ROOT/scripts/agensi_selfcheck.py" "$STAGE"

python3 - "$DIST/stage" "$ZIP" <<'PY'
import sys, zipfile
from pathlib import Path
stage, out = Path(sys.argv[1]), Path(sys.argv[2])
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(stage.rglob("*")):
        if p.is_file():
            zi = zipfile.ZipInfo(str(p.relative_to(stage)), date_time=(2026, 1, 1, 0, 0, 0))
            zi.external_attr = 0o644 << 16          # no executable bits
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, p.read_bytes())
PY
python3 "$ROOT/scripts/agensi_selfcheck.py" "$ZIP"
echo "built $ZIP"
unzip -l "$ZIP"
