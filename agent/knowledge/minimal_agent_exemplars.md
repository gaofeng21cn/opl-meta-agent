# OPL 标准智能体 v2.4 开放基座黄金范例、真实业务验收与自进化准则

## 1. 架构设计正反对照（Governance & Stub Theater vs. Verified Closed-Loop Agent）

- **严禁复辟的五大反例**：
  - 未写核心领域方法前先造无人消费的 `contracts/*_governance.json` 或手写私有阶段执行循环；
  - 在阶段清单中写死具体执行器或旧模型名（`executor` / `model`），或继续使用废弃字段 `scholar_skill_ids`；
  - 私自复制 `opl_framework` 目录、手写 `ensure_opl_client` 寻路，或对用户本地笔记加 `source_drifted` SHA-256 防改锁；
  - **虚假成功（Stub `ok: true`）**：`contribution_handler` 对未实现的业务 `execute` 动作一律返回 `ok: true`，或 `eval/suite.json` 仅检查 `opl-package.json` 结构而不运行任何真实业务输入样例；
  - **破坏性覆盖（Blind `scaffold` Overwrite）**：在已有智能体仓库直接无保护重跑生成逻辑，冲掉已编写的业务代码、提示词、专业技能与评测用例。

- **v2.4 开放基座精品正例（保下限、争上限、真实业务闭环）**：
  - **自描述零改代码挂载（Zero-Touch Studio Mounting）**：`opl-package.json` 完整声明 `<= 256 KB` 合规光栅图标（PNG/WebP/JPEG）、双语 `name`/`summary`/`routing_summary`、`default_prompts`、`home_shortcuts`（`target.kind="agent"`）与 `host_hints.codex`。
  - **无载体绑定声明式阶段与弹性轨道**：使用 `opl_standard_agent_declarative_stage_manifest` 声明 `express` 快车道与 `full` 完整轨道，跨包技能通过 `dependency_skill_ids` 组合。
  - **双语 Guest SDK 优先复用 + 未实现动作显式拒绝**：Python 智能体按需加载 `opl_client.helpers`（Node 智能体加载 `@opl/guest-sdk`），裸机回退标准库；所有业务动作显式注册在 `ACTION_HANDLERS`，未实现动作必须返回 `ok: false` 与 `error.code = "ACTION_NOT_IMPLEMENTED"`（非零退出码）。
  - **真实业务结果作为唯一交付标准**：`eval/suite.json` 除结构与 `contribution_smoke` 外，必须包含基于真实业务样例（`fixture_files`）的 `contribution_action` 或 `command` 用例，断言业务字段（如负责人、截止日期、提取条目数、输出产物内容）。

## 2. 确定性工具箱必跑闭环（`scripts/oma_toolkit.py`）

- **新建标准智能体骨架（默认防覆盖保护）**：
  - `python3 scripts/oma_toolkit.py scaffold --id <id> --runtime python|node --output <dir>`
  - 若目标目录已存在实现文件，默认拒绝覆盖（返回 `target_already_exists`）；增量补齐请用 `--mode complement`，确需重置才显式传 `--force`。
- **无损接管既有智能体仓库**：
  - `python3 scripts/oma_toolkit.py adopt-repo --repo <dir>`
  - 自动保留既有技能、提示词、执行代码与评测用例，仅补齐缺失的 v2.4 零触达元数据与基础 smoke 用例，并输出整包 `baseline_digest`。
- **深度诊断与真实行为闭环验证**：
  - 仓库结构与运行探针诊断：`python3 scripts/oma_toolkit.py diagnose-repo --repo <dir> --strict-behavioral --json`
  - 一站式行为评测与基线回归对比：`python3 scripts/oma_toolkit.py verify-agent --repo <dir> [--baseline <baseline_dir>] --require-behavioral-cases`
- **OMA 母机第三层自进化经验账本**：
  - 记录跨智能体典型故障与模板改进规则：`python3 scripts/oma_toolkit.py record-lesson --agent-id <id> --failure-class <cls> --summary "<现象>" --repair "<修复>" --rule "<母机防呆规则>"`
  - 汇总高频共性缺陷反哺母机模板：`python3 scripts/oma_toolkit.py summarize-lessons`
