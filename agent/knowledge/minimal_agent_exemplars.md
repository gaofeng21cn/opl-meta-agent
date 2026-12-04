# OPL 标准智能体 v2.3 开放基座黄金范例与反重复造轮子准则

## 1. 架构设计正反对照（Governance & Wheel Bloat vs. Zero-Touch Open Slice）

- **过度工程与耦合反例（严禁复辟）**：
  - 未写核心领域方法前先造十余个无人消费的 `contracts/*_governance.json` 或手写私有阶段执行循环；
  - 在阶段清单中写死具体执行器或旧模型名（`executor` / `model`），或继续使用医学垂类旧字段 `scholar_skill_ids`；
  - 私自复制 `opl_framework` 目录、手写 `ensure_opl_client` 寻路、手写 JSON 原子落盘或工作区越界校验；
  - 对用户本地笔记与草稿加 `source_drifted` SHA-256 防改锁，或将 `opl-persona` 等可选外部上下文包硬编码为强依赖；
  - 遗漏 `identity.icon`、`routing_summary`、`default_prompts`、`home_shortcuts`，导致装入 `opld` 后无法在桌面端自动生成席位与启动卡片。

- **v2.3 开放基座精品正例（保下限、争上限、保持弹性和开放）**：
  - **自描述零改代码挂载（Zero-Touch Studio Mounting）**：`opl-package.json` 完整声明小于等于 `256 KB` 的合规光栅图标（PNG/WebP/JPEG）、双语 `name`/`summary`/`routing_summary`、`default_prompts`、`home_shortcuts`（`target.kind="agent"`）与 `host_hints.codex`，装入 `opld` 即自动透出内联图标并点亮桌面端席位与启动器。
  - **无载体绑定声明式阶段与跨包技能拼装**：使用 `opl_standard_agent_declarative_stage_manifest` 声明 `express` 快车道与 `producer`/`reviewer` 分工，跨包技能统一通过通用字段 `dependency_skill_ids` 按需组合，绝不在阶段内硬编码特定载体或模型。
  - **双语 Guest SDK 优先复用与上下限兼备**：Python 智能体直接按需加载 `opld` 自动注入的 `opl_client.helpers`（Node 智能体加载 `@opl/guest-sdk`），复用受控路径读写、原子 JSON、并发文件锁、Frontmatter 解析与响应信封；存在成熟第三方库（如 `FastMCP`、`python-frontmatter`、`filelock`）时优先走上限，裸机环境自动回退标准库保下限。
  - **系统特权与富交互边界清晰**：涉及桌面 UI 操控、辅助功能或硬件外设的场景一律通过外部标准 MCP/CUA 驱动契约委托宿主执行；常规面板优先复用声明式贡献视图与 `@opl/mcp-app-shared`，仅在确有专业画布需求时封装独立标准 MCP App。

## 2. 确定性工具箱必跑闭环

- **新建标准智能体骨架（支持 Python 与 Node 双语模板）**：
  - Python 模板：`python3 scripts/oma_toolkit.py scaffold --id <id> --runtime python --output <dir>`
  - Node 模板：`python3 scripts/oma_toolkit.py scaffold --id <id> --runtime node --output <dir>`（兼容 `--target <dir>` 别名）
- **诊断既有智能体仓库**：首阶段与收尾阶段必跑 `python3 scripts/oma_toolkit.py diagnose-repo --repo <dir> --json`，确保断链数 `broken_ref_count == 0`、无遗留 `plugins/` 镜像、无废弃 `scholar_skill_ids` 或硬编码载体模型、无私有 `opl_framework` 重复轮子、无反用户编辑哈希锁。
