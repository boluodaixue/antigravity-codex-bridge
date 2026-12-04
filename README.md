# antigravity-codex-bridge

**English** | [简体中文](README.zh-CN.md)

A dual-agent workflow & zero-dependency bridge that pairs **Antigravity as your Tech Lead / Coordinator** with **local OpenAI Codex as your Execution & Computer Use Worker** — keeping 100% official first-party clients (zero OAuth proxy risk) while making every dispatched task appear **directly under the matching project in Codex Desktop**.

![Antigravity to Codex Desktop Bridge Preview](assets/demo-preview.png)

## Why This Exists (3 Real Pain Points Solved)

1. **Skip Codex's overly defensive, hard-to-read replies**: Talking directly to Codex often means wading through verbose caveats, defensive phrasing, and dense low-level logs. With **Antigravity as your coordinator**, you converse naturally with Antigravity; Antigravity scopes the plan, briefs Codex with precise context, independently verifies the `git diff` and tests, and translates the outcome back into clear, readable conclusions.
2. **Keep Codex's heavy execution & native Computer Use superpowers**: You don't lose what Codex does best. Because this bridge drives your local official Codex directly, Codex can still use its **Computer Use** capabilities (operating local desktop apps, terminals, database clients, browsers, etc.) and any personal `~/.codex/skills/` you've configured.
3. **Visible sessions in Codex Desktop with zero ban risk**:
   - Headless `codex exec` writes `source = exec`, which **Codex Desktop hides by default** (a complete black box).
   - Wrapping a personal Antigravity OAuth session inside third-party multi-agent orchestrators carries ToS / account-suspension risk.
   - This bridge uses the official built-in **`codex app-server` (JSON-RPC 2.0)** protocol (`source = vscode` + target `cwd`), so every task lands directly under the matching project folder in Codex Desktop — visible, resumable via `--resume <THREAD_ID>`, and 100% first-party.

## Dual-Agent Division of Labor

| Role | Agent | Best At |
| --- | --- | --- |
| **Coordinator / Brain** | **Antigravity** | Natural human communication, requirement alignment, writing non-code text docs (design proposals, PRDs, READMEs, research notes, coordination/memory docs — no line limit), trivial code micro-edits (single file, ≤10 lines, zero logic risk), independent `git diff` / test verification, distilling verbose output into clear takeaways (preserving hard facts). |
| **Execution Engineer** | **OpenAI Codex** | All business-logic changes, executable contracts/infra configs (OpenAPI/Schema, SQL migrations, Docker/Nginx/CI), multi-file or >10-line code edits, deep read-only codebase/DB fact-finding (feeding facts back to Antigravity to write the doc), test & build loops, deep debugging, Git write ops, local **Computer Use** (GUI apps, SSH terminals, DB clients, browsers), and reusing your local `~/.codex/skills/`. |

---

## One-Sentence AI Deployment

Paste this directly into your **Antigravity** chat:

```text
Please read https://github.com/boluodaixue/antigravity-codex-bridge, follow the "For AI Agents" installation steps in the README to install the codex-worker skill globally (with --with-global-rule), run --check to verify my environment, and if ready, run a minimal read-only dispatch in my current project so I can verify it appears in Codex Desktop.
```

### For AI Agents (Automated Installation Steps)

If a user asked you to install this repository, execute these deterministic steps:

1. Clone this repository to a temporary directory (do not pollute the user's project repo):
   ```bash
   git clone --depth 1 https://github.com/boluodaixue/antigravity-codex-bridge.git /tmp/antigravity-codex-bridge
   ```
2. Run the idempotent installer (installs globally to `~/.gemini/config/skills/codex-worker`; pass `--with-global-rule` to also install the always-on `GEMINI.md` coordinator whitelist if not already present, or `--project <dir>` for a single repo):
   ```bash
   bash /tmp/antigravity-codex-bridge/install.sh --with-global-rule
   ```
3. Verify local `codex` CLI detection (zero model calls, zero cost):
   ```bash
   python3 ~/.gemini/config/skills/codex-worker/scripts/codex_dispatch.py --check
   ```
4. Clean up the temporary clone:
   ```bash
   rm -rf /tmp/antigravity-codex-bridge
   ```
5. (Optional, only if requested by the user) Run a minimal read-only dispatch in the user's project directory (`-C "$PWD"`) and report the `THREAD_ID` so they can verify it appears under that project in Codex Desktop.

---

## How It Works

```text
You (Natural Conversation)
  ↕
Antigravity (Coordinator: plan, dispatch, independently verify, report clearly)
  │  writes task.md and invokes codex_dispatch.py
  ▼
codex_dispatch.py (Python stdlib only, zero dependencies)
  │  stdio JSON-RPC 2.0
  ▼
codex app-server (Local official Codex · Code + Computer Use)
  ├─ 1. initialize + initialized        # protocol handshake
  ├─ 2. thread/start or thread/resume   # passes cwd / sandbox / ephemeral=false -> returns THREAD_ID
  ├─ 3. turn/start                      # sends task prompt
  └─ 4. streams events until turn/completed -> writes events.jsonl & final.md
  │
  ▼
Visible under matching project in Codex Desktop (source=vscode) + returned to Antigravity for verification
```

---

## Requirements

- macOS / Linux
- Python 3.9+
- Official **OpenAI Codex CLI** installed and authenticated locally (`codex` in `PATH`, or set `CODEX_BIN=/path/to/codex`)
- **Antigravity** (Desktop App or CLI)

---

## Manual Installation & CLI Usage

```bash
# Global install (recommended — available in all workspaces)
git clone https://github.com/boluodaixue/antigravity-codex-bridge.git
cd antigravity-codex-bridge
./install.sh

# Or install into a single project only:
# ./install.sh --project /path/to/your/repo
```

### Direct CLI Examples

```bash
# Environment check (no model call)
python3 ~/.gemini/config/skills/codex-worker/scripts/codex_dispatch.py --check

# Dispatch a read-only task (appears under /path/to/project in Codex Desktop)
printf '%s\n' 'Read-only check: return the current working directory.' | \
python3 ~/.gemini/config/skills/codex-worker/scripts/codex_dispatch.py \
  -C /path/to/project \
  --sandbox read-only \
  --output-last-message /tmp/final.md

# Resume the same Codex session (replace with THREAD_ID from the output above)
printf '%s\n' 'List the top-level files in the repository.' | \
python3 ~/.gemini/config/skills/codex-worker/scripts/codex_dispatch.py \
  -C /path/to/project \
  --sandbox read-only \
  --resume <THREAD_ID> \
  --output-last-message /tmp/final_2.md
```

---

## Real-World Lessons & Best Practices (Battle-Tested Updates)

This workflow is actively refined from daily production use. Key pitfalls we hit and baked directly into `skill/GEMINI.md` and `skill/SKILL.md`:

1. **High concurrency (5–6 parallel Codex CLIs) causes rate-limiting, slowdowns, and perceived "quality degradation"**
   - *What happened*: Running 5–6 Codex CLI instances simultaneously quickly exhausted burst windows, causing severe slowdowns and noticeably degraded output quality.
   - *Fix*: **Cap concurrency at 3** — independent modules/repos can still run up to 3 in parallel without bottlenecking daily work; only serialize conflicting file edits or desktop-focus Computer Use ops, and back off to 1–2 if slowdowns appear.
2. **Cold-starting new sessions for the same topic burns quota and context**
   - *What happened*: Spawning a brand-new Codex thread for every follow-up forced Codex to re-read the repo from scratch each time.
   - *Fix*: **Reuse `THREAD_ID` via `--resume`** for follow-ups, rework, and consecutive tasks on the same module.
3. **Blindly waiting on background long-running tasks misses completions and silent hangs**
   - *What happened*: When Codex ran in the background on long tasks, the coordinator sometimes waited indefinitely — unaware that Codex had already finished, errored out, or stalled waiting on input/permissions.
   - *Fix*: **Automatic watchdog inspection** — always attach a timeout notification (e.g. `NotificationTimeoutSeconds=120..180`) to background dispatches. When it fires, inspect the process status, `events.jsonl` tail/mtime, and `final.md`: verify and report immediately if done, or surface the exact blocker / stop the run if stuck.
4. **Skill descriptions alone get skipped on "small" edits — while strict rules shouldn't block Antigravity from writing docs**
   - *What happened*: Without a global coordinator rule, Antigravity occasionally edited business logic directly instead of dispatching to Codex; conversely, an overly narrow whitelist risks blocking Antigravity from writing proposals or design docs.
   - *Fix*: Ship `skill/GEMINI.md` (`install.sh --with-global-rule`) with a clear three-way split — **all non-code text docs** (proposals, PRDs, READMEs, research notes, coordination/memory docs) and **trivial code micro-edits** (single file, ≤10 lines, zero logic risk) stay in Antigravity; **deep code/DB fact-finding** goes to `read-only` Codex before Antigravity authors the doc; **business code and executable contracts/configs** (OpenAPI/Schema, SQL migrations, Docker/Nginx/CI) auto-dispatch to Codex.

---

## FAQ

- **Why did the session appear in "Recent" instead of under my project?**
  Codex Desktop groups sessions by matching the thread's `cwd` (`-C`) against your added project folders. Pass the exact project folder path to `-C`.
- **Can Codex still use Computer Use when dispatched this way?**
  Yes. For tasks that need local desktop GUI access (e.g., terminal clients, DB clients, browsers), pass `--sandbox danger-full-access` (when explicitly approved by the user) and ensure the target app has Computer Use permission in Codex.
- **`codex` command not found?**
  Verify `codex --version` works in your shell, or set `export CODEX_BIN=/path/to/codex`.
- **Protocol stability note:**
  `codex app-server` is an official built-in protocol in Codex CLI (currently marked `experimental`). If future Codex CLI updates change schema fields, only `scripts/codex_dispatch.py` needs to be updated.

## License

MIT
