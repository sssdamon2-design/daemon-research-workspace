# Changelog

本文件记录 daemon Research Workspace 的版本变化。格式参考 Keep a Changelog，版本号遵循语义化版本。

## [1.0.0] — 2026-12-06

首个可复现、可验证、可重复使用的科研工作空间版本。工作流在本版本冻结，后续进入 Triton + Enzyme-JAX 自动微分项目复现。

### Added

- **单仓库工作空间结构**：`environment/`、`upstream/`、`research-log/`、`research-recorder/`、`patches/`、`agents/`。
- **`bootstrap.sh` 四种恢复模式**：`--full`、`--recorder-only`、`--editor-only`、`--shell-only`。
- **六个恢复模块**：`00-base`（系统与 Python 3.11 校验）、`01-zsh`、`02-editor-tools`、`03-nvim-plugins`、`04-recorder`、`05-notebook`。
- **离线资产与锁文件**：Zsh / Oh My Zsh、Neovim 0.12.7、Tree-sitter 0.27.2、MLIR LSP 0.1.2、21 个 Tree-sitter parser、29 个 Neovim 插件、26 个 Python wheels；对应 `SHA256SUMS` / `RUNTIME-SHA256SUMS` / `lazy-lock.json` / `recorder-requirements.lock.txt`。
- **上游归档**：`upstream/archives/dotfiles.bundle`（作者 dotfiles，固定 Commit `2d128848…`，SHA-256 `834201cc…`）。
- **Recorder**：venv 自动创建、CLI 与 Agent Skill 软链（`~/.agents/skills`、`~/.claude/skills`）、不含凭据的 `backend.json`、导入自检（DSPy 3.5.0）。
- **科研笔记**：`research-log/note-log.org` 纳入同一 Git 历史；`~/org/research-log` 软链；`researchlog.autocommit=true`。
- **DSH Skill**：`agents/dsh/org-research-log/SKILL.md`，通过 `ssh_exec` 远程执行、`turn_id` 幂等、轮询与超时规则、外部对话导入章节。
- **ChatGPT 外部导入**：JSON 四字段（`source` / `turn_id` / `user` / `assistant`）、quoted heredoc 传输、`uuid5` 去重。
- **本地补丁管理**：`patches/org-research-log/0001-fix-branch-parent-id.patch` 与中文说明。
- **回归测试**：`research-recorder/tests/test_branch_parent.py`，9 个用例，支持 `CAPTURE_MODULE` 对比补丁前后。
- 中文 `README.md` 与 `CHANGELOG.md`。

### Fixed

- **Recorder 分支父条目误判**：`capture.py` 原先只识别 `:CUSTOM_ID:`，导致只有 `:ID:` 的 Idea 主题无法作为 branch 父条目，任务写入失败（`ValueError: a branch needs a distinct, existing parent entry`）。改为识别 `:ID:` 不变量，并新增“Idea 主题不能 branch from 自身”守卫。
- **两个历史失败任务恢复**：`archived-recorder-test-001`（`110b391f…`）与 V1.0 首次闭环（`14a18853…`）通过单任务 `worker` 恢复并写入笔记；未使用全局 `retry`，未修改作者源码，未手工设置 `done`。

### Changed

- Recorder 执行方式由“直接调用 `submit`”明确为“Agent 通过 `ssh_exec` 在服务器上执行”，避免在 Windows 上直接运行 Linux 路径。
- 首次闭环与外部导入的 `turn_id` 采用 `session_id/message_id` 组合，保证同一轮重复提交可去重。
- 笔记本写入与自动提交逻辑验证为仅提交 `research-log/note-log.org`。

### Verification (2026-12-06, 独立 HOME)

- 从当前 Git 仓库重新 clone 到全新目录，使用全新 `HOME` 与 `XDG_*` 执行 `bash bootstrap.sh --full`：退出码 0，耗时 9.8 秒。
- 6/6 恢复模块成功；29/29 插件 commit 一致；21/21 Tree-sitter parser 存在。
- Neovim 0.12.7、Tree-sitter 0.27.2 可实际解析 MLIR `square.mlir`。
- MLIR LSP 0.1.2（LLVM 24.0.0git）：`%0` 定义查询定位到 `arith.mulf`；非法 `%missing` 返回 `use of undeclared SSA value name`。
- 26 个 Python 依赖安装完成，`pip check` 无冲突；DSPy 3.5.0。
- Recorder 使用含本地补丁的源码（`capture.py` sha256 `bbf5845a…`）。
- 9/9 回归测试通过。
- Notebook 正确关联到测试仓库；`researchlog.autocommit=true`。
- 验收过程未调用模型、未使用正式 Notebook、未复制正式 API Key。

### Known limitations

- 未进行真正的跨服务器恢复测试（仅同机全新 HOME）。
- 未验证 Windows 原生 / WSL 下的 Recorder 运行。
- MLIR LSP 对 Triton Dialect 的完整语义支持未验证。
- 编辑器内 LSP 交互未逐项验证（仅 stdio 客户端验收）。
- Bootstrap 不安装 Mason 在线工具，不含 Codex 自动配置。
- ChatGPT 导入为手动 JSON 提交。
- 自动提交仅覆盖 `note-log.org`；Push 手动执行。
- 恢复依赖系统已有 Python 3.11。

### Upstream

- 作者：Vimarsh Sathia（`https://github.com/vimarsh6739/dotfiles`）
- 固定 Commit：`2d12884896894b55d1c5bebbd0e6bb8041178ee4`
- 上游归档：`upstream/archives/dotfiles.bundle`（sha256 `834201cc2cfe7dded84c2241c2468d295f92d774789b34d2af0dca96458b8ce6`）
- 授权说明：归档未发现仓库级 LICENSE；本仓库仅个人留档与本地修改，保留署名。
