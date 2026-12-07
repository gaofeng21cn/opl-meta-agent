<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-meta-agent-logo-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-meta-agent-logo.webp" />
    <img src="assets/branding/opl-meta-agent-logo.webp" alt="OPL Meta Agent logo" width="132" decoding="async" />
  </picture>
</p>

<p align="center"><strong>English</strong> | <a href="./README.zh-CN.md">中文</a></p>

<h1 align="center">OPL Meta Agent</h1>

OPL Meta Agent helps agent developers turn a working goal into a design they can review and evaluate. It can also take over an existing agent and propose improvements based on real run evidence.

- **Who it's for:** Domain agent authors and maintainers creating a new agent or refining an existing one.
- **What goes in:** A target capability with acceptance criteria, or real run evidence showing where an existing agent fell short.
- **What you get:** A reviewable `AgentBlueprint` and `EvalSpec`, or an evidence-backed `EvolutionProposal` whose candidate is built and tested in OPL Foundry.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-meta-agent-overview-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-meta-agent-overview.webp" />
    <img src="assets/branding/opl-meta-agent-overview.webp" alt="OPL Meta Agent workflow overview" width="100%" decoding="async" loading="lazy" />
  </picture>
</p>

## Design for evaluation

When you start a new agent, OMA puts the goal, authority, stages, and evaluation criteria into a blueprint. For an existing agent, it looks at specific outcomes from a run and returns its diagnosis and a proposed revision for review. Existing knowledge and project documents stay with their owners.

Maintainers define the behavior they want and the criteria they will use to accept it. OMA delivers a blueprint or an improvement proposal. OPL Foundry builds a candidate from that design, runs an independent evaluation, and records the evidence maintainers need to decide whether to activate the candidate or revise it again. [Design and execution responsibilities](docs/architecture.md)

## Start with an agent

> “Take over this agent we already use. From this run, identify where it diverged from the goal and propose an improvement with evaluation criteria that will show whether it worked.”

Install **[One Person Lab App](https://github.com/gaofeng21cn/one-person-lab-app/releases/latest)** first, then install **OPL Meta Agent** from the OPL Software Center. From your workspace, launch `engineer-agent` to create, take over, or improve an agent — no terminal setup required.

<details>
<summary>Developer / CLI equivalent (using a prepared request file)</summary>

Run `engineer-agent` from your terminal to start an OPL Foundry run you can inspect:

```bash
opl runway start --workspace <workspace_id> --title "Engineer agent" --goal engineer-agent
```

</details>

[Documentation](docs/README.md) · [Acceptance progress](docs/active/oma-ideal-state-gap-plan.md)
