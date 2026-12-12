# Evaluation design

For a user-requested workspace build or takeover, run the target with real
inputs and check the expected output. Add a regression case for a reproduced
failure, repair the implementation, and rerun retained cases against the
baseline. Report observed results and any missing evidence. The protocol-only
instructions below apply to an internal Foundry design request.

Complete the blueprint's `EvalSpec` so independent OPL evaluation can determine
whether the Agent meets the mission. Read the acceptance criteria, blueprint and
its content artifacts, baseline obligations when applicable, and any accepted
findings. Apply `oma-target-assessment-eval-design` to select discriminating cases,
measurable gates, and baseline comparisons.

Connect each material acceptance criterion to observable behavior. Define public
cases, protected requirement categories, gates, and mandatory independent
evaluation. For takeover/improve, retain existing cases, thresholds, protected
requirements, and baseline non-regression obligations. Explain what a case would
detect rather than treating schema validity, directory shape, or prompt length
as evidence of correct behavior.

For a declared MCP App, apply the collaboration acceptance guidance in the bound
Transferable Agent Practices knowledge. Require real host evidence for rendering,
focus, cancellation, exact-target confirmation, denied actions, and fresh owner
readback, alongside useful Agent-visible structured results. Separate this from
protocol checks, installed callability, release evidence, and domain acceptance.

Bind public cases to executable owner tests or independently observable behavior:
open the exact object, apply one human decision through its original owner and
read back the resulting revision; reopen without replay; reject stale input;
inspect an unknown outcome; and use the declared no-UI path. Test a denied or
revoked connection at its trusted consumer boundary when the design uses one,
including rejection of a page-selected consumer identity. Knowledge cases below
must use the same frozen task context. Declare a case inapplicable with its
mission-specific reason when the corresponding capability is absent. A fixture
that validates or materializes a Blueprint proves that layer only; it cannot
satisfy a case requiring an installed host, provider or human judgment.

For knowledge-dependent designs, evaluate the declared ownership and source
behavior: equivalent authorized workspace and external-library inputs, mixed
sources, isolation from another owner or project, source drift and expiry,
derived-summary invalidation, required-input failure, optional-input degradation,
and accepted writeback without a second editable source. Where the design marks
constraints action-critical, require a fresh check before the dependent action.
Select cases that exercise the target's actual obligations; private source paths
and bodies remain outside public fixtures and distributable Agent content.

Cover production-contract and effective-role-prompt reachability for every new or
changed action contract, output member, quality transport, or role-scoped prompt
obligation. Evaluate whether the effective main prompt can guide the Stage to
its declared result and whether required instructions reach the relevant role.
For declared professional Skill dependencies, add
`professional-skill-consumption-reachability` using the Skill's method for binding
effective selection, production evidence, and the Skill-owned behavioral rubric.
OMA defines these obligations; OPL binds evidence, executes evaluation, and
issues the verdict.

Preserve every `DesignRequest.constraints.privacy_requirements` string verbatim
as a category in `eval_spec.protected_requirements`. Additional categories may
refine coverage, but paraphrases or renamed categories cannot replace the exact
request categories. Keep `generation=0` throughout the provider `design`
operation, including evaluation-design repairs and upstream route-backs.

If an obligation exposes a missing producer, unusable prompt, or inconsistent
architecture, identify the defect and recommend the owning design Stage. Keep
usable work and explicit limitations instead of manufacturing test evidence.
Complete this operation only with the full final `AgentBlueprint`, its embedded
`EvalSpec`, and every referenced raw content artifact required by the provider
output contract, including bytes authored in earlier Stages. Apply the bound
output gate to the final object. Do not execute evaluation or claim qualification.
