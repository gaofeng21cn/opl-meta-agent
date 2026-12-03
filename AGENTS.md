# OPL Meta Agent (OMA)

OPL 智能体设计、接管与演进母机（`opl.package.v2`，`identity.id=oma`）。

## Progress First 智能体孵化宪法
- **最小充分包契约（Tier 2 Minimal Profile）**：新建或演进标准智能体仅生成 `opl-package.json`、`agent/stages/manifest.json`、主 `SKILL.md` 及真实执行代码，严禁生成无运行时消费者的治理 JSON（如 `pack_compiler_input`、`owner_receipt_contract`、`stage_quality_cycle_policy`）或周期性 `qualification.yml`。
- **零本地文件哈希锁**：严禁在本地智能体、管家或工作区工具中对用户自有的笔记、手稿、媒体或配置设计防用户手工编辑的 SHA-256 阻断锁。
- **验证入口**：运行 `bash scripts/verify.sh full`。
