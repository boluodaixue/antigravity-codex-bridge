---
name: codex-worker
description: Use Antigravity (Tech Lead / Brain) to dispatch work to local OpenAI Codex (Execution & Computer Use Engineer) via `codex app-server`, so every session appears under the matching project in Codex Desktop. Auto-trigger by default for business-logic edits, multi-file or >10-line code changes, tests/builds, deep debugging, Git write ops, or local Computer Use tasks — no need to wait for the user to ask.
---

# Antigravity (Coordinator) → Codex (Execution & Computer Use Worker)

Antigravity acts as the **Tech Lead & communication layer**: clarify requirements with the user in clear, natural language, confirm the plan, author non-code text docs (design proposals, PRDs, READMEs, research notes, coordination/memory docs — using `read-only` Codex first when deep code/DB fact-finding is needed), handle only trivial code micro-edits (single file, ≤ 10 lines, zero logic risk, no tests/builds needed), dispatch all other execution tasks to Codex, independently verify the results, and distill Codex's output into concise, human-readable conclusions.

Codex acts as the **Execution Engineer**: handle all business-logic changes, executable contract/infra configs (OpenAPI/Schema, SQL migrations, Docker/Nginx/CI), multi-file or >10-line code edits, test/build execution, deep debugging, Git write ops, and local **Computer Use** operations (e.g., desktop terminals, database clients, browsers) while reusing the user's local `~/.codex/skills/`.

## 1. Before Dispatching

1. Check the target repository root (`git rev-parse --show-toplevel` if inside a Git repo) and current `git status --short`.
2. Read-only deep investigation can be dispatched directly; for code writes, deployments, or Computer Use mutations, confirm the plan, target scope, and verification criteria with the user first.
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
- **Concurrency limit (max 3)**: Keep **at most 3 concurrent Codex CLI instances** running at once (independent tasks/repos can safely run up to 3 in parallel; serialize overlapping file edits or Computer Use desktop ops, and temporarily drop to 1–2 if slowdowns/throttling occur). Wait for active tasks to finish before dispatching more.
- **Prefer session reuse**: For consecutive tasks or rework on the same topic/module, pass `--resume "$thread_id"` instead of starting a fresh session to cut redundant cold starts and token burn.
- **Auto-inspect long-running tasks**: When running a background Codex task, always set a watchdog timeout notification (e.g., `NotificationTimeoutSeconds=120` for quick tasks or `180` for heavy builds/edits). When notified, actively check task status, `events.jsonl` (recent events / last modified time), and `final.md`:
  - If Codex already completed or exited with an error, collect the output and report immediately;
  - If stalled (no new events, stuck waiting on interactive input/permissions, or looping on errors), stop the run or report the exact blocker to the user instead of waiting silently.
- Record the printed `THREAD_ID=...` in the conversation for follow-ups.

## 3. Independently Verify, Distill, and Resume

After `TURN_STATUS=completed`:
1. Read `$run_dir/final.md`.
2. Independently verify `git status --short`, `git diff`, and relevant targeted tests.
3. **Translate & report clearly**: filter out Codex's verbose defensive boilerplate and repeated disclaimers, **without omitting hard facts** — always preserve changed files, exact error messages (if any), verification results, unverified risks, and `THREAD_ID`.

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
