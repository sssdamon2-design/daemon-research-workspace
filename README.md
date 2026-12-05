# daemon Research Workspace — V1.0

个人 AI 编译器科研工作空间：以**单 Git 仓库**承载可复现的开发环境、Org 科研笔记、AI 科研记录器（Recorder）以及 Agent 接入配置。

适用场景：在全新的云服务器（或全新 HOME）上一键恢复 MLIR / Triton / Enzyme-JAX 方向的开发与科研记录环境；日常通过 DeepSeek Harness（DSH）、Codex 或 ChatGPT 把可复用的科研讨论沉淀进个人 Org 知识库。

本文件描述的是**当前仓库实际实现**的行为。未经过验证的功能在最后一节明确标出。

---

## 1. 总体架构

```
daemon-research-workspace/
├── bootstrap.sh                  # 唯一的恢复入口（四种模式）
├── environment/                  # 环境定义与离线资产
│   ├── versions.env              # 软件版本与上游 Commit 的单一事实来源
│   ├── install/                  # 00-base … 05-notebook 六个恢复模块
│   ├── config/zshrc              # 可移植 Zsh 配置
│   ├── locks/                    # lazy-lock.json、recorder-requirements.lock.txt
│   └── assets/                   # 离线归档（zsh / editor / nvim 插件 / Python wheels）
├── upstream/                     # 上游固定版本源码
│   ├── archives/dotfiles.bundle  # 作者 dotfiles 的完整 Git Bundle（不可变证据）
│   └── dotfiles/                 # 从 bundle 检出的工作树（Recorder 源码 + Neovim 配置）
├── research-log/                 # Org 科研知识库（与仓库同一 Git 历史）
│   ├── note-log.org
│   └── notes/
├── research-recorder/            # Recorder 集成与回归测试
│   ├── backend.example.json
│   └── tests/test_branch_parent.py
├── patches/org-research-log/     # 对上游 Recorder 的本地补丁与说明
├── agents/                       # Agent 接入
│   ├── chatgpt/                  # ChatGPT 导入约定（目录）
│   ├── codex/                    # Codex 接入（目录）
│   └── dsh/org-research-log/SKILL.md
└── README.md / CHANGELOG.md
```

数据流：

```
科研讨论（DSH / Codex / ChatGPT）
        │  显式请求“记录这次科研讨论”
        ▼
org-research-log Skill（Agent 侧）
        │  stdin JSON: source / turn_id / user / assistant
        ▼
handoff.py submit ──► 队列 ~/.local/state/org-research-log/<uuid>.json
        │                    │（后台 worker）
        │                    ▼
        │             DSPy + DeepSeek Flash（plan 阶段）
        │                    ▼
        │            capture.py 写入 note-log.org（原子替换）
        │                    ▼
        └──────────  git commit（researchlog.autocommit=true）
```

## 2. 上游来源、固定 Commit 与授权

- 上游作者：**Vimarsh Sathia**，仓库 `https://github.com/vimarsh6739/dotfiles`。
- 固定 Commit：`2d12884896894b55d1c5bebbd0e6bb8041178ee4`（记录于 `UPSTREAM.md` 与 `environment/versions.env` 的 `DOTFILES_COMMIT`）。
- 归档形式：`upstream/archives/dotfiles.bundle`（完整 Git 历史），SHA-256 为 `834201cc2cfe7dded84c2241c2468d295f92d774789b34d2af0dca96458b8ce6`，由 `upstream/archives/SHA256SUMS` 校验；`git bundle verify` 应输出 `2d128848… HEAD`。
- 授权：上游仓库在本仓库归档时**未发现仓库级 LICENSE 文件**。因此本仓库只做个人可复现留档与本地修改，保留原作者署名与来源；不主张对上游代码的再分发权。若要在团队或公开发布，请先向上游作者确认许可。

## 3. 本项目与上游项目的区别

| 方面 | 上游 dotfiles | 本仓库 |
| --- | --- | --- |
| 形态 | 个人 dotfiles + skills | 单仓库可复现科研工作空间 |
| 环境 | 手工安装 | `bootstrap.sh` 四种模式 + 离线资产 + 锁文件 |
| 网络 | 在线安装 | 默认离线恢复（Neovim 插件、parser、Python wheels） |
| Recorder | 原始版本 | 本地补丁：分支父条目按 `:ID:` 校验 + 自引用守卫 |
| 测试 | 无 | 9 项 branch parent 回归测试 |
| Agent 接入 | Codex / Claude | 增加 DSH Skill（经 `ssh_exec`）+ ChatGPT 外部导入 |
| 笔记 | 独立 Org 文件 | 与仓库同一 Git 历史、自动提交 |
| 文档 | 英文简短 | 中文 README / CHANGELOG / 补丁说明 |

## 4. 软件版本与系统要求

以 `environment/versions.env` 为准：

| 组件 | 版本 |
| --- | --- |
| OS | Ubuntu 24.04 LTS（x86_64） |
| glibc | ≥ 2.39（`bootstrap.sh --full` 强制校验） |
| Python（Recorder venv） | 3.11（本机 3.11.15，来自 `/opt/conda/bin/python3.11`） |
| CUDA Toolkit | 12.8.93 |
| Zsh | 5.9 + Oh My Zsh `2dee1cb9…` |
| Neovim | 0.12.7 |
| lazy.nvim | 11.17.5 |
| Tree-sitter CLI | 0.27.2 |
| nvim-treesitter | `5cd21b87…` |
| MLIR LSP | 0.1.2（LLVM 24.0.0git） |
| tree-sitter-mlir | `258c6cdb…` |
| Codex CLI | 0.174.0（可选） |
| DSPy | 3.5.0 |
| Recorder 模型 | `deepseek-flash`（DeepSeek 官方 API） |

系统要求：

- Linux x86_64，`bash`；`--full` 需要 `root` 或 `sudo`（仅在缺系统包时执行 `apt`）。
- 必须有 **Python 3.11** 可执行文件。若系统 `python3` 是 3.12，先安装 3.11，并用 `PYTHON_BIN=/path/to/python3.11` 指定。
- 无需外网即可完成环境恢复（所有资产随仓库分发）；Recorder 真正处理任务时才需要访问 DeepSeek API。
- 磁盘：仓库约 336 KB 归档 + 解压后 Neovim 插件/解析器约数百 MB。

## 5. 新云服务器快速部署

```bash
# 1. 准备 SSH Deploy Key（见第 6 节）后克隆
git clone git@github-daemon:sssdamon2-design/daemon-research-workspace.git
cd daemon-research-workspace

# 2. 指定 Python 3.11（若 python3 已为 3.11 可省略）
export PYTHON_BIN=/opt/conda/bin/python3.11

# 3. 全量恢复
bash bootstrap.sh --full
```

完成后：

- Shell：`zsh`
- 编辑器：`NVIM_APPNAME=nvim-vimarsh nvim`
- 笔记入口：`~/org/research-log`（软链到仓库内 `research-log/`）
- Recorder：`~/.local/bin/org-research-log`
- 提交前设置：`export DEEPSEEK_API_KEY=...`

全新 HOME 验证（不影响现有环境）：

```bash
export HOME=/tmp/fresh-home \
       XDG_CONFIG_HOME=/tmp/fresh-home/.config \
       XDG_DATA_HOME=/tmp/fresh-home/.local/share \
       XDG_STATE_HOME=/tmp/fresh-home/.local/state
export PYTHON_BIN=/opt/conda/bin/python3.11
bash bootstrap.sh --full
```

## 6. SSH Deploy Key 配置

```bash
ssh-keygen -t ed25519 -C "daemon workspace deploy" -f ~/.ssh/id_ed25519_github -N ""
cat ~/.ssh/id_ed25519_github.pub
```

把公钥添加到 GitHub 仓库 **Settings → Deploy keys（只读）**。本机 `~/.ssh/config` 增加：

```sshconfig
Host github-daemon
  HostName github.com
  User git
  IdentityFile ~/.ssh/id_ed25519_github
  IdentitiesOnly yes
```

验证并克隆：

```bash
ssh -T git@github-daemon        # 期望 "Hi <owner>/<repo>! You've successfully authenticated..."
git clone git@github-daemon:sssdamon2-design/daemon-research-workspace.git
```

说明：`github-daemon` 只是 SSH alias，`origin` URL 里用它替代 `github.com`，便于隔离多把 Key。

## 7. Bootstrap 四种恢复模式

| 模式 | 执行模块 | 用途 |
| --- | --- | --- |
| `--full` | 00 → 05 全部 | 新机器、全新 HOME 的完整恢复（默认推荐） |
| `--recorder-only` | 04 + 05 | 只恢复 Recorder venv、软链、后端配置、笔记关联与 autocommit |
| `--editor-only` | 00 + 02 + 03 | 只恢复基础包检查、Neovim/Tree-sitter/MLIR LSP、29 个插件 |
| `--shell-only` | 01 | 只恢复 Zsh / Oh My Zsh / 主题与配置 |

六个模块的职责：

- `00-base.sh`：OS/架构/glibc/Python 3.11 校验；缺系统包才 `apt`；`~/.local/bin`。
- `01-zsh.sh`：校验并解压 OMZ、zsh-autosuggestions、zsh-syntax-highlighting；安装 `environment/config/zshrc`（已存在则保留）。
- `02-editor-tools.sh`：解压 Neovim 0.12.7、Tree-sitter CLI、MLIR LSP、21 个编译好的 parser。
- `03-nvim-plugins.sh`：恢复 29 个插件仓库，生成可移植 Neovim 配置（`~/.config/nvim-vimarsh`），逐个校验 commit。
- `04-recorder.sh`：创建 Recorder venv，离线安装 26 个锁定依赖，建立 CLI / Agent Skill 软链，生成不含凭据的 `backend.json`，导入自检。
- `05-notebook.sh`：建立 `~/org/research-log` 软链，设置本地 Git 身份与 `researchlog.autocommit=true`。

## 8. Neovim、Tree-sitter、MLIR LSP

**Neovim**（配置目录名为 `nvim-vimarsh`，必须用 `NVIM_APPNAME` 启用）：

```bash
NVIM_APPNAME=nvim-vimarsh nvim
```

- 插件版本由 `environment/locks/lazy-lock.json` 锁定，恢复后 29 个仓库逐一校验 commit。
- 默认离线：`DAEMON_ONLINE_TOOLS` 未设为 `1` 时，不自动下载插件、不刷新 Mason 注册表。
- 需要在线安装工具时：`DAEMON_ONLINE_TOOLS=1 NVIM_APPNAME=nvim-vimarsh nvim`。

**Tree-sitter**（直接用随仓库恢复的 parser 解析文件）：

```bash
tree-sitter parse \
  --lib-path ~/.local/share/nvim-vimarsh/site/parser/mlir.so \
  --lang-name mlir \
  square.mlir
```

**MLIR LSP**（标准 LSP over stdio，可用任意 LSP 客户端接入；Neovim 通过 `nvim-lspconfig` 配置 `mlir-lsp`）：

```bash
mlir-lsp     # stdin/stdout 上接受 Content-Length 分帧的 JSON-RPC
```

能力（已实测）：`textDocument/definition` 可把 `%0` 的使用位置定位到其 SSA 定义（`arith.mulf` 结果），无非法 IR 时 0 诊断，改为未声明的 `%missing` 后返回诊断 `use of undeclared SSA value name`。

## 9. DeepSeek API Key 安全配置

Recorder 通过 HTTPS 调用 DeepSeek 的 `/chat/completions`。凭据解析顺序（`backend.py`）：

1. 环境变量：`bearer_env`（默认 `DEEPSEEK_API_KEY`）存在则使用。
2. 可选 `bearer_file`：文件中读取 token。
3. 都没有则在启动时报错，不会静默降级。

推荐做法：

```bash
# 写入 shell 私有配置（不要写进仓库）
export DEEPSEEK_API_KEY="sk-..."
```

- `~/.config/org-research-log/backend.json` 由 bootstrap 以 `0600` 从 `research-recorder/backend.example.json` 复制，**只含 endpoint 与模型名，不含密钥**。
- 仓库 `.gitignore` 已忽略 `.env*`、`*.key`、`*.pem`、`credentials.json`、`auth.json`、`id_rsa`、`secrets/`、venv 与日志。
- 提交前可自查：`git grep -nE 'sk-[A-Za-z0-9]{20,}|PRIVATE KEY|DEEPSEEK_API_KEY *='`
- 不要把 Key 放进 Org 笔记、Skill 说明或 Recorder 日志。

## 10. Windows DSH Skill 安装

1. 把仓库中的 `agents/dsh/org-research-log/SKILL.md` 复制到：

   ```
   C:\Users\<用户名>\.dsh\skills\org-research-log\SKILL.md
   ```

2. 确保 DSH 已配置可用的 SSH 主机别名（本仓库示例为 `hb01`）；Skill 内所有命令都通过 `ssh_exec(alias="hb01")` 在服务器上执行。
3. DSH 的 Skill 目录会被自动监听（新增文件无需重启），新会话即可在 catalog 中看到 `org-research-log`。
4. 验证：在 DSH 中让 Agent “记录这次科研讨论”，应看到 `Queued turn <uuid>`，再轮询到 `done=true`。

注意：Skill 文本中固定了 `hb01` 别名；如果服务器别名不同，需同步修改 SKILL.md 的 Execution environment 与命令示例。

## 11. SSH alias 配置及更换服务器

`~/.ssh/config` 示例（与 DSH 的 `ssh` 插件共用同一份配置）：

```sshconfig
Host hb01
  HostName hb01-ssh.gpuhome.cc
  User root
  Port 30142
  LocalForward 8088 127.0.0.1:8088
  Compression yes
  ServerAliveInterval 30
  ServerAliveCountMax 3
  TCPKeepAlive yes
```

更换服务器时只改 `HostName` / `User` / `Port`（`LocalForward` 按需保留），然后：

```bash
ssh -G hb01            # 检查解析结果
ssh hb01               # 验证登录
```

如果需要新别名（如 `hz02`），除新增 Host 段外，还要把 DSH Skill 里的 `hb01` 全部替换。

## 12. ChatGPT 外部 JSON 导入

ChatGPT 不能直接执行远端命令，因此采用“对话导出 → 手动提交”的方式。约定 JSON 四字段：

```json
{
  "source": "ChatGPT",
  "turn_id": "chatgpt-<topic>-<date>-001",
  "user": "用户原始问题……",
  "assistant": "助手原始回答……"
}
```

要求：

- `source` 与 `turn_id` 必须稳定可复现，同一轮对话重复导入必须相同（内部用 `uuid5(NAMESPACE_URL, [source, turn_id])` 去重）。
- `turn_id` 必须对应具体轮次，而不是整个会话。
- 四个字段都必须是非空字符串，否则 `handoff.py` 直接拒绝。
- JSON 必须以合法 UTF-8 传入，推荐在远端用 quoted heredoc（`<<'JSON_IMPORT'`）避免引号/换行/Shell 注入。

提交后由 DSH Skill 轮询状态，成功后可检查：

```bash
git -C ~/org/research-log log -1 --stat
grep -n 'chatgpt-<topic>-<date>-001' ~/org/research-log/note-log.org
```

## 13. Org Notebook 组织结构

`research-log/note-log.org` 是普通 Org 文件，与仓库共享 Git 历史。固定三个一级标题：

```org
* Daily progress        ← ** 日期 → *** 证据条目（:idea: :result: :decision: …）
* Paper notes           ← ** 论文主题 → 证据链接列表
* Idea Book of Vimarsh Sathia ← ** 研究主题 → 证据链接列表
```

证据条目结构：

```org
*** 标题  :result:
:PROPERTIES:
:CUSTOM_ID: rl-<key>
:ID: rl-<key>
:SOURCE: <source>
:END:
  说明文字（可用 [[id:…][…]] 链接相关条目）
```

- `:kind:` 取值：`result` / `decision` / `progress` / `hypothesis` / `idea` / `question` / `correction`。
- 主题（Paper / Idea）下的每个 bullet 形如 `- [日期] 结论 [[id:rl-…][evidence]]`。
- 从既有主题派生新主题时，会写入 `Branched from [[id:<父条目>][original entry]]. <原因>`。
- `save()` 使用临时文件 + `os.replace` 原子替换，并对目录 inode 加锁；失败时原文件逐字节不变。

## 14. 日常科研记录工作流

1. 正常进行科研对话（DSH / Codex / ChatGPT）。
2. 当讨论已有明确结论时，显式说：“记录这次科研讨论”或“保存科研笔记”。
3. Agent 加载 `org-research-log` Skill，整理 `source` / `turn_id` / `user` / `assistant`（原始问答，可附摘要；禁止编造）。
4. Agent 通过 `ssh_exec` 在服务器上执行 `submit`，得到 `Queued turn <uuid>`。
5. Agent 每 2 秒轮询 `~/.local/state/org-research-log/<uuid>.json`，最多 120 秒；只有 `done=true` 才算完成。
6. 完成后核对 `note-log.org` 的 diff 与 `git log -1`（autocommit 应产生 `Update research notebook`）。
7. 需要同步到 GitHub 时手动 `git push`（见第 16 节）。

## 15. 单个失败任务的安全恢复

先看状态，不要盲目重跑：

```bash
QUEUE="$HOME/.local/state/org-research-log"
ls -l "$QUEUE"/*.json
python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("done:", d.get("done"))' "$QUEUE/<uuid>.json"
```

恢复单个任务（不会调用模型；若 `records` 已持久化则直接跳过 plan）：

```bash
"$HOME/.local/share/org-research-log/venv/bin/python" \
  "$HOME/.local/bin/org-research-log" worker "$QUEUE/<uuid>.json"
```

注意：

- **只恢复单个任务**；`org-research-log retry` 会遍历整个队列重投，不要使用。
- 先确认没有其他 worker 正在处理同一 job（`ps aux | grep handoff.py`）。
- 不要手工把 `done` 改成 `true`，也不要删除历史任务文件。
- 成功后同样检查笔记 diff 与 Git commit。

## 16. 自动 Git Commit 与手动 Push

- `05-notebook.sh` 设置仓库级 `git config --local researchlog.autocommit true`。
- Recorder 保存成功后只提交 `research-log/note-log.org`，提交信息固定为 `Update research notebook`（`git commit --only`，不会扫入其他改动）。
- **不会自动 Push**；推送到 GitHub 需手动执行：

```bash
git -C ~/org/research-log push origin main
```

没有配置 Deploy Key 时，push 会失败；这不会影响本地记录。

## 17. 本地 Patch 管理与上游升级

- 补丁：`patches/org-research-log/0001-fix-branch-parent-id.patch`（`git diff` 格式）。
- 说明：`patches/org-research-log/README.md`（作者版本、触发条件、根因、语义、测试结果、升级步骤）。
- 当前补丁内容：
  1. 分支父条目校验从 `:CUSTOM_ID:` 改为 `:ID:`（覆盖只有 `:ID:` 的 Idea 主题）；
  2. 新增“Idea 主题不能 branch from 自身”的守卫。

升级上游时（`upstream/archives/dotfiles.bundle` 换成新版本后）：

```bash
cd upstream/dotfiles
git apply --check --reverse ../../patches/org-research-log/0001-fix-branch-parent-id.patch  # 先确认补丁可逆
git apply --check ../../patches/org-research-log/0001-fix-branch-parent-id.patch
git apply ../../patches/org-research-log/0001-fix-branch-parent-id.patch
cd ../..
python3 -m unittest discover -s research-recorder/tests -v
```

若上游已修复同一问题，删除补丁并在 `patches/org-research-log/README.md` 记录该变化。

## 18. 自动化回归测试

```bash
cd daemon-research-workspace
python3 -m unittest discover -s research-recorder/tests -v
```

- 测试覆盖：Daily 父条目、只有 `:ID:` 的 Idea 主题、迁移后旧 daily 条目、未知父、evidence 自引用、Idea 主题自引用、重复保存幂等、保存失败不破坏原文件、既有 origin 不被覆盖。
- 使用 `CAPTURE_MODULE=/path/to/pristine/capture.py` 可对**补丁前**的源码跑同一套测试，用于复现问题。

## 19. 已通过的实际验收结果（2026-12-06，独立 HOME）

在 `/root/v1-accept-20261206-044138`（全新 HOME 与 XDG 目录），从当前 Git 仓库重新 clone 后执行 `bash bootstrap.sh --full`：

| 验收项 | 结果 |
| --- | --- |
| Bootstrap 退出码 / 耗时 | `0` / 9.8 s |
| 恢复模块 | 6 / 6 成功 |
| Neovim | 0.12.7 |
| 插件 commit 校验 | 29 / 29 |
| Tree-sitter Parser | 21 / 21 存在 |
| MLIR 解析 | `tree-sitter parse` 成功解析 `square.mlir` |
| MLIR LSP 定义查询 | `%0` → `arith.mulf` 的 SSA 定义（line 1, col 2–4） |
| MLIR LSP 非法诊断 | `use of undeclared SSA value name`（severity 1） |
| Python 依赖 | 26 个锁定依赖全部安装，`pip check` 无冲突 |
| DSPy | 3.5.0 |
| Recorder 源码 | 使用含补丁版本（capture.py sha256 `bbf5845a…`） |
| 9 项回归测试 | 9 / 9 OK |
| Notebook 关联 | `~/org/research-log` → 测试仓库 `research-log/` |
| `researchlog.autocommit` | `true` |
| 模型调用 | 无（bootstrap 不访问 API） |
| 正式 Notebook | 未使用；临时测试仓库独立 |

说明：这是**同一台服务器上的独立 HOME 测试**，不是跨服务器验证；正式 Notebook、正式 Recorder 状态与 API Key 均未被触碰。

## 20. 当前限制与未验证功能

1. 未做真正的**跨服务器**恢复测试（仅验证同一台机器上的全新 HOME）。
2. 未验证 Windows 原生 / WSL 上的 Recorder（依赖 Linux venv、`fcntl`、软链）。
3. MLIR LSP 的 **Triton Dialect** 完整语义支持尚未验证（仅验证基础 MLIR 语法与通用 SSA 诊断）。
4. MLIR LSP 目前通过独立 stdio 客户端验收；编辑器内的完整交互（跳转、hover、补全）未逐项验证。
5. Bootstrap 不安装 Mason 在线工具，也不含 Codex 的自动配置；`agents/chatgpt`、`agents/codex` 目前为目录约定。
6. ChatGPT 导入是手动 JSON 提交，不是自动抓取。
7. 自动提交仅覆盖 `research-log/note-log.org`，不包含 `notes/` 中的附件；Push 始终手动。
8. 仓库归档不包含上游 LICENSE；对外分发前需向上游确认授权（见第 2 节）。
9. 恢复依赖系统已有 Python 3.11；本机由 `/opt/conda/bin/python3.11` 提供，新机器需自行准备。
10. Recorder 的 plan 阶段需要可用的 DeepSeek API Key 与网络；离线时只能恢复环境、运行回归测试，不能生成新笔记。
