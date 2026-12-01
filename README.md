# antigravity-codex-bridge

**English** | [简体中文](README.zh-CN.md)

Dispatch tasks from **official Antigravity** to your local **OpenAI Codex** and have every dispatched session appear **directly under the matching project in Codex Desktop** — zero third-party OAuth proxies, zero external dependencies, and full `--resume` follow-up support.

![Antigravity to Codex Desktop Bridge Preview](assets/demo-preview.png)

## Why This Exists

- When delegating to Codex via headless `codex exec`, Codex writes `source = exec` into its local database — **Codex Desktop hides these sessions by default**, turning worker runs into a black box.
- Routing a personal Antigravity OAuth account through third-party multi-agent orchestrators just to view sessions introduces unnecessary ToS / account-suspension risk.
- This project wraps the official built-in **`codex app-server` (JSON-RPC 2.0)** protocol in a <200-line zero-dependency Python script, creating sessions with `source = vscode` and your target `cwd`:
  - **100% official first-party clients** (Antigravity + local Codex CLI), no third-party auth proxy;
  - **Visible & project-grouped in Codex Desktop**: sessions land directly under the matching project folder;
  - **Seamless rework via `--resume <THREAD_ID>`**: continue the exact same Codex thread without losing context.

---

## One-Sentence AI Deployment

Paste this directly into your **Antigravity** chat:

```text
Please read https://github.com/boluodaixue/antigravity-codex-bridge, follow the "For AI Agents" installation steps in the README to install the codex-worker skill globally, run --check to verify my environment, and if ready, run a minimal read-only dispatch in my current project so I can verify it appears in Codex Desktop.
```

### For AI Agents (Automated Installation Steps)

If a user asked you to install this repository, execute these deterministic steps:

1. Clone this repository to a temporary directory (do not pollute the user's project repo):
   ```bash
   git clone --depth 1 https://github.com/boluodaixue/antigravity-codex-bridge.git /tmp/antigravity-codex-bridge
   ```
2. Run the idempotent installer (installs globally to `~/.gemini/config/skills/codex-worker` by default, or pass `--project <dir>` for a single repo):
   ```bash
   bash /tmp/antigravity-codex-bridge/install.sh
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
Antigravity (Coordinator: planning & verification)
  │  writes task.md and invokes codex_dispatch.py
  ▼
codex_dispatch.py (Python stdlib only, zero dependencies)
  │  stdio JSON-RPC 2.0
  ▼
codex app-server (local official Codex)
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

## FAQ

- **Why did the session appear in "Recent" instead of under my project?**
  Codex Desktop groups sessions by matching the thread's `cwd` (`-C`) against your added project folders. Pass the exact project folder path to `-C`.
- **`codex` command not found?**
  Verify `codex --version` works in your shell, or set `export CODEX_BIN=/path/to/codex`.
- **Protocol stability note:**
  `codex app-server` is an official built-in protocol in Codex CLI (currently marked `experimental`). If future Codex CLI updates change schema fields, only `scripts/codex_dispatch.py` needs to be updated.

## License

MIT
