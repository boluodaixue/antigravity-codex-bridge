#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_SRC="$SCRIPT_DIR/skill"

MODE="global"
PROJECT_DIR=""
WITH_GLOBAL_RULE=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --global)
      MODE="global"
      shift
      ;;
    --project)
      MODE="project"
      PROJECT_DIR="${2:-}"
      if [[ -z "$PROJECT_DIR" ]]; then
        echo "Error: --project requires a directory path" >&2
        exit 1
      fi
      shift 2
      ;;
    --with-global-rule)
      WITH_GLOBAL_RULE=true
      shift
      ;;
    -h|--help)
      cat <<'EOF'
Usage: ./install.sh [--global | --project <dir>] [--with-global-rule]

Options:
  --global            Install to ~/.gemini/config/skills/codex-worker (default, works across all workspaces)
  --project <dir>     Install to <dir>/.agents/skills/codex-worker (single workspace only)
  --with-global-rule  Also install always-on coordinator/worker rules to ~/.gemini/config/GEMINI.md (if not already present)
  -h, --help          Show this help message
EOF
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 is required (Python 3.9+)." >&2
  exit 1
fi

if [[ "$MODE" == "global" ]]; then
  TARGET_DIR="$HOME/.gemini/config/skills/codex-worker"
else
  TARGET_DIR="$(cd "$PROJECT_DIR" && pwd)/.agents/skills/codex-worker"
fi

mkdir -p "$TARGET_DIR/scripts"
cp "$SKILL_SRC/SKILL.md" "$TARGET_DIR/SKILL.md"
cp "$SKILL_SRC/scripts/codex_dispatch.py" "$TARGET_DIR/scripts/codex_dispatch.py"
chmod +x "$TARGET_DIR/scripts/codex_dispatch.py"

if [[ "$MODE" == "project" ]]; then
  python3 - "$TARGET_DIR/SKILL.md" "$TARGET_DIR/scripts/codex_dispatch.py" <<'PY'
import pathlib, sys
skill_path = pathlib.Path(sys.argv[1])
script_path = sys.argv[2]
text = skill_path.read_text(encoding="utf-8")
text = text.replace("~/.gemini/config/skills/codex-worker/scripts/codex_dispatch.py", script_path)
skill_path.write_text(text, encoding="utf-8")
PY
fi

echo "Installed codex-worker skill to: $TARGET_DIR"

if [[ "$WITH_GLOBAL_RULE" == true ]]; then
  RULE_DEST="$HOME/.gemini/config/GEMINI.md"
  mkdir -p "$(dirname "$RULE_DEST")"
  if [[ -f "$RULE_DEST" ]]; then
    echo "Notice: $RULE_DEST already exists; skipped overwriting. Review $SKILL_SRC/GEMINI.md to merge manually if desired."
  else
    cp "$SKILL_SRC/GEMINI.md" "$RULE_DEST"
    echo "Installed always-on global coordinator rule to: $RULE_DEST"
  fi
fi

echo "Checking local Codex CLI..."
if python3 "$TARGET_DIR/scripts/codex_dispatch.py" --check; then
  echo "Ready! Antigravity can now dispatch visible Codex sessions."
else
  echo "Warning: Codex CLI was not detected automatically. Install Codex CLI or set CODEX_BIN." >&2
  exit 1
fi
