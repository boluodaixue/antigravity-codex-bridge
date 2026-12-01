# antigravity-codex-bridge

让 **官方 Antigravity** 调度本机 **OpenAI Codex** 干活时，每一个被派发的 Codex 会话都能**直接出现在 Codex 桌面端对应的项目列表下**——零第三方 OAuth 代理、零第三方依赖、支持原会话 `--resume` 续接。

## 为什么做这个工具？

- 传统通过无头命令 `codex exec` 派活时，Codex 在本地数据库写入 `source = exec`，**Codex 桌面端默认隐藏这类会话**，过程完全是黑盒；
- 如果为了看会话而把个人 Antigravity 账号挂进第三方多 Agent 编排器，又存在触碰第三方 OAuth 风控（ToS）的顾虑。
- 本项目使用一个不到 200 行的零依赖 Python 脚本，直接通过官方自带的 **`codex app-server`（JSON-RPC 2.0）** 协议通信，写入 `source = vscode` 并携带目标 `cwd`：
  - **100% 官方第一方客户端**（Antigravity + 本机 Codex），无第三方账号代理；
  - **会话按项目自动归类可见**：在 Codex 桌面端对应项目下直接看到任务记录与过程；
  - **支持原会话续接**：返工或追问时传入 `--resume <THREAD_ID>` 沿用同一上下文。

---

## 一句话让你的 AI 自动部署

直接把下面这段话发给你的 **Antigravity**：

```text
请读取 https://github.com/boluodaixue/antigravity-codex-bridge ，按 README 里的 AI 自动安装步骤帮我把 codex-worker 全局安装到本机，并用 --check 验证环境；如果我都准备好了，再在当前项目跑一次最小只读联通测试，让我确认 Codex 桌面端能看到会话。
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
3. Verify `codex` CLI detection (no model call, zero cost):
   ```bash
   python3 ~/.gemini/config/skills/codex-worker/scripts/codex_dispatch.py --check
   ```
4. Clean up the temporary clone:
   ```bash
   rm -rf /tmp/antigravity-codex-bridge
   ```
5. (Optional, only if the user asks for a live verification) Run a minimal read-only dispatch in the user's project directory `-C "$PWD"` and report the `THREAD_ID` so they can verify it appears in Codex Desktop under that project.

---

## 工作原理

```text
Antigravity (主控 / 规划与验收)
  │  写入 task.md 并调用 codex_dispatch.py
  ▼
codex_dispatch.py (Python 标准库，零外部依赖)
  │  stdio JSON-RPC 2.0
  ▼
codex app-server (本机官方 Codex)
  ├─ 1. initialize + initialized        # 协议握手
  ├─ 2. thread/start 或 thread/resume   # 传入 cwd / sandbox / ephemeral=false -> 返回 THREAD_ID
  ├─ 3. turn/start                      # 发送任务内容
  └─ 4. 监听事件流直到 turn/completed    # 落盘 events.jsonl 与 final.md
  │
  ▼
Codex 桌面端对应项目下直接可见 (source=vscode) + 结果回传 Antigravity 独立验收
```

---

## 环境要求

- macOS / Linux
- Python 3.9+
- 已安装并登录本机官方 **OpenAI Codex CLI**（`codex` 在 `PATH` 中，或通过环境变量 `CODEX_BIN` 指定路径）
- 已安装 **Antigravity**（桌面端或 CLI）

---

## 手动安装与命令行用法

```bash
# 1. 克隆并全局安装（推荐，所有工作区自动生效）
git clone https://github.com/boluodaixue/antigravity-codex-bridge.git
cd antigravity-codex-bridge
./install.sh

# 如只需安装到单个项目：
# ./install.sh --project /path/to/your/repo
```

### 直接命令行测试

```bash
# 环境自检（不消耗额度）
python3 ~/.gemini/config/skills/codex-worker/scripts/codex_dispatch.py --check

# 发起一次只读任务（会话会出现在 Codex 桌面端对应 /path/to/project 项目下）
printf '%s\n' '只读检查：返回当前工作目录路径。' | \
python3 ~/.gemini/config/skills/codex-worker/scripts/codex_dispatch.py \
  -C /path/to/project \
  --sandbox read-only \
  --output-last-message /tmp/final.md

# 沿用原会话续接（替换为上一步输出的 THREAD_ID）
printf '%s\n' '继续列出根目录文件清单。' | \
python3 ~/.gemini/config/skills/codex-worker/scripts/codex_dispatch.py \
  -C /path/to/project \
  --sandbox read-only \
  --resume <THREAD_ID> \
  --output-last-message /tmp/final_2.md
```

---

## 常见问题

- **为什么会话出现在“最近”而不在我的项目下？**
  Codex 桌面端按 `-C` 传入的 `cwd` 归类会话。确保 `-C` 传入的路径与你在 Codex 桌面端中添加的项目目录一致。
- **提示找不到 `codex` 命令？**
  请先确认终端能运行 `codex --version`，或在运行前设置 `export CODEX_BIN=/path/to/codex`。
- **关于 `codex app-server` 协议稳定性**：
  `codex app-server` 是 Codex CLI 内置的本地服务协议（目前标记为 experimental），如未来 Codex 升级导致字段变化，只需同步更新 `scripts/codex_dispatch.py` 即可。

## License

MIT
