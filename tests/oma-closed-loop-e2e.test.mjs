import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

function runOma(args, expectedCode = 0) {
  const proc = spawnSync('python3', ['scripts/oma_toolkit.py', ...args], {
    cwd: repoRoot,
    encoding: 'utf8',
  });
  assert.equal(
    proc.status,
    expectedCode,
    `Expected exit ${expectedCode}, got ${proc.status} for ${args.join(' ')}\nSTDOUT:\n${proc.stdout}\nSTDERR:\n${proc.stderr}`,
  );
  return JSON.parse(proc.stdout);
}

test('OMA verification detects missing runtime and extraction failures and rechecks a supplied fix', () => {
  const workDir = fs.mkdtempSync(path.join(os.tmpdir(), 'oma-closed-loop-e2e-'));
  try {
    const v1Dir = path.join(workDir, 'meeting-todo-extractor-v1');
    const brokenRuntimeDir = path.join(workDir, 'meeting-todo-extractor-missing-py');
    const candidateV2Dir = path.join(workDir, 'meeting-todo-extractor-v2');

    // 1. Scaffold v1
    const sc = runOma([
      'scaffold',
      '--id',
      'meeting-todo-extractor',
      '--runtime',
      'python',
      '--title-zh',
      '会议纪要待办提取智能体',
      '--title-en',
      'Meeting Todo Extractor',
      '--output',
      v1Dir,
    ]);
    assert.equal(sc.ok, true);

    // 2. Implement concrete domain handler in runtime/helper.py + behavioral eval case
    const helperPath = path.join(v1Dir, 'runtime/helper.py');
    const rawHelper = fs.readFileSync(helperPath, 'utf8');
    const v1HandlerBlock = [
      'import re',
      '',
      'def _extract_todos_action(inp: dict[str, Any], ws_root: Path, helpers: Any | None) -> dict[str, Any]:',
      '    rel_file = str(inp.get("file") or "meeting.md").lstrip("./")',
      '    src = (ws_root / rel_file).resolve()',
      '    if not str(src).startswith(str(ws_root)):',
      '        raise ValueError("Path escapes workspace")',
      '    text = src.read_text(encoding="utf-8") if src.is_file() else str(inp.get("text") or "")',
      '    todos: list[dict[str, Any]] = []',
      '    for raw_line in text.splitlines():',
      '        line = raw_line.strip()',
      '        if not (line.startswith("- [ ]") or line.startswith("- TODO:")):',
      '            continue',
      '        body = re.sub(r"^(?:- \\[ \\]|- TODO:)\\s*", "", line)',
      '        owner_m = re.search(r"(?:@|负责人[:：]\\s*)([\\w\\u4e00-\\u9fa5]+)", body)',
      '        due_m = re.search(r"(?:截止[:：]\\s*|due[:：]\\s*)(\\d{4}-\\d{2}-\\d{2})", body, re.I)',
      '        clean_task = re.sub(r"\\s*(?:@|负责人[:：]|截止[:：]|due[:：])[^，,;；|]*", "", body, flags=re.I).strip(" ，,;；|-")',
      '        todos.append({',
      '            "task": clean_task,',
      '            "owner": owner_m.group(1) if owner_m else None,',
      '            "due_date": due_m.group(1) if due_m else None,',
      '        })',
      '    out_dir = ws_root / "deliverables"',
      '    out_dir.mkdir(parents=True, exist_ok=True)',
      '    (out_dir / "todos.json").write_text(json.dumps(todos, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")',
      '    return {"count": len(todos), "todos": todos, "output_file": "deliverables/todos.json"}',
      '',
      'ACTION_HANDLERS: dict[str, ActionHandler] = {',
      '    "extract_todos": _extract_todos_action,',
      '}',
    ].join('\n');
    fs.writeFileSync(
      helperPath,
      rawHelper.replace('ACTION_HANDLERS: dict[str, ActionHandler] = {}', v1HandlerBlock),
      'utf8',
    );

    const suitePath = path.join(v1Dir, 'eval/suite.json');
    const suite = JSON.parse(fs.readFileSync(suitePath, 'utf8'));
    suite.public_cases.push({
      case_id: 'extract-standard-meeting-todos',
      kind: 'contribution_action',
      ref: 'extract_todos',
      fixture_files: {
        'notes/weekly-sync.md': [
          '# 研发周会纪要',
          '- [ ] 完成网关多租户鉴权联调 @李明 截止：2026-12-18',
          '- TODO: 补齐评测回归基准数据集 负责人：张伟 截止：2026-12-20',
        ].join('\n'),
      },
      input: { file: 'notes/weekly-sync.md' },
      expect_json: {
        'result.count': 2,
        'result.todos.0.owner': '李明',
        'result.todos.0.due_date': '2026-12-18',
        'result.todos.1.owner': '张伟',
        'result.todos.1.due_date': '2026-12-20',
      },
      expect_json_contains: {
        'result.todos.0.task': '网关多租户鉴权联调',
      },
      expect_workspace_files: ['deliverables/todos.json'],
      weight: 2.0,
    });
    fs.writeFileSync(suitePath, `${JSON.stringify(suite, null, 2)}\n`, 'utf8');

    // 3. Baseline v1 verification passes 100%
    const v1Res = runOma(['verify-agent', '--repo', v1Dir, '--require-behavioral-cases'], 0);
    assert.equal(v1Res.ok, true);
    assert.equal(v1Res.evaluation.metrics.score, 1);

    // 4. Fault A: remove runtime/helper.py -> diagnose, eval, digest, and compare all catch the regression
    fs.cpSync(v1Dir, brokenRuntimeDir, { recursive: true });
    fs.rmSync(path.join(brokenRuntimeDir, 'runtime/helper.py'));
    const brokenRes = runOma(['verify-agent', '--repo', brokenRuntimeDir, '--baseline', v1Dir], 1);
    assert.equal(brokenRes.ok, false);
    assert.equal(brokenRes.diagnosis.ok, false);
    assert.equal(brokenRes.evaluation.qualified, false);
    assert.notEqual(brokenRes.candidate_digest, v1Res.candidate_digest);
    assert.equal(brokenRes.comparison.regressed, true);

    // 5. Fault B: add real-world parenthesized owner/date regression case -> reproduce bug -> fix -> prove non-regression
    fs.cpSync(v1Dir, candidateV2Dir, { recursive: true });
    const v2PkgPath = path.join(candidateV2Dir, 'opl-package.json');
    const v2Pkg = JSON.parse(fs.readFileSync(v2PkgPath, 'utf8'));
    v2Pkg.identity.version = '0.2.0';
    fs.writeFileSync(v2PkgPath, `${JSON.stringify(v2Pkg, null, 2)}\n`, 'utf8');

    const v2SuitePath = path.join(candidateV2Dir, 'eval/suite.json');
    const v2Suite = JSON.parse(fs.readFileSync(v2SuitePath, 'utf8'));
    v2Suite.public_cases.push({
      case_id: 'extract-parenthesized-owner-and-deadline',
      kind: 'contribution_action',
      ref: 'extract_todos',
      fixture_files: {
        'notes/customer-review.md': '# 客户评审会\n- [ ] 修复导出报表乱码（王芳，2026-12-22）\n',
      },
      input: { file: 'notes/customer-review.md' },
      expect_json: {
        'result.count': 1,
        'result.todos.0.owner': '王芳',
        'result.todos.0.due_date': '2026-12-22',
      },
      weight: 2.0,
    });
    fs.writeFileSync(v2SuitePath, `${JSON.stringify(v2Suite, null, 2)}\n`, 'utf8');

    const reproRes = runOma(
      ['verify-agent', '--repo', candidateV2Dir, '--baseline', v1Dir, '--require-behavioral-cases'],
      1,
    );
    assert.equal(reproRes.ok, false);
    assert.equal(reproRes.comparison.regressed, true);
    assert.ok(reproRes.root_causes.some((rc) => rc.failure_class === 'behavioral_assertion_failed'));

    // Repair domain parser to support parenthesized (Owner, YYYY-MM-DD) while keeping @Owner / 负责人：Owner
    const v2HelperPath = path.join(candidateV2Dir, 'runtime/helper.py');
    const v2Helper = fs.readFileSync(v2HelperPath, 'utf8');
    const repairedHelper = v2Helper
      .replace(
        [
          '        owner_m = re.search(r"(?:@|负责人[:：]\\s*)([\\w\\u4e00-\\u9fa5]+)", body)',
          '        due_m = re.search(r"(?:截止[:：]\\s*|due[:：]\\s*)(\\d{4}-\\d{2}-\\d{2})", body, re.I)',
          '        clean_task = re.sub(r"\\s*(?:@|负责人[:：]|截止[:：]|due[:：])[^，,;；|]*", "", body, flags=re.I).strip(" ，,;；|-")',
          '        todos.append({',
          '            "task": clean_task,',
          '            "owner": owner_m.group(1) if owner_m else None,',
          '            "due_date": due_m.group(1) if due_m else None,',
          '        })',
        ].join('\n'),
        [
          '        paren_m = re.search(r"[（(]\\s*([\\w\\u4e00-\\u9fa5]+)\\s*[,，]\\s*(\\d{4}-\\d{2}-\\d{2})\\s*[)）]", body)',
          '        owner_m = re.search(r"(?:@|负责人[:：]\\s*)([\\w\\u4e00-\\u9fa5]+)", body)',
          '        due_m = re.search(r"(?:截止[:：]\\s*|due[:：]\\s*)(\\d{4}-\\d{2}-\\d{2})", body, re.I)',
          '        owner_val = paren_m.group(1) if paren_m else (owner_m.group(1) if owner_m else None)',
          '        due_val = paren_m.group(2) if paren_m else (due_m.group(1) if due_m else None)',
          '        clean_task = re.sub(r"[（(]\\s*[\\w\\u4e00-\\u9fa5]+\\s*[,，]\\s*\\d{4}-\\d{2}-\\d{2}\\s*[)）]", "", body)',
          '        clean_task = re.sub(r"\\s*(?:@|负责人[:：]|截止[:：]|due[:：])[^，,;；|]*", "", clean_task, flags=re.I).strip(" ，,;；|-")',
          '        todos.append({',
          '            "task": clean_task,',
          '            "owner": owner_val,',
          '            "due_date": due_val,',
          '        })',
        ].join('\n'),
      );
    fs.writeFileSync(v2HelperPath, repairedHelper, 'utf8');

    const fixedRes = runOma(
      ['verify-agent', '--repo', candidateV2Dir, '--baseline', v1Dir, '--require-behavioral-cases'],
      0,
    );
    assert.equal(fixedRes.ok, true);
    assert.equal(fixedRes.evaluation.metrics.score, 1);
    assert.equal(fixedRes.comparison.ok, true);
    assert.equal(fixedRes.comparison.regressed, false);
    assert.deepEqual(fixedRes.comparison.policy_violations, []);
  } finally {
    fs.rmSync(workDir, { recursive: true, force: true });
  }
});
