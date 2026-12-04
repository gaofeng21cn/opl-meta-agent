import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

test('oma_toolkit scaffolds v2.3 Python & Node agents with zero-touch Studio metadata, PNG icon, and Guest SDK floor', () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'oma-scaffold-test-'));

  for (const runtime of ['python', 'node']) {
    const pkgId = `demo-${runtime}-agent`;
    const targetDir = path.join(tmpDir, pkgId);
    const dirFlag = runtime === 'python' ? '--output' : '--target';

    const sc = spawnSync(
      'python3',
      ['scripts/oma_toolkit.py', 'scaffold', '--id', pkgId, '--intent', 'agent', '--runtime', runtime, dirFlag, targetDir],
      { cwd: repoRoot, encoding: 'utf8' },
    );
    assert.equal(sc.status, 0, sc.stderr);

    const manifest = JSON.parse(fs.readFileSync(path.join(targetDir, 'opl-package.json'), 'utf8'));
    assert.equal(manifest.schema_version, 'opl.package.v2');
    assert.ok(manifest.identity.routing_summary?.['zh-CN']);
    assert.ok(Array.isArray(manifest.identity.default_prompts) && manifest.identity.default_prompts.length > 0);
    assert.equal(manifest.identity.home_shortcuts?.[0]?.target?.ref, pkgId);
    assert.equal(manifest.host_hints?.codex?.sync_enabled, true);

    const iconBytes = fs.readFileSync(path.join(targetDir, manifest.identity.icon));
    assert.equal(iconBytes.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])), true);
    assert.equal(iconBytes.length <= 256 * 1024, true);

    const stages = JSON.parse(fs.readFileSync(path.join(targetDir, 'agent/stages/manifest.json'), 'utf8'));
    assert.equal(stages.surface_kind, 'opl_standard_agent_declarative_stage_manifest');
    assert.ok(Array.isArray(stages.execution_tracks?.express));
    for (const st of stages.stages) {
      assert.equal('executor' in st, false);
      assert.equal('model' in st, false);
      assert.ok(Array.isArray(st.dependency_skill_ids));
    }

    const helperRun = spawnSync(path.join(targetDir, 'bin', `${pkgId}-helper`), ['status'], {
      cwd: targetDir,
      encoding: 'utf8',
    });
    assert.equal(helperRun.status, 0, helperRun.stderr);
    const helperOut = JSON.parse(helperRun.stdout);
    assert.equal(helperOut.status, 'ready');
    assert.equal(helperOut.data.ref, 'status');

    const diag = spawnSync(
      'python3',
      ['scripts/oma_toolkit.py', 'diagnose-repo', '--repo', targetDir, '--json'],
      { cwd: repoRoot, encoding: 'utf8' },
    );
    assert.equal(diag.status, 0, diag.stderr);
    const body = JSON.parse(diag.stdout);
    assert.equal(body.ok, true);
    assert.equal(body.broken_ref_count, 0);
    assert.deepEqual(body.findings, []);
  }
});

test('oma_toolkit diagnose-repo detects deprecated scholar_skill_ids, hardcoded carriers, and forbidden plugins mirrors', () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'oma-diag-test-'));
  const targetDir = path.join(tmpDir, 'legacy-agent');
  spawnSync(
    'python3',
    ['scripts/oma_toolkit.py', 'scaffold', '--id', 'legacy-agent', '--output', targetDir],
    { cwd: repoRoot, encoding: 'utf8' },
  );

  const stagesPath = path.join(targetDir, 'agent/stages/manifest.json');
  const stages = JSON.parse(fs.readFileSync(stagesPath, 'utf8'));
  stages.stages[0].scholar_skill_ids = ['old-med-skill'];
  stages.stages[0].executor = 'antigravity';
  fs.writeFileSync(stagesPath, JSON.stringify(stages, null, 2), 'utf8');
  fs.mkdirSync(path.join(targetDir, 'plugins', 'legacy-agent'), { recursive: true });

  const diag = spawnSync(
    'python3',
    ['scripts/oma_toolkit.py', 'diagnose-repo', '--repo', targetDir, '--json'],
    { cwd: repoRoot, encoding: 'utf8' },
  );
  assert.equal(diag.status, 1);
  const body = JSON.parse(diag.stdout);
  assert.equal(body.ok, false);
  const codes = new Set(body.findings.map((f) => f.code));
  assert.equal(codes.has('deprecated_scholar_skill_ids'), true);
  assert.equal(codes.has('hardcoded_stage_carrier'), true);
  assert.equal(codes.has('forbidden_plugins_mirror'), true);
});
