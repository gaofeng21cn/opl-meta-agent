<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-meta-agent-logo-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-meta-agent-logo.webp" />
    <img src="assets/branding/opl-meta-agent-logo.webp" alt="OPL Meta Agent logo" width="132" decoding="async" />
  </picture>
</p>

<p align="center"><a href="./README.md">English</a> | <strong>中文</strong></p>

<h1 align="center">OPL Meta Agent</h1>

OPL Meta Agent 帮智能体开发者把一个工作目标变成可审阅、可评测的设计，也可以接手既有智能体，依据真实运行证据提出下一版改进。

- **适用对象：** 正在设计新智能体或持续改进既有智能体的领域智能体作者与维护者。
- **输入内容：** 目标能力与验收标准，或既有智能体在真实运行中偏离目标的运行证据。
- **交付成果：** 可审阅的 `AgentBlueprint` 与 `EvalSpec`，或基于证据的 `EvolutionProposal`，随后交由 OPL Foundry 构建候选并开展独立评测。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-meta-agent-overview-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-meta-agent-overview.webp" />
    <img src="assets/branding/opl-meta-agent-overview.webp" alt="OPL Meta Agent 工作流总览" width="100%" decoding="async" loading="lazy" />
  </picture>
</p>

## 让设计经得起评测

新建智能体时，OMA 把目标、权限、工作阶段和评测条件写进蓝图。改进已有智能体时，它从具体的运行结果找出差距，将判断依据和改进建议交给维护者审阅。既有知识和项目资料继续由原负责人维护。

维护者确定要实现的行为和验收标准。OMA 交付智能体蓝图或改进提案。OPL Foundry 根据设计生成候选实现、执行独立评测并保存结果，给维护者提供决定是否激活或继续修改的依据。[设计和执行的分工](docs/architecture.md)

## 从一个智能体开始

> “接手这个已经在用的智能体。根据这次运行结果，找出它在哪一步偏离目标，给我一版改进提案和能验证它的评测条件。”

请先安装 **[One Person Lab App](https://github.com/gaofeng21cn/one-person-lab-app/releases/latest)**，再从 OPL 软件中心安装 **OPL Meta Agent**。在工作区中直接发起 `engineer-agent`，即可选择新建、接手或改进智能体，无需配置命令行。

<details>
<summary>开发者 / CLI 等效用法（使用自己准备的请求文件）</summary>

也可以在终端直接调用 `engineer-agent`，发起可查询的 OPL Foundry 运行：

```bash
opl runway start --workspace <workspace_id> --title "Engineer agent" --goal engineer-agent
```

</details>

[文档导览](docs/README.md) · [当前验收进展](docs/active/oma-ideal-state-gap-plan.md)
