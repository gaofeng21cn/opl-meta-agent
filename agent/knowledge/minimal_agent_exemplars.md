# OPL 标准智能体 Minimal Profile 黄金范例与反过度工程准则（v2.1）

## 1. 架构设计正反对照（Governance Bloat vs. Elastic Minimal Slice）

- **过度工程反例（严禁复辟）**：
  - 还没写一行领域工具代码，先造 15 个无人消费的 `contracts/*_governance.json`、强制 8 个纯文书串行阶段、对用户本地笔记/草稿加 `source_drifted` SHA-256 哈希防改锁、把外部可选人设包硬编码为强依赖。
- **Progress First 精品正例（保下限、争上限、弹性开放）**：
  - **最小闭环四件套（L0 保下限）**：`opl-package.json` + 精简 `agent/stages/manifest.json`（含 `express` 快车道与 `role` 分工）+ 渐进披露 `SKILL.md`（配 2–3 组黄金正反范例）+ Python 标准库确定性工具（在起草阶段收尾即完成内联微修）。
  - **开放槽位与渐进增益（L1/L2）**：面向普通工作区文件槽位读写，可选依赖包或外部 MCP 有则自动点亮、无则静默降级零阻断。

## 2. 确定性工具箱必跑闭环
- 新建智能体骨架：优先运行 `python3 scripts/oma_toolkit.py scaffold --id <id> --target <dir>` 一键生成 Foundry 100% 合规骨架。
- 诊断既有智能体：首阶段及收尾阶段必跑 `python3 scripts/oma_toolkit.py diagnose-repo <dir>`，确保断链数 `broken_ref_count == 0`、无裸 GUI 启动器、无反用户编辑哈希锁。
