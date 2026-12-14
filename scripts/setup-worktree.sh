#!/usr/bin/env sh
# Create an isolated worktree and install the pre-commit gate and the diff cap.
# Usage: scripts/setup-worktree.sh [dest]
# Default destination: ../astra-run (next to the repository root).
# The branch name is astra/YYYYMMDD-HHMM. Do not put production credentials here.
set -eu

ROOT=$(unset CDPATH; cd -- "$(dirname "$0")/.." && pwd)
BRANCH="astra/$(date +%Y%m%d-%H%M)"
DEST="${1:-$ROOT/../astra-run}"

if [ -e "$DEST" ]; then
  printf 'Destination already exists: %s\n' "$DEST" >&2
  exit 1
fi

git -C "$ROOT" worktree add "$DEST" -b "$BRANCH"

# Hooks live in this worktree's git dir, not the shared hooks directory,
# so the main checkout is left alone.
GIT_DIR=$(git -C "$DEST" rev-parse --absolute-git-dir)
HOOK_DIR="$GIT_DIR/hooks"
mkdir -p "$HOOK_DIR"

cp "$ROOT/guardrails/pre-commit" "$HOOK_DIR/pre-commit-gate"
cp "$ROOT/guardrails/diff-cap.sh" "$HOOK_DIR/diff-cap.sh"
cat > "$HOOK_DIR/pre-commit" << 'EOF'
#!/usr/bin/env sh
set -eu
DIR=$(unset CDPATH; cd -- "$(dirname "$0")" && pwd)
"$DIR/pre-commit-gate"
"$DIR/diff-cap.sh"
EOF
chmod +x "$HOOK_DIR/pre-commit" "$HOOK_DIR/pre-commit-gate" "$HOOK_DIR/diff-cap.sh"

# A worktree-local hooks path wins over a repo-wide core.hooksPath.
git -C "$ROOT" config extensions.worktreeConfig true
git -C "$DEST" config --worktree core.hooksPath "$HOOK_DIR"

printf 'Worktree: %s\n' "$DEST"
printf 'Branch:   %s\n' "$BRANCH"
printf 'Hooks:    %s\n' "$HOOK_DIR"
printf 'No production credentials belong in this worktree.\n'
