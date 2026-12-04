import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

test('oma_toolkit scaffolds a Minimal Profile v2 agent with zero broken refs', () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'oma-scaffold-test-'));
  const targetDir = path.join(tmpDir, 'demo-agent');

  const sc = spawnSync(
    'python3',
    ['scripts/oma_toolkit.py', 'scaffold', '--id', 'demo-agent', '--intent', 'agent', '--output', targetDir],
    { cwd: repoRoot, encoding: 'utf8' }
  );
  assert.equal(sc.status, 0, sc.stderr);

  const diag = spawnSync(
    'python3',
    ['scripts/oma_toolkit.py', 'diagnose-repo', '--repo', targetDir, '--json'],
    { cwd: repoRoot, encoding: 'utf8' }
  );
  assert.equal(diag.status, 0, diag.stderr);
  const body = JSON.parse(diag.stdout);
  assert.equal(body.ok, true);
  assert.equal(body.broken_ref_count, 0);
});
