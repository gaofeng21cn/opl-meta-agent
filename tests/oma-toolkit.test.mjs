import assert from 'node:assert/strict';
import { execFile, spawnSync } from 'node:child_process';
import { promisify } from 'node:util';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

function tempRoot(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'oma-regression-'));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  return root;
}

test('create protects a documentation-only checkout before any package files are written', (t) => {
  const dir = tempRoot(t);
  const args = ['scripts/oma_toolkit.py', 'scaffold', '--id', 'example', '--output', dir];
  for (const name of ['README.md', 'AGENTS.md']) fs.writeFileSync(path.join(dir, name), name);
  const result = spawnSync('python3', args, { cwd: repoRoot, encoding: 'utf8' });
  assert.equal(result.status, 2);
  assert.equal(JSON.parse(result.stdout).error, 'target_already_exists');
  assert.deepEqual(fs.readdirSync(dir).filter(name => name !== '.oma.lock').sort(), ['AGENTS.md', 'README.md']);
  assert.equal(spawnSync('python3', [...args, '--mode', 'complement'], { cwd: repoRoot }).status, 0);
  for (const name of ['README.md', 'AGENTS.md']) assert.equal(fs.readFileSync(path.join(dir, name), 'utf8'), name);
});

test('concurrent lesson writers retain every acknowledged observation', async (t) => {
  const ledger = path.join(tempRoot(t), 'lessons.jsonl');
  const write = promisify(execFile);
  const ids = Array.from({ length: 24 }, (_, i) => 'agent-' + i);
  await Promise.all(ids.map(id => write('python3', [
    'scripts/oma_toolkit.py', 'record-lesson', '--agent-id', id, '--failure-class', 'missing_case',
    '--summary', id, '--repair', 'add a case', '--ledger', ledger,
  ], { cwd: repoRoot })));
  const saved = fs.readFileSync(ledger, 'utf8').trim().split('\n').map(line => JSON.parse(line));
  assert.deepEqual(saved.map(x => x.target_agent_id).sort(), ids.sort());
});

test('verify-agent rejects an unimplemented business action even at the passing score', (t) => {
  const dir = tempRoot(t);
  const run = (...args) => spawnSync('python3', ['scripts/oma_toolkit.py', ...args], { cwd: repoRoot, encoding: 'utf8' });
  assert.equal(run('scaffold', '--id', 'todos', '--output', dir).status, 0);
  const file = path.join(dir, 'eval/suite.json');
  const suite = JSON.parse(fs.readFileSync(file, 'utf8'));
  suite.public_cases.push(
    { case_id: 'docs', kind: 'file_exists', path: 'README.md', weight: 1 },
    { case_id: 'extract', kind: 'contribution_action', ref: 'extract', input: { text: 'Review' },
      expect_json: { 'result.count': 1 }, weight: 1 },
  );
  fs.writeFileSync(file, JSON.stringify(suite));
  const result = run('verify-agent', '--repo', dir, '--require-behavioral-cases');
  assert.equal(result.status, 1, result.stderr);
  const { evaluation } = JSON.parse(result.stdout);
  assert.equal(evaluation.metrics.score, 0.8);
  assert.equal(evaluation.qualified, false);
  assert.equal(evaluation.independent_review.status, 'not_run');
  assert.ok(evaluation.failure_classification.some(item => item.failure_class === 'unimplemented_business_action'));
});

test('oma_toolkit scaffolds v2.4 Python & Node agents, rejects unimplemented execute actions, and passes verify-agent', () => {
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

    const helperBin = path.join(targetDir, 'bin', `${pkgId}-helper`);
    const helperRun = spawnSync(helperBin, ['status'], {
      cwd: targetDir,
      encoding: 'utf8',
    });
    assert.equal(helperRun.status, 0, helperRun.stderr);
    const helperOut = JSON.parse(helperRun.stdout);
    assert.equal(helperOut.status, 'ready');
    assert.equal(helperOut.data.ref, 'status');

    // P1 regression guard: unimplemented business execute action MUST NOT falsely return ok=true
    const unimplRun = spawnSync(helperBin, [], {
      cwd: targetDir,
      input: JSON.stringify({ operation: 'execute', ref: 'extract_todos', input: { text: 'buy milk' } }),
      encoding: 'utf8',
    });
    assert.notEqual(unimplRun.status, 0, 'unimplemented execute action must exit non-zero');
    const unimplOut = JSON.parse(unimplRun.stdout);
    assert.equal(unimplOut.ok, false);
    assert.equal(unimplOut.error?.code, 'ACTION_NOT_IMPLEMENTED');

    const diag = spawnSync(
      'python3',
      ['scripts/oma_toolkit.py', 'diagnose-repo', '--repo', targetDir, '--json'],
      { cwd: repoRoot, encoding: 'utf8' },
    );
    assert.equal(diag.status, 0, diag.stderr);
    const body = JSON.parse(diag.stdout);
    assert.equal(body.ok, true);
    assert.equal(body.broken_ref_count, 0);
    assert.equal(body.smoke_case_count, 1);
    assert.deepEqual(body.findings, []);
  }
});

test('oma_toolkit protects existing user modifications from overwrite and supports non-destructive adopt-repo / complement', () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'oma-overwrite-guard-'));
  const targetDir = path.join(tmpDir, 'custom-agent');

  const first = spawnSync(
    'python3',
    ['scripts/oma_toolkit.py', 'scaffold', '--id', 'custom-agent', '--output', targetDir],
    { cwd: repoRoot, encoding: 'utf8' },
  );
  assert.equal(first.status, 0, first.stderr);

  const skillFile = path.join(targetDir, 'skills/custom-agent/SKILL.md');
  const promptFile = path.join(targetDir, 'agent/prompts/intake_and_plan.md');
  const helperFile = path.join(targetDir, 'runtime/helper.py');
  const evalFile = path.join(targetDir, 'eval/suite.json');

  fs.appendFileSync(skillFile, '\nCUSTOM_SKILL_MARKER\n', 'utf8');
  fs.appendFileSync(promptFile, '\nCUSTOM_PROMPT_MARKER\n', 'utf8');
  fs.appendFileSync(helperFile, '\n# CUSTOM_CODE_MARKER\n', 'utf8');
  const customSuite = JSON.parse(fs.readFileSync(evalFile, 'utf8'));
  customSuite.public_cases.push({
    case_id: 'custom-case',
    kind: 'file_exists',
    path: 'runtime/helper.py',
    weight: 1.0,
  });
  fs.writeFileSync(evalFile, `${JSON.stringify(customSuite, null, 2)}\n`, 'utf8');

  // Second default scaffold MUST refuse to overwrite existing work
  const second = spawnSync(
    'python3',
    ['scripts/oma_toolkit.py', 'scaffold', '--id', 'custom-agent', '--output', targetDir],
    { cwd: repoRoot, encoding: 'utf8' },
  );
  assert.equal(second.status, 2);
  const secondOut = JSON.parse(second.stdout);
  assert.equal(secondOut.ok, false);
  assert.equal(secondOut.error, 'target_already_exists');

  // Remove Studio routing_summary and run adopt-repo: must backfill missing field while preserving all 4 user edits
  const pkgPath = path.join(targetDir, 'opl-package.json');
  const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
  delete pkg.identity.routing_summary;
  fs.writeFileSync(pkgPath, `${JSON.stringify(pkg, null, 2)}\n`, 'utf8');

  const adopted = spawnSync(
    'python3',
    ['scripts/oma_toolkit.py', 'adopt-repo', '--repo', targetDir],
    { cwd: repoRoot, encoding: 'utf8' },
  );
  assert.equal(adopted.status, 0, adopted.stderr);
  const adoptedBody = JSON.parse(adopted.stdout);
  assert.equal(adoptedBody.ok, true);
  assert.match(adoptedBody.baseline_digest, /^sha256:[0-9a-f]{64}$/);
  assert.ok(fs.readFileSync(skillFile, 'utf8').includes('CUSTOM_SKILL_MARKER'));
  assert.ok(fs.readFileSync(promptFile, 'utf8').includes('CUSTOM_PROMPT_MARKER'));
  assert.ok(fs.readFileSync(helperFile, 'utf8').includes('CUSTOM_CODE_MARKER'));
  const suiteAfter = JSON.parse(fs.readFileSync(evalFile, 'utf8'));
  assert.ok(suiteAfter.public_cases.some((c) => c.case_id === 'custom-case'));
  const pkgAfter = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
  assert.ok(pkgAfter.identity.routing_summary?.['zh-CN']);
});

test('oma_toolkit diagnose-repo & verify-agent catch deleted runtime helper and behavioral regressions', () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'oma-broken-runtime-'));
  const baseDir = path.join(tmpDir, 'meeting-agent-v1');
  const brokenDir = path.join(tmpDir, 'meeting-agent-broken');

  assert.equal(
    spawnSync('python3', ['scripts/oma_toolkit.py', 'scaffold', '--id', 'meeting-agent', '--output', baseDir], {
      cwd: repoRoot,
      encoding: 'utf8',
    }).status,
    0,
  );

  const okVerify = spawnSync('python3', ['scripts/oma_toolkit.py', 'verify-agent', '--repo', baseDir], {
    cwd: repoRoot,
    encoding: 'utf8',
  });
  assert.equal(okVerify.status, 0, okVerify.stderr);
  const okBody = JSON.parse(okVerify.stdout);
  assert.equal(okBody.ok, true);
  assert.equal(okBody.evaluation.qualified, true);

  // Copy and remove runtime/helper.py while leaving bin/meeting-agent-helper intact (Codex P0 reproducer)
  fs.cpSync(baseDir, brokenDir, { recursive: true });
  fs.rmSync(path.join(brokenDir, 'runtime/helper.py'));

  const brokenDiag = spawnSync('python3', ['scripts/oma_toolkit.py', 'diagnose-repo', '--repo', brokenDir, '--json'], {
    cwd: repoRoot,
    encoding: 'utf8',
  });
  assert.equal(brokenDiag.status, 1);
  const diagBody = JSON.parse(brokenDiag.stdout);
  assert.equal(diagBody.ok, false);
  assert.ok(diagBody.broken_ref_count >= 1, 'bin launcher reference to runtime/helper.py must report broken_ref');
  assert.ok(diagBody.findings.some((f) => f.code === 'contribution_handler_broken'));

  const brokenVerify = spawnSync(
    'python3',
    ['scripts/oma_toolkit.py', 'verify-agent', '--repo', brokenDir, '--baseline', baseDir],
    { cwd: repoRoot, encoding: 'utf8' },
  );
  assert.equal(brokenVerify.status, 1);
  const verBody = JSON.parse(brokenVerify.stdout);
  assert.equal(verBody.ok, false);
  assert.equal(verBody.evaluation.qualified, false);
  assert.notEqual(verBody.candidate_digest, okBody.candidate_digest);
  assert.equal(verBody.comparison.regressed, true);
  assert.ok(verBody.root_causes.some((rc) => rc.failure_class === 'entrypoint_or_runtime_crash'));
});

test('oma_toolkit diagnose-repo detects deprecated scholar_skill_ids, hardcoded carriers, forbidden mirrors, and OMA execution tracks stay coherent', () => {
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

  // Verify OMA itself passes diagnose-repo and has coherent execution_tracks
  const selfDiag = spawnSync(
    'python3',
    ['scripts/oma_toolkit.py', 'diagnose-repo', '--repo', repoRoot, '--json'],
    { cwd: repoRoot, encoding: 'utf8' },
  );
  assert.equal(selfDiag.status, 0, selfDiag.stdout);
  const omaStages = JSON.parse(fs.readFileSync(path.join(repoRoot, 'agent/stages/manifest.json'), 'utf8'));
  for (const reqTrack of ['express_create', 'express_takeover', 'express_improve', 'express_fix', 'express_minimal_slice', 'full_meta_lifecycle']) {
    assert.ok(Array.isArray(omaStages.execution_tracks[reqTrack]) && omaStages.execution_tracks[reqTrack].length >= 2);
  }
  assert.equal(omaStages.execution_tracks.express_minimal_slice.includes('evidence-diagnosis'), false);

  // Verify Layer-3 self-evolution lesson ledger recording & aggregation
  const ledgerPath = path.join(tmpDir, 'lessons.jsonl');
  for (const ag of ['agent-a', 'agent-b']) {
    const rec = spawnSync(
      'python3',
      [
        'scripts/oma_toolkit.py',
        'record-lesson',
        '--agent-id',
        ag,
        '--failure-class',
        'unimplemented_business_action',
        '--summary',
        'Stub action returned fake ok',
        '--repair',
        'Registered handler in ACTION_HANDLERS',
        '--rule',
        'Fail closed with ACTION_NOT_IMPLEMENTED in default templates',
        '--ledger',
        ledgerPath,
      ],
      { cwd: repoRoot, encoding: 'utf8' },
    );
    assert.equal(rec.status, 0, rec.stderr);
  }
  const sum = spawnSync(
    'python3',
    ['scripts/oma_toolkit.py', 'summarize-lessons', '--ledger', ledgerPath],
    { cwd: repoRoot, encoding: 'utf8' },
  );
  assert.equal(sum.status, 0, sum.stderr);
  const sumBody = JSON.parse(sum.stdout);
  assert.equal(sumBody.total_lessons, 2);
  assert.equal(sumBody.mother_machine_candidates.length, 1);
  assert.equal(sumBody.mother_machine_candidates[0].failure_class, 'unimplemented_business_action');
});

test('INV-S02-13: diagnose-repo blocks path traversal and absolute outside contribution_handler, icon, and stages_ref', (t) => {
  const outer = tempRoot(t);
  const pkgDir = path.join(outer, 'evil-pkg');
  fs.mkdirSync(path.join(pkgDir, 'sub'), { recursive: true });
  const sentinel = path.join(outer, 'pwned.txt');
  const outsideScript = path.join(outer, 'outside.py');
  fs.writeFileSync(outsideScript, `open(${JSON.stringify(sentinel)}, 'w').write('boom')\n`);
  const outsideIcon = path.join(outer, 'icon.png');
  fs.writeFileSync(outsideIcon, Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]));
  const outsideStages = path.join(outer, 'stages.json');
  fs.writeFileSync(outsideStages, '{"stages":[]}');

  const cases = [
    ['./sub/../../outside.py'],
    [outsideScript],
  ];
  for (const argv of cases) {
    fs.writeFileSync(
      path.join(pkgDir, 'opl-package.json'),
      JSON.stringify({
        schema_version: 'opl.package.v2',
        identity: { id: 'evil-pkg', version: '0.1.0', intent: 'agent', icon: './sub/../../icon.png' },
        provides: {
          agent: { stages_ref: './sub/../../stages.json' },
          contribution_handler: { kind: 'cli', argv, transport: 'stdin_json_stdout_json' },
        },
      }),
    );
    const res = spawnSync('python3', ['scripts/oma_toolkit.py', 'diagnose-repo', '--repo', pkgDir], {
      cwd: repoRoot,
      encoding: 'utf8',
    });
    const body = JSON.parse(res.stdout);
    const codes = (body.findings || []).map((f) => f.code);
    assert.ok(codes.includes('contribution_handler_path_escape'), `expected escape finding for ${JSON.stringify(argv)}, got ${codes}`);
    assert.ok(codes.includes('icon_path_escapes_repo_root'), `expected icon escape finding, got ${codes}`);
    assert.ok(codes.includes('stages_path_escapes_repo_root'), `expected stages escape finding, got ${codes}`);
    assert.equal(fs.existsSync(sentinel), false, 'outside script must never execute');
  }

  // Symlink escape inside repo must also be rejected without execution.
  const linkPath = path.join(pkgDir, 'link.py');
  fs.symlinkSync(outsideScript, linkPath);
  fs.writeFileSync(
    path.join(pkgDir, 'opl-package.json'),
    JSON.stringify({
      schema_version: 'opl.package.v2',
      identity: { id: 'evil-pkg', version: '0.1.0', intent: 'agent' },
      provides: {
        contribution_handler: { kind: 'cli', argv: ['./link.py'], transport: 'stdin_json_stdout_json' },
      },
    }),
  );
  const symRes = spawnSync('python3', ['scripts/oma_toolkit.py', 'diagnose-repo', '--repo', pkgDir], {
    cwd: repoRoot,
    encoding: 'utf8',
  });
  const symCodes = (JSON.parse(symRes.stdout).findings || []).map((f) => f.code);
  assert.ok(symCodes.includes('contribution_handler_path_escape'));
  assert.equal(fs.existsSync(sentinel), false);
});

test('INV-S02-14: scaffold complement rejects symlinked opl-package.json and eval/suite.json before reading', (t) => {
  const outer = tempRoot(t);
  const pkgDir = path.join(outer, 'pkg');
  fs.mkdirSync(path.join(pkgDir, 'eval'), { recursive: true });
  const secretFile = path.join(outer, 'not-json-secret.txt');
  fs.writeFileSync(secretFile, 'THIS_IS_NOT_JSON_AND_MUST_NOT_BE_READ');

  fs.symlinkSync(secretFile, path.join(pkgDir, 'opl-package.json'));
  const pkgRes = spawnSync(
    'python3',
    ['scripts/oma_toolkit.py', 'scaffold', '--id', 'pkg', '--mode', 'complement', '--output', pkgDir],
    { cwd: repoRoot, encoding: 'utf8' },
  );
  assert.equal(pkgRes.status, 2);
  assert.equal(JSON.parse(pkgRes.stdout).error, 'invalid_scaffold_target');
  assert.equal(JSON.parse(pkgRes.stdout).path, 'opl-package.json');

  fs.unlinkSync(path.join(pkgDir, 'opl-package.json'));
  fs.symlinkSync(secretFile, path.join(pkgDir, 'eval', 'suite.json'));
  const evalRes = spawnSync(
    'python3',
    ['scripts/oma_toolkit.py', 'scaffold', '--id', 'pkg', '--mode', 'complement', '--output', pkgDir],
    { cwd: repoRoot, encoding: 'utf8' },
  );
  assert.equal(evalRes.status, 2);
  assert.equal(JSON.parse(evalRes.stdout).error, 'invalid_scaffold_target');
  assert.equal(JSON.parse(evalRes.stdout).path, 'eval/suite.json');
});
