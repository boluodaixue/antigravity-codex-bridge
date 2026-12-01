---
name: codex-worker
description: Dispatch tasks from Antigravity to local OpenAI Codex via `codex app-server` so every session appears directly under the matching project in Codex Desktop. Use when delegating implementation, debugging, or follow-up work to Codex.
---

# Antigravity → Codex Visible Worker

Antigravity acts as the coordinator (clarify requirements, confirm the plan with the user, dispatch a clear task prompt, and independently verify the results). Codex acts as the execution worker and only performs approved work.

## 1. Before Dispatching

1. Check the target repository root (`git rev-parse --show-toplevel` if inside a Git repo) and current `git status --short`.
2. For write tasks, confirm the plan, target scope, and verification criteria with the user first.
3. For read-only investigation, use `--sandbox read-only`.
4. Write a self-contained task prompt to a temporary `$run_dir/task.md` containing:
   - Goal and exact files/context already verified;
   - Allowed operations and explicit boundaries (e.g., no `git commit`/`git push` unless requested);
   - Verification criteria and instruction to stop and report immediately if blocked by missing credentials/permissions.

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
- `--sandbox`: `read-only`, `workspace-write`, or `danger-full-access`.
- Record the printed `THREAD_ID=...` in the conversation for follow-ups.

## 3. Verify and Resume

After `TURN_STATUS=completed`:
1. Read `$run_dir/final.md`.
2. Independently verify `git status --short`, `git diff`, and relevant targeted tests.
3. Report changes, verification results, and `THREAD_ID` to the user.

If follow-up or rework is needed, resume the **same** Codex session using `--resume "$thread_id"` (keeping the same `-C "$repo"` and `--sandbox`):

```bash
python3 ~/.gemini/config/skills/codex-worker/scripts/codex_dispatch.py \
  -C "$repo" \
  --sandbox "$sandbox" \
  --resume "$thread_id" \
  --prompt-file "$run_dir/task.md" \
  --output-last-message "$run_dir/final.md" \
  --events-out "$run_dir/events.jsonl"
```
