<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-meta-agent-logo-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-meta-agent-logo.webp" />
    <img src="assets/branding/opl-meta-agent-logo.webp" alt="OPL Meta Agent logo" width="132" decoding="async" />
  </picture>
</p>

<p align="center"><a href="./README.md">English</a> | <strong>中文</strong></p>

<h1 align="center">OPL Meta Agent</h1>

OPL Meta Agent（OMA）是 OPL 的智能体开发、接管与持续进化母机：既能从一句话需求、既有仓库或线上失败反馈出发，自主完成设计、实现、真实业务样例评测与回归修复，也为 OPL Foundry 提供标准的 `AgentBlueprint`、`EvalSpec` 与 `EvolutionProposal` 语义协议。

- **适用对象：** 需要新建领域智能体、无损接管已有仓库，或依据真实使用反馈持续改进智能体的作者与维护者。
- **输入内容：** 一句话业务目标、待接管的既有智能体目录，或智能体在真实任务中漏提/出错的反馈。
- **交付成果：** 经过真实业务样例验证、立即可用的 `opl.package.v2` 智能体（或无退化的演进候选版本），以及配套的 Foundry 行为评测证据与协议对象。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-meta-agent-overview-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-meta-agent-overview.webp" />
    <img src="assets/branding/opl-meta-agent-overview.webp" alt="OPL Meta Agent 工作流总览" width="100%" decoding="async" loading="lazy" />
  </picture>
</p>

## 以真实业务结果为完成标准

在授权工作区中，OMA 根据业务样例编写代码、提示词和技能。接管已有项目时，`adopt-repo` 补齐缺失项并保留用户修改。改进智能体时，模型先复现问题，再修改实现，用原有用例和新增样例复测。[设计和执行的分工](docs/architecture.md)

`verify-agent` 运行测试并报告失败原因。严格模式要求有实际输出断言。命令、动作或运行探针失败时，总分达标也不能通过。本地评测与独立评审分别记录，未执行的评审标为 `not_run`。

## 从一句话开始

> “帮我接管这个会议纪要智能体仓库，复现它漏提负责人和截止日期的问题，完成修复并用回归样例证明没有退化。”

请先安装 **[One Person Lab App](https://github.com/gaofeng21cn/one-person-lab-app/releases/latest)**，再从 OPL 软件中心安装 **OPL Meta Agent**。在工作区点击「构建与迭代智能体」（`engineer-agent`），直接用自然语言描述需求即可。

<details>
<summary>开发者 / CLI 等效用法（弹性任务轨道与 Foundry 真实行为评测）</summary>

开发环境需要 Node.js 和 Python 3.11 或更新版本。工具箱可以使用同级的 `one-person-lab` 源码仓库或已安装的 Foundry 扩展。也可以将 `OPL_FRAMEWORK_ROOT` 指向 Framework 源码根目录。评测会执行目标项目中的命令，请使用已授权的可信仓库。

在支持快捷入口的 Framework 上，可以使用以下命令。

```bash
# 快捷入口启动（自动绑定 --agent oma）
opl runway start --workspace <workspace_id> --title "Engineer agent" --goal engineer-agent

# 一句话新建 / 接管 / 改进（自动按任务类型匹配精简执行轨道，无需跑满全部八个阶段）
opl runway start --workspace <workspace_id> --agent oma --title "新建会议纪要智能体" --goal "帮我做一个提取会议纪要负责人、截止日期和待办事项的智能体"
opl runway start --workspace <workspace_id> --agent oma --track express_improve --title "修复漏提问题" --goal "最近这个智能体总是漏掉重要信息，复现并修复"

# 一站式仓库诊断、真实业务行为评测与基线回归对比（需已链接/安装 opl-foundry 扩展）
python3 scripts/oma_toolkit.py verify-agent --repo <target_agent_dir> --require-behavioral-cases
opl foundry eval <target_agent_dir>
opl foundry compare --baseline <baseline_dir> --candidate <candidate_dir>
```

</details>

[文档导览](docs/README.md) · [当前验收进展](docs/active/oma-ideal-state-gap-plan.md)
