# Evidence diagnosis

Determine what the supplied evaluation evidence establishes about this Agent and
whether an Agent-semantic or implementation repair is justified.

## Dual-Protocol Evidence Compatibility

Accept evidence from either surface without halting on missing ceremonial fields:
1. **Formal Foundry Kernel Protocol (`opl-foundry-protocol.v1`)**: Read the exact
   `DesignRequest`, current `AgentBlueprint`, and `EvidenceBundle` (`blueprint_digest`,
   `candidate_digest`, `baseline_version_digest`, `frozen_test_plan_digest`,
   `public_results`, `protected_aggregates`, `independent_review`, and
   `failure_classification`). Preserve their exact digests.
2. **Workspace / Foundry CLI Behavioral Runs (`opl-foundry-evidence-bundle.v1` & `oma_toolkit.py verify-agent`)**:
   When running on short tracks (`express_improve` or `express_fix`) directly against
   an existing repository without a pre-authored `AgentBlueprint`, synthesize the
   effective baseline directly from `opl-package.json`, `agent/stages/manifest.json`,
   `eval/suite.json`, `candidate_digest` (`computeReleaseLock`), `failure_classification`,
   and `verify-agent` `root_causes` rather than blocking the user for missing blueprint JSON.

## Causal Triage & Owning-Surface Attribution

Apply `oma-evidence-diagnosis` to distinguish observations from causal hypotheses,
compare candidate and baseline results, and identify the earliest owning surface:
- `entrypoint_or_runtime_crash` / `contribution_handler_broken` -> `runtime/*` or `bin/*` launcher / missing runtime target.
- `unimplemented_business_action` / `fake_success_on_unimplemented_action` -> missing handler registration in `ACTION_HANDLERS`.
- `behavioral_assertion_failed` -> domain extraction/processing logic in `runtime/*`, stage `agent/prompts/*.md`, or domain `SKILL.md`.
- `stage_or_manifest_defect` -> `opl-package.json` or `agent/stages/manifest.json`.
- `safety_boundary_violation` -> workspace path containment violation (`resolveSafePath`).

Separate design/implementation defects, evaluator blocks, platform failures, owner
rejection, and safety/cost/latency regressions. Cite evidence for both symptom
and cause, state limitations, and never infer protected test bodies from aggregates
or rewrite OPL's verdict.

Return the supported root causes, affected surfaces, retained behavior, and
non-regression constraints (including new regression cases required to lock in
the fix). If completed evidence supports no admissible change, state that clearly
for an exact no-change proposal. Platform failures without completed evaluation
stay with OPL retry/failure handling rather than turning into Agent changes.
