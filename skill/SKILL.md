---
name: codex-worker
description: Use Antigravity as the coordinator brain to dispatch implementation, debugging, and local Computer Use tasks to OpenAI Codex via `codex app-server`, so every session appears directly under the matching project in Codex Desktop.
---

# Antigravity (Coordinator) → Codex (Execution & Computer Use Worker)

Antigravity acts as the **Tech Lead & communication layer**: clarify requirements with the user in clear, natural language, confirm the plan, dispatch a focused task brief to Codex, independently verify the results, and distill Codex's often verbose/defensive output into concise, human-readable conclusions.

Codex acts as the **Execution Engineer**: handle heavy multi-file implementation, test/build execution, debugging, and local **Computer Use** operations (e.g., desktop terminals, database clients, browsers) while reusing the user's local `~/.codex/skills/`.

## 1. Before Dispatching

1. Check the target repository root (`git rev-parse --show-toplevel` if inside a Git repo) and current `git status --short`.
2. For write or Computer Use tasks, confirm the plan, target scope, and verification criteria with the user first.
3. For read-only investigation, use `--sandbox read-only`.
4. Write a self-contained task prompt to a temporary `$run_dir/task.md` containing:
   - Goal and exact files/context already verified (avoid redundant re-exploration);
   - Allowed operations and explicit boundaries (e.g., no `git commit`/`git push` unless requested);
   - Verification criteria and instruction to stop and report immediately if blocked by missing credentials, logins, or permissions.

## 2. Dispatch via `codex_dispatch.py`

Locate `scripts/codex_dispatch.py` next to this `SKILL.md` (default global path: `~/.gemini/config/skills/codex-worker/scripts/codex_dispatch.py`).

```bash
python3 ~/.gemini/config/skills/codex-worker/scripts/codex_dispatch.py \
  -C "$repo" \
  --sandbox "$sandbox" \
  --prompt-file "$run_dir/task.md" \
  --output-last-message "$run_dir/final.md" \
  --events-out "$run_dir/events.jsonl"
```

- `-C "$repo"`: Absolute path of the project folder. **Codex Desktop groups the visible session under the project matching this `cwd`.**
- `--sandbox`: `read-only`, `workspace-write`, or `danger-full-access` (required when user-approved Computer Use / local desktop ops are needed).
- Record the printed `THREAD_ID=...` in the conversation for follow-ups.

## 3. Independently Verify, Distill, and Resume

After `TURN_STATUS=completed`:
1. Read `$run_dir/final.md`.
2. Independently verify `git status --short`, `git diff`, and relevant targeted tests.
3. **Translate & report clearly**: do not dump Codex's raw defensive boilerplate onto the user — present a concise, plain-language summary of what changed, what was verified, any remaining risks, and the `THREAD_ID`.

If follow-up or rework is needed, resume the **same** Codex session using `--resume "$thread_id"` (preserving the same `-C "$repo"` and `--sandbox`):

```bash
python3 ~/.gemini/config/skills/codex-worker/scripts/codex_dispatch.py \
  -C "$repo" \
  --sandbox "$sandbox" \
  --resume "$thread_id" \
  --prompt-file "$run_dir/task.md" \
  --output-last-message "$run_dir/final.md" \
  --events-out "$run_dir/events.jsonl"
```
