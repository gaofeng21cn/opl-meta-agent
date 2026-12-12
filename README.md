<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-meta-agent-logo-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-meta-agent-logo.webp" />
    <img src="assets/branding/opl-meta-agent-logo.webp" alt="OPL Meta Agent logo" width="132" decoding="async" />
  </picture>
</p>

<p align="center"><strong>English</strong> | <a href="./README.zh-CN.md">中文</a></p>

<h1 align="center">OPL Meta Agent</h1>

OPL Meta Agent (OMA) turns a plain-language goal, an existing repository, or real failure feedback into a working, behaviorally verified OPL agent — while supplying formal `AgentBlueprint`, `EvalSpec`, and `EvolutionProposal` semantics to OPL Foundry.

- **Who it's for:** Domain agent authors and maintainers creating a new agent, adopting an existing repository, or evolving an agent from real usage feedback.
- **What goes in:** A one-sentence domain requirement, an existing repository path to take over, or concrete failure observations.
- **What you get:** A runnable, behaviorally tested `opl.package.v2` agent (or non-regressed evolution candidate) backed by executable `opl foundry eval` / `compare` evidence, plus formal Foundry protocol objects when invoked by OPL Foundry.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-meta-agent-overview-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-meta-agent-overview.webp" />
    <img src="assets/branding/opl-meta-agent-overview.webp" alt="OPL Meta Agent workflow overview" width="100%" decoding="async" loading="lazy" />
  </picture>
</p>

## Design, build, and verify on real outcomes

In an authorized workspace the model implements the action, prompts and skill using real examples. To improve an agent, reproduce the reported failure, edit the implementation and rerun the original and new cases. `adopt-repo` fills in missing package surfaces while preserving user edits. [Design and execution responsibilities](docs/architecture.md)

`verify-agent` runs checks and reports failures. Strict verification requires output assertions. A failed command, action or runtime probe blocks qualification even when the score meets the threshold. Local evaluation records an outstanding independent review as `not_run`.

## Start with an agent

> “Take over this agent repository, reproduce why it misses action owners in meeting notes, fix the extractor, and verify no regression against baseline.”

Install **[One Person Lab App](https://github.com/gaofeng21cn/one-person-lab-app/releases/latest)** first, then install **OPL Meta Agent** from the OPL Software Center. Launch **Engineer Agent** (`engineer-agent`) in your workspace and describe your goal in one sentence.

<details>
<summary>Developer / CLI usage (Runway task tracks & Foundry verification)</summary>

Use Node.js and Python 3.11 or later. The toolkit can use a sibling `one-person-lab` checkout or an installed Foundry extension. Set `OPL_FRAMEWORK_ROOT` to select a Framework source directory explicitly. Evaluation executes project commands, so use trusted targets you are authorized to run.

```bash
# Shortcut launch (auto-binds --agent oma)
opl runway start --workspace <workspace_id> --title "Engineer agent" --goal engineer-agent

# Natural-language create / takeover / improve (auto-selects matching execution track)
opl runway start --workspace <workspace_id> --agent oma --title "Create meeting agent" --goal "Create an agent that extracts owners and deadlines from meeting notes"
opl runway start --workspace <workspace_id> --agent oma --track express_improve --title "Fix missed owners" --goal "Fix missed action-item owners and add regression cases"

# Closed-loop behavioral evaluation & baseline comparison (requires opl-foundry linked/installed)
python3 scripts/oma_toolkit.py verify-agent --repo <target_agent_dir> --require-behavioral-cases
opl foundry eval <target_agent_dir>
opl foundry compare --baseline <baseline_dir> --candidate <candidate_dir>
```

</details>

[Documentation](docs/README.md) · [Acceptance progress](docs/active/oma-ideal-state-gap-plan.md)
