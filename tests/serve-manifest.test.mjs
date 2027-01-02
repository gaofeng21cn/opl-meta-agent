import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const toolkit = path.join(repoRoot, 'scripts', 'oma_toolkit.py');
const schemaPath = path.join(repoRoot, 'contracts', 'serve-manifest.v1.schema.json');

function tempPkg(t, id, { intent = 'agent', mutatePkg, actionCatalog } = {}) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'oma-serve-manifest-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  const sc = spawnSync(
    'python3',
    [toolkit, 'scaffold', '--id', id, '--intent', intent, '--runtime', 'python', '--output', dir],
    { cwd: repoRoot, encoding: 'utf8' },
  );
  assert.equal(sc.status, 0, sc.stderr || sc.stdout);
  if (mutatePkg) {
    const pkgFile = path.join(dir, 'opl-package.json');
    const pkg = JSON.parse(fs.readFileSync(pkgFile, 'utf8'));
    mutatePkg(pkg);
    fs.writeFileSync(pkgFile, JSON.stringify(pkg, null, 2));
  }
  if (actionCatalog !== undefined) {
    const contractsDir = path.join(dir, 'contracts');
    fs.mkdirSync(contractsDir, { recursive: true });
    fs.writeFileSync(path.join(contractsDir, 'action_catalog.json'), JSON.stringify(actionCatalog, null, 2));
  }
  return dir;
}

function writeReceipt(dir, ok = true) {
  const receiptPath = path.join(dir, '.eval-receipt.json');
  fs.writeFileSync(receiptPath, JSON.stringify({
    ok,
    candidate_digest: 'sha256:' + 'a'.repeat(64),
    evaluation: { ok },
  }));
  return receiptPath;
}

function runExport(args) {
  return spawnSync('python3', [toolkit, 'export-serve-manifest', ...args], {
    cwd: repoRoot,
    encoding: 'utf8',
  });
}

test('serve-manifest.v1 schema is valid Draft 2020-12 JSON with aligned enums', () => {
  const schema = JSON.parse(fs.readFileSync(schemaPath, 'utf8'));
  assert.equal(schema.$id, 'urn:opl:serve-manifest:v1');
  assert.deepEqual(schema.$defs.webuiTemplate.enum, [
    'medical-consult',
    'research-studio',
    'chat-copilot',
    'task-report',
    'headless-api',
  ]);
  assert.deepEqual(schema.$defs.authMode.enum, [
    'public_demo',
    'invite_code',
    'email_password',
    'external_oidc',
  ]);
  assert.deepEqual(schema.$defs.codeExecAdapter.enum, [
    'none',
    'constrained_local',
    'opensandbox_fabric',
  ]);
});

test('medical package auto-derives medical-consult, strict_phi, invite_code, and blocks public_demo', (t) => {
  const dir = tempPkg(t, 'med-triage-agent', {
    mutatePkg: (pkg) => {
      pkg.identity.keywords = ['medical', 'triage'];
    },
    actionCatalog: {
      actions: [
        {
          id: 'triage',
          execution_scope: { kind: 'work_item', alias_fields: ['case_id'] },
          data_class: ['clinical'],
          streaming: true,
        },
      ],
    },
  });
  const receipt = writeReceipt(dir, true);
  const res = runExport(['--repo', dir, '--eval-receipt', receipt]);
  assert.equal(res.status, 0, res.stderr || res.stdout);
  const out = JSON.parse(res.stdout);
  assert.equal(out.ok, true);
  assert.ok(out.warnings.includes('default_medical_disclaimer_applied'));

  const manifest = JSON.parse(fs.readFileSync(path.join(dir, 'contracts', 'serve_manifest.json'), 'utf8'));
  assert.equal(manifest.schema_version, 'opl.serve_manifest.v1');
  assert.equal(manifest.ui.recommended_template, 'medical-consult');
  assert.equal(manifest.auth_recommendation.recommended_mode, 'invite_code');
  assert.equal(manifest.medical_review_gate.enabled, true);
  assert.equal(manifest.medical_review_gate.phi_redaction_level, 'strict_phi');
  assert.equal(manifest.medical_review_gate.require_human_signoff_before_release, true);
  assert.deepEqual(manifest.medical_review_gate.review_states, [
    'draft', 'needs_review', 'accepted', 'rejected', 'unsafe', 'unknown', 'superseded',
  ]);
  assert.equal(manifest.execution.code_exec_required, false);
  assert.equal(manifest.io_schema.actions[0].execution_scope, 'work_item');

  const proj = manifest.stack_profile_projection;
  assert.equal(proj.schema_version, 'opl.service_stack_profile.v1');
  assert.equal(proj.webui_template, 'medical-consult');
  assert.equal(proj.isolation_tier, 'tier_a_shared_process');
  assert.equal(proj.code_exec.adapter, 'none');
  assert.equal(proj.auth.owner_admin_path, '/_owner_admin');
  assert.equal(proj.persistence.root_path, '/var/lib/opl-serve');
  assert.equal(proj.source_manifest_ref.foundry_eval_passed, true);

  // Attempting to weaken auth to public_demo must fail closed.
  const weakened = runExport(['--repo', dir, '--eval-receipt', receipt, '--auth', 'public_demo']);
  assert.equal(weakened.status, 1);
  assert.equal(JSON.parse(weakened.stdout).error, 'medical_gate_forbids_public_demo');

  // Switching template must keep medical_review_gate enabled.
  const switched = runExport(['--repo', dir, '--eval-receipt', receipt, '--template', 'chat-copilot']);
  assert.equal(switched.status, 0, switched.stdout);
  assert.equal(JSON.parse(switched.stdout).manifest.medical_review_gate.enabled, true);
});

test('code-exec action auto-derives research-studio and tier_b_code_exec constrained_local', (t) => {
  const dir = tempPkg(t, 'stats-lab-agent', {
    actionCatalog: {
      actions: [
        {
          id: 'plot_cohort',
          capabilities: ['python_sandbox', 'plotting'],
          input_schema: { type: 'object', properties: { file: { type: 'string' } } },
          output_schema: { type: 'object', properties: { figure: { type: 'string' } } },
          streaming: false,
          long_running: true,
        },
      ],
    },
  });
  const receipt = writeReceipt(dir, true);
  const res = runExport(['--repo', dir, '--eval-receipt', receipt, '--auth', 'public_demo']);
  assert.equal(res.status, 0, res.stderr || res.stdout);
  const manifest = JSON.parse(res.stdout).manifest;
  assert.equal(manifest.execution.code_exec_required, true);
  assert.equal(manifest.execution.recommended_adapter, 'constrained_local');
  assert.equal(manifest.ui.recommended_template, 'research-studio');
  assert.equal(manifest.stack_profile_projection.isolation_tier, 'tier_b_code_exec');
  assert.equal(manifest.stack_profile_projection.code_exec.adapter, 'constrained_local');
  // public_demo tightens daily requests and exec seconds for code_exec workloads.
  assert.equal(manifest.auth_recommendation.default_quotas.max_requests_per_day, 10);
  assert.equal(manifest.execution.max_exec_seconds, 15);
});

test('missing eval receipt fails closed unless --allow-draft-preview is explicit', (t) => {
  const dir = tempPkg(t, 'draft-agent', { intent: 'channel' });
  const blocked = runExport(['--repo', dir]);
  assert.equal(blocked.status, 1);
  assert.equal(JSON.parse(blocked.stdout).error, 'eval_receipt_gate_failed');

  const draft = runExport(['--repo', dir, '--allow-draft-preview']);
  assert.equal(draft.status, 0, draft.stdout);
  const manifest = JSON.parse(draft.stdout).manifest;
  assert.equal(manifest.ui.recommended_template, 'headless-api');
  assert.equal(manifest.package.foundry_eval_passed, false);
  assert.equal(manifest.stack_profile_projection.source_manifest_ref.foundry_eval_passed, false);
});

test('exporter rejects secret-like fields and private host leaks fail-closed', (t) => {
  const dir = tempPkg(t, 'leaky-agent', {
    actionCatalog: {
      actions: [
        {
          id: 'bad',
          api_key: 'placeholder-not-allowed',
        },
      ],
    },
  });
  const receipt = writeReceipt(dir, true);
  const res = runExport(['--repo', dir, '--eval-receipt', receipt]);
  assert.equal(res.status, 1);
  assert.equal(JSON.parse(res.stdout).error, 'forbidden_sensitive_content');
});

test('long-running non-streaming action derives task-report template', (t) => {
  const dir = tempPkg(t, 'report-agent', {
    actionCatalog: {
      actions: [
        {
          id: 'build_report',
          streaming: false,
          long_running: true,
        },
      ],
    },
  });
  const receipt = writeReceipt(dir, true);
  const res = runExport(['--repo', dir, '--eval-receipt', receipt]);
  assert.equal(res.status, 0, res.stdout);
  assert.equal(JSON.parse(res.stdout).manifest.ui.recommended_template, 'task-report');
});
