# antigravity-codex-bridge

[English](README.md) | **简体中文**

一套让 **Antigravity 当主控大脑、本机 OpenAI Codex 当执行与 Computer Use 工程师** 的开源双 Agent 协作方案——坚持 100% 官方第一方客户端（零 OAuth 代理风控），同时让每一个被派发的 Codex 任务都**直接出现在 Codex 桌面端对应的项目列表下**。

![Antigravity → Codex 桌面端联动效果](assets/demo-preview.png)

## 为什么做这个方案？（直击 3 个真实痛点）

1. **告别 Codex “防御性拉满、回复晦涩、阅读困难”**：
   直接和 Codex 对话，经常要啃一大段过度谨慎、生硬冗长、夹杂大量免责与底层细节的回复，心智负担很重。让 **Antigravity 当你的技术主管和“人话翻译官”**：你只需要用自然流畅的语言和 Antigravity 对齐需求与方案，由 Antigravity 把上下文精准打包派给 Codex，干完后再由 Antigravity 独立核对 `git diff` 与测试，提炼成**清晰易懂的结论**汇报给你。
2. **完整保留 Codex 的强执行力与独有 Computer Use 能力**：
   因为底层直接驱动的是你本机官方 Codex，所以 Codex 擅长的复杂代码修改、单测构建，以及 Antigravity 不擅长的 **本机 Computer Use 桌面操作**（操作终端客户端、数据库客户端、浏览器等 GUI 软件）和你自己在 `~/.codex/skills/` 配的技能都能完整发挥。
3. **兼得“零封号风险”与“Codex 桌面端按项目可见”**：
   - 传统用无头 `codex exec` 派活时，Codex 写入 `source = exec`，**Codex 桌面端默认隐藏这类会话**，过程完全是黑盒；
   - 为了看会话而把个人 Antigravity 账号挂进第三方多 Agent 编排器，又有触碰第三方 OAuth 风控（ToS）的顾虑；
   - 本项目用不到 200 行的零依赖 Python 脚本走官方自带的 **`codex app-server`（JSON-RPC 2.0）** 协议（`source = vscode` + 指定 `cwd`），**零第三方代理**，且每个任务直接归类显示在 Codex 桌面端对应项目下，随时可看过程、可接管、可 `--resume <THREAD_ID>` 续接。

## 双 Agent 互补分工

| 角色 | 代理 | 擅长领域 |
| --- | --- | --- |
| **主控大脑 / 技术主管** | **Antigravity** | 自然人话沟通、需求澄清、方案设计、维护协调与记忆文档、零逻辑风险微改动（单文件 ≤10 行且无需测试）、独立核对 `git diff` 与测试、过滤 Codex 晦涩套话并保留硬事实汇报。 |
| **执行工程师** | **OpenAI Codex** | 所有业务逻辑修改、多文件或超 10 行改动、测试与构建、深度排障、Git 写操作、本机 **Computer Use**（操作终端/数据库/浏览器等桌面软件）、自动复用本机 `~/.codex/skills/`。 |

---

## 一句话让你的 AI 自动部署

直接把下面这段话发给你的 **Antigravity**：

```text
请读取 https://github.com/boluodaixue/antigravity-codex-bridge ，按 README 里的 AI 自动安装步骤帮我把 codex-worker 全局安装到本机（并加上 --with-global-rule），用 --check 验证环境；如果我都准备好了，再在当前项目跑一次最小只读联通测试，让我确认 Codex 桌面端能看到会话。
```

### For AI Agents (Automated Installation Steps)

1. 克隆到临时目录（不污染用户项目仓库）：
   ```bash
   git clone --depth 1 https://github.com/boluodaixue/antigravity-codex-bridge.git /tmp/antigravity-codex-bridge
   ```
2. 执行幂等安装脚本（默认全局安装到 `~/.gemini/config/skills/codex-worker`；加上 `--with-global-rule` 可同时在无冲突时写入 `~/.gemini/config/GEMINI.md` 常驻主控规则；单项目可传 `--project <dir>`）：
   ```bash
   bash /tmp/antigravity-codex-bridge/install.sh --with-global-rule
   ```
3. 运行环境自检（不消耗模型额度）：
   ```bash
   python3 ~/.gemini/config/skills/codex-worker/scripts/codex_dispatch.py --check
   ```
4. 清理临时目录：
   ```bash
   rm -rf /tmp/antigravity-codex-bridge
   ```
5. （可选，仅在用户要求时）在用户当前项目目录 `-C "$PWD"` 跑一次最小只读测试，并返回 `THREAD_ID` 供用户在 Codex 桌面端确认可见。

---

## 工作原理

```text
你（自然语言沟通）
  ↕
Antigravity（主控大脑：定方案、派任务、独立验收、人话汇报）
  │  写入 task.md 并调用 codex_dispatch.py
  ▼
codex_dispatch.py（Python 标准库，零外部依赖）
  │  stdio JSON-RPC 2.0
  ▼
codex app-server（本机官方 Codex · 编码 + Computer Use）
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
- **这样派发还能用 Codex 的 Computer Use 吗？**
  可以。涉及操作本机桌面软件（终端、数据库客户端、浏览器等）且已获用户明确批准时，传入 `--sandbox danger-full-access`，并确保目标 App 已在 Codex 中获得 Computer Use 授权即可。
- **提示找不到 `codex` 命令？**
  请先确认终端能运行 `codex --version`，或在运行前设置 `export CODEX_BIN=/path/to/codex`。
- **关于 `codex app-server` 协议稳定性**：
  `codex app-server` 是 Codex CLI 内置的本地服务协议（目前标记为 experimental），如未来 Codex 升级导致字段变化，只需同步更新 `scripts/codex_dispatch.py` 即可。

## License

MIT
