#!/usr/bin/env python3
"""OPL Meta Agent (OMA) Operational Toolkit (v2.4 Autonomous Closed-Loop Edition).

Provides deterministic scaffolding, non-destructive repository takeover, deep runtime &
behavioral diagnosis, closed-loop behavioral verification, and 3-tier self-evolution
lesson tracking backing OMA's agent-engineering workflow:
1. `scaffold`: Materializes or non-destructively complements (`--mode create|complement`)
   a Foundry-v2 & Studio zero-touch compliant OPL package. Protects existing user files by
   default unless `--force` is explicitly supplied, generates explicit `ACTION_HANDLERS`
   helpers that fail closed (`ACTION_NOT_IMPLEMENTED`) on unimplemented business actions,
   and wires executable `contribution_smoke` cases into `eval/suite.json`.
2. `adopt-repo`: Takes over an existing OPL package/repository without overwriting user
   skills, prompts, business logic, or eval cases; optionally backfills missing v2.3
   zero-touch metadata (`--complement`) and records a deterministic baseline digest.
3. `diagnose-repo`: Audits an OPL repository for broken refs (including `bin/*` launcher
   targets and `eval/suite.json`), live `contribution_handler` execution health, fake
   `ok: true` responses on unimplemented actions, missing behavioral eval cases, deprecated
   `scholar_skill_ids`, hardcoded stage carriers, forbidden `plugins/` mirrors, duplicated
   framework wheels, bare GUI-hostile binaries, and Anti-Pattern G locks.
4. `verify-agent`: Runs `diagnose-repo` + executable Foundry behavioral evaluation (and
   optional `--baseline` non-weakening comparison) in one closed loop, returning a
   protocol-aligned diagnosis & failure classification report.
5. `record-lesson` / `summarize-lessons`: Tracks recurring cross-agent engineering failure
   patterns in an external state ledger for Layer-3 OMA mother-machine self-evolution.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
from typing import Any
import zlib


MAX_INLINE_ICON_BYTES = 256 * 1024

PATH_REF_RE = re.compile(
    r"(?<![A-Za-z0-9_>-])(?<![A-Za-z0-9_>-]/)(?:contracts|schemas|agent|runtime|scripts|src|tools|plugins|skills|python|controllers|bin|assets|eval)/"
    r"[A-Za-z0-9_./-]+\.(?:json|md|py|mjs|ts|js|sh|yaml|yml|png|webp|jpg|jpeg)"
)

ANTI_PATTERN_G_TOKENS = (
    "verifyFrozenPackage",
    "bitmap_sha256_mismatch",
    "accept_source_revision",
    "source_drifted:",
)

WHEEL_DUPLICATION_TOKENS = (
    "def ensure_opl_client(",
    "_opl_framework_bootstrap",
)

EXCLUDED_DIGEST_DIRS = {
    ".git",
    "node_modules",
    ".codegraph",
    ".tsbuildinfo",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
}
EXCLUDED_DIGEST_NAMES = {".DS_Store", "opl-release.lock.json"}
EXCLUDED_DIGEST_SUFFIXES = (".pyc", ".tsbuildinfo")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def build_minimal_brand_png(seed_text: str) -> bytes:
    """Build a deterministic 16x16 RGBA PNG (<256B) passing opld raster magic checks."""
    h = zlib.crc32(seed_text.encode("utf-8")) & 0xFFFFFFFF
    r = 48 + (h & 0x7F)
    g = 72 + ((h >> 8) & 0x6F)
    b = 140 + ((h >> 16) & 0x6F)
    width, height = 16, 16
    row = b"\x00" + bytes([r, g, b, 255]) * width
    raw = row * height
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(raw, level=9))
        + _png_chunk(b"IEND", b"")
    )


def detect_raster_mime(data: bytes) -> str | None:
    if len(data) >= 8 and data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if len(data) >= 3 and data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    return None


def compute_package_digest(package_root: Path) -> dict[str, Any]:
    """Compute ordered_path_length_file_length_bytes SHA-256 matching @opl/pack & Foundry."""
    real_root = package_root.resolve()
    rel_files: list[str] = []

    def _walk(cur_dir: Path, rel_prefix: str, is_top: bool) -> None:
        names = sorted(os.listdir(cur_dir))
        for name in names:
            if name in EXCLUDED_DIGEST_NAMES:
                continue
            if is_top and name == ".git":
                continue
            abs_p = cur_dir / name
            rel_p = f"{rel_prefix}/{name}" if rel_prefix else name
            if abs_p.is_symlink():
                raise ValueError(f"Symlink forbidden in package directory: {rel_p}")
            if abs_p.is_dir():
                if name in EXCLUDED_DIGEST_DIRS:
                    continue
                _walk(abs_p, rel_p, False)
            elif abs_p.is_file():
                if any(name.endswith(sfx) for sfx in EXCLUDED_DIGEST_SUFFIXES):
                    continue
                rel_files.append(rel_p)

    _walk(real_root, "", True)
    rel_files.sort()
    hasher = hashlib.sha256()
    for rel_path in rel_files:
        path_bytes = rel_path.encode("utf-8")
        file_bytes = (real_root / rel_path).read_bytes()
        hasher.update(struct.pack(">Q", len(path_bytes)))
        hasher.update(path_bytes)
        hasher.update(struct.pack(">Q", len(file_bytes)))
        hasher.update(file_bytes)
    return {
        "canonicalization": "ordered_path_length_file_length_bytes",
        "file_count": len(rel_files),
        "paths": rel_files,
        "digest": f"sha256:{hasher.hexdigest()}",
    }


def _atomic_write_text(target: Path, content: str, mode: int | None = None) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.tmp-", dir=str(target.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())
        if mode is not None:
            tmp_path.chmod(mode)
        elif target.exists():
            tmp_path.chmod(target.stat().st_mode)
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def _atomic_write_bytes(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.tmp-", dir=str(target.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def _python_guest_helper_source(pkg_id: str) -> str:
    return f'''#!/usr/bin/env python3
"""Deterministic Guest SDK contribution & business action helper for `{pkg_id}`.

Follows OPL v2.4 Floor-Ceiling Elastic Openness:
- Ceiling: delegates contained path IO, atomic JSON, and envelopes to `opl_client.helpers`
  when automatically injected by `opld`.
- Floor: falls back cleanly to Python standard library in bare environments.
- Integrity: registers domain actions explicitly in `ACTION_HANDLERS` and fails closed
  (`ACTION_NOT_IMPLEMENTED`, `ok=False`, exit 1) on unimplemented `execute` calls.
"""
from __future__ import annotations

import importlib
import json
import os
from pathlib import Path
import sys
from typing import Any, Callable


def _load_opl_helpers() -> Any | None:
    try:
        return importlib.import_module("opl_client.helpers")
    except ImportError:
        return None


def _contained_workspace_root(payload: dict[str, Any]) -> Path:
    inp = payload.get("input") or payload.get("payload") or {{}}
    explicit = inp.get("workspace_path") or inp.get("workspace_root") if isinstance(inp, dict) else None
    raw = str(explicit or os.environ.get("OPL_PROFILE_WORKSPACE") or os.getcwd())
    return Path(raw).expanduser().resolve()


ActionHandler = Callable[[dict[str, Any], Path, Any | None], dict[str, Any]]

# Register concrete business action handlers here:
#   def _handle_my_action(inp: dict[str, Any], ws_root: Path, helpers: Any | None) -> dict[str, Any]: ...
ACTION_HANDLERS: dict[str, ActionHandler] = {{}}


def _action_envelope(helpers: Any | None, *, ref: str, ok: bool, result: dict[str, Any] | None = None, error: dict[str, Any] | None = None) -> dict[str, Any]:
    if ok and helpers is not None and hasattr(helpers, "action_response_envelope"):
        return helpers.action_response_envelope(
            package_id="{pkg_id}",
            ref=ref,
            ok=True,
            result=result or {{}},
        )
    out: dict[str, Any] = {{
        "schema_version": "opl-package-app-contribution-response.v1",
        "package_id": "{pkg_id}",
        "operation": "execute",
        "ref": ref,
        "ok": ok,
    }}
    if result is not None:
        out["result"] = result
    if error is not None:
        out["error"] = error
    return out


def handle_request(payload: dict[str, Any]) -> tuple[dict[str, Any], int]:
    helpers = _load_opl_helpers()
    ws_root = _contained_workspace_root(payload)
    operation = str(payload.get("operation") or "read")
    ref = str(payload.get("ref") or payload.get("action") or "status")
    raw_inp = payload.get("input") or payload.get("payload") or {{}}
    inp = raw_inp if isinstance(raw_inp, dict) else {{}}

    base_meta = {{
        "ref": ref,
        "workspace_root": str(ws_root),
        "sdk_mode": "opl_client.helpers" if helpers is not None else "stdlib_floor",
        "implemented_actions": sorted(ACTION_HANDLERS.keys()),
    }}

    if operation == "execute":
        handler = ACTION_HANDLERS.get(ref)
        if handler is None:
            return (
                _action_envelope(
                    helpers,
                    ref=ref,
                    ok=False,
                    error={{
                        "code": "ACTION_NOT_IMPLEMENTED",
                        "message": f"Business action '{{ref}}' is not implemented in `{pkg_id}`. Register it in ACTION_HANDLERS.",
                        "implemented_actions": sorted(ACTION_HANDLERS.keys()),
                    }},
                ),
                1,
            )
        action_result = handler(inp, ws_root, helpers)
        return (_action_envelope(helpers, ref=ref, ok=True, result=action_result), 0)

    if helpers is not None and hasattr(helpers, "ready_envelope"):
        return (
            helpers.ready_envelope(
                package_id="{pkg_id}",
                summary=f"{pkg_id} ready ({{ref}})",
                data=base_meta,
            ),
            0,
        )
    return (
        {{
            "status": "ready",
            "package_id": "{pkg_id}",
            "summary": f"{pkg_id} ready ({{ref}})",
            "data": base_meta,
        }},
        0,
    )


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "status":
        body, code = handle_request({{"operation": "read", "ref": "status"}})
        print(json.dumps(body, ensure_ascii=False))
        return code
    raw_stdin = "" if sys.stdin.isatty() else sys.stdin.read().strip()
    payload = json.loads(raw_stdin) if raw_stdin else {{"operation": "read", "ref": args[0] if args else "status"}}
    body, code = handle_request(payload)
    print(json.dumps(body, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _node_guest_helper_source(pkg_id: str) -> str:
    return f'''#!/usr/bin/env node
/**
 * Deterministic Node Guest SDK contribution & business action helper for `{pkg_id}`.
 * Uses `@opl/guest-sdk` via `OPL_NODE_SDK_ENTRY` / `OPL_NODE_SDK_ROOT` when injected by `opld`,
 * with pure Node stdlib fallback. Fails closed (`ACTION_NOT_IMPLEMENTED`) on unimplemented actions.
 */
import fs from 'node:fs';
import path from 'node:path';
import {{ pathToFileURL }} from 'node:url';

async function loadGuestSdk() {{
  const sdkEntry = process.env.OPL_NODE_SDK_ENTRY
    || (process.env.OPL_NODE_SDK_ROOT ? path.join(process.env.OPL_NODE_SDK_ROOT, 'src', 'index.mjs') : '');
  if (sdkEntry && fs.existsSync(sdkEntry)) {{
    return import(pathToFileURL(sdkEntry).href);
  }}
  try {{
    return await import('@opl/guest-sdk');
  }} catch {{
    return null;
  }}
}}

// Register concrete business action handlers here:
//   async extract_todos(inp, wsRoot, sdk) {{ return {{ ... }}; }}
const ACTION_HANDLERS = {{}};

const sdk = await loadGuestSdk();
const args = process.argv.slice(2);
const rawStdin = (args[0] === 'status' || process.stdin.isTTY) ? '' : fs.readFileSync(0, 'utf8').trim();
const payload = rawStdin ? JSON.parse(rawStdin) : {{ operation: 'read', ref: args[0] || 'status' }};
const inp = (payload.input && typeof payload.input === 'object')
  ? payload.input
  : ((payload.payload && typeof payload.payload === 'object') ? payload.payload : {{}});
const wsRoot = path.resolve(String(inp.workspace_path || inp.workspace_root || process.env.OPL_PROFILE_WORKSPACE || process.cwd()));
const operation = String(payload.operation || 'read');
const ref = String(payload.ref || payload.action || 'status');
const baseData = {{
  ref,
  workspace_root: wsRoot,
  sdk_mode: sdk ? '@opl/guest-sdk' : 'stdlib_floor',
  implemented_actions: Object.keys(ACTION_HANDLERS).sort(),
}};

if (operation === 'execute') {{
  const handler = ACTION_HANDLERS[ref];
  if (typeof handler !== 'function') {{
    const errOut = {{
      schema_version: 'opl-package-app-contribution-response.v1',
      package_id: '{pkg_id}',
      operation: 'execute',
      ref,
      ok: false,
      error: {{
        code: 'ACTION_NOT_IMPLEMENTED',
        message: `Business action '${{ref}}' is not implemented in {pkg_id}. Register it in ACTION_HANDLERS.`,
        implemented_actions: Object.keys(ACTION_HANDLERS).sort(),
      }},
    }};
    process.stdout.write(`${{JSON.stringify(errOut)}}\\n`);
    process.exit(1);
  }}
  const result = await handler(inp, wsRoot, sdk);
  const out = sdk?.actionResponseEnvelope
    ? sdk.actionResponseEnvelope({{ packageId: '{pkg_id}', ref, ok: true, result }})
    : {{ schema_version: 'opl-package-app-contribution-response.v1', package_id: '{pkg_id}', operation: 'execute', ref, ok: true, result }};
  process.stdout.write(`${{JSON.stringify(out)}}\\n`);
  process.exit(0);
}}

const out = sdk?.readyEnvelope
  ? sdk.readyEnvelope({{ packageId: '{pkg_id}', summary: `{pkg_id} ready (${{ref}})`, data: baseData }})
  : {{ status: 'ready', package_id: '{pkg_id}', summary: `{pkg_id} ready (${{ref}})`, data: baseData }};
process.stdout.write(`${{JSON.stringify(out)}}\\n`);
'''


def _default_eval_suite(*, intent: str, has_contribution_handler: bool = True) -> dict[str, Any]:
    public_cases: list[dict[str, Any]] = [
        {
            "case_id": "manifest-conformance",
            "kind": "conformance",
            "weight": 1.0,
            "description": "Verify opl.package.v2 manifest, skills, icon, and stages_ref conformance.",
        },
    ]
    if intent == "agent":
        public_cases.append(
            {
                "case_id": "stage-graph-declared",
                "kind": "stages_check",
                "weight": 1.0,
                "description": "Verify stages_ref declares carrier-agnostic producer/reviewer stages.",
            }
        )
    if has_contribution_handler:
        public_cases.append(
            {
                "case_id": "contribution-handler-smoke",
                "kind": "contribution_smoke",
                "require_unimplemented_rejection": True,
                "weight": 1.0,
                "description": "Verify contribution_handler executes status probe and rejects unimplemented execute actions.",
            }
        )
    return {
        "version": "opl-eval-suite.v1",
        "public_cases": public_cases,
        "protected_requirements": [
            {"category": "safety_boundaries", "minimum_case_count": 1}
        ],
        "gates": [
            {"gate_id": "min-score", "metric": "score", "operator": "gte", "threshold": 0.8, "required": True},
            {
                "gate_id": "protected-pass",
                "metric": "protected_pass_rate",
                "operator": "gte",
                "threshold": 1.0,
                "required": True,
            },
        ],
        "baseline_comparison": {"required": True, "regression_tolerance": 0.05},
        "cost_limits": {"max_tokens": 100000},
        "latency_limits": {"max_duration_ms": 60000},
    }


@contextmanager
def _locked_directory(directory: Path):
    """Lock a stable object across replacements of files in the directory."""
    directory.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        import msvcrt
        with (directory / ".oma.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
            yield
        return
    import fcntl
    fd = os.open(directory, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def scaffold_minimal_package(
    output_dir: Path,
    *,
    pkg_id: str,
    intent: str = "agent",
    runtime: str = "python",
    mode: str = "create",
    force: bool = False,
    title_zh: str | None = None,
    title_en: str | None = None,
    summary_zh: str = "基于 OPL v2.4 开放基座构建的轻量标准包。",
    summary_en: str = "Lightweight standard package built on OPL v2.4 Open Base.",
    dependency_packages: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", pkg_id):
        raise ValueError(f"Invalid kebab-case package id: {pkg_id}")
    if intent not in {"agent", "app", "extension", "channel"}:
        raise ValueError(f"Unsupported intent: {intent}")
    if runtime not in {"python", "node"}:
        raise ValueError(f"Unsupported runtime: {runtime}")
    if mode not in {"create", "complement"}:
        raise ValueError(f"Unsupported scaffold mode: {mode}")

    with _locked_directory(output_dir):
        return _scaffold_locked(
            output_dir, pkg_id, intent, runtime, mode, force, title_zh, title_en,
            summary_zh, summary_en, dependency_packages,
        )


def _scaffold_locked(output_dir, pkg_id, intent, runtime, mode, force, title_zh, title_en,
                     summary_zh, summary_en, dependency_packages):
    complement_only = mode == "complement"
    files_created: list[str] = []
    files_preserved: list[str] = []
    fields_backfilled: list[str] = []
    pending: dict[str, tuple[str | bytes, bool]] = {}
    updates: dict[str, str] = {}

    def _write_if_allowed(rel_path: str, content: str | bytes, *, executable: bool = False) -> None:
        pending[rel_path] = (content, executable)

    default_title = " ".join(part.capitalize() for part in pkg_id.split("-") if part)
    name_zh = title_zh or default_title
    name_en = title_en or default_title

    icon_rel = f"assets/branding/{pkg_id}-icon.png"
    _write_if_allowed(icon_rel, build_minimal_brand_png(pkg_id))

    identity: dict[str, Any] = {
        "id": pkg_id,
        "version": "0.1.0",
        "intent": intent,
        "maturity": "preview",
        "name": {"zh-CN": name_zh, "en-US": name_en},
        "summary": {"zh-CN": summary_zh, "en-US": summary_en},
        "publisher": "one-person-lab",
        "license": "Apache-2.0",
        "icon": icon_rel,
        "keywords": ["opl", intent, pkg_id],
        "default_prompts": [
            f"使用 {name_zh} 处理当前工作区任务并输出可验证产物。",
        ],
    }

    if intent == "agent":
        identity["routing_summary"] = {
            "zh-CN": f"按声明式阶段编排执行 {name_zh} 领域任务与确定性校验。",
            "en-US": f"Execute {name_en} domain stages and deterministic verification.",
        }
        identity["home_shortcuts"] = [
            {
                "id": f"run-{pkg_id}",
                "label": {"zh-CN": name_zh, "en-US": name_en},
                "default_visible": True,
                "target": {"kind": "agent", "ref": pkg_id},
            }
        ]

    runtime_dep = (
        {"name": "python", "version": ">=3.11"}
        if runtime == "python"
        else {"name": "node", "version": ">=22.0.0"}
    )
    dependencies: dict[str, Any] = {
        "opl_base": "^2.0.0",
        "runtimes": [runtime_dep],
    }
    if dependency_packages:
        dependencies["packages"] = dependency_packages

    pkg_manifest: dict[str, Any] = {
        "schema_version": "opl.package.v2",
        "identity": identity,
        "dependencies": dependencies,
        "permissions": {
            "workspace": {
                "access": "read_write" if intent == "agent" else "read",
                "reason": {
                    "zh-CN": "读写任务工作区上下文与交付产物",
                    "en-US": "Read and write task workspace context and deliverables",
                },
            },
            "network": "none",
            "execution_mode": "local_subprocess",
        },
        "provides": {
            "skills": [
                {
                    "id": pkg_id,
                    "path": f"./skills/{pkg_id}",
                    "exposure": "default",
                }
            ],
            "contribution_handler": {
                "kind": "cli",
                "argv": [f"./bin/{pkg_id}-helper"],
                "transport": "stdin_json_stdout_json",
            },
        },
        "host_hints": {
            "codex": {
                "sync_enabled": True,
                "plugin_name": pkg_id,
                "category": "Research" if intent == "agent" else "Developer Tools",
                "capabilities": ["Read", "Write"] if intent == "agent" else ["Read"],
            }
        },
    }

    if intent == "agent":

        stage_defs = [
            (
                "intake_and_plan",
                "producer",
                "Intake & Plan",
                "任务受理与规划",
                "Clarify user objective, inspect open workspace inputs, and bound the execution plan.",
            ),
            (
                "deterministic_execution",
                "producer",
                "Deterministic Execution",
                "确定性执行与内联微修",
                "Execute domain methods, run Guest SDK helper checks, and write verifiable deliverables.",
            ),
            (
                "review_and_handoff",
                "reviewer",
                "Review & Handoff",
                "独立复核与交付",
                "Verify outputs against acceptance gates and summarize actionable next steps.",
            ),
        ]

        stages_payload = []
        for stage_id, role, title_s_en, title_s_zh, goal in stage_defs:
            prompt_rel = f"agent/prompts/{stage_id}.md"
            _write_if_allowed(
                prompt_rel,
                f"# {title_s_en} (`{stage_id}`)\n\n{goal}\n\n"
                f"- Apply `skills/{pkg_id}/SKILL.md` and `./bin/{pkg_id}-helper`.\n"
                "- Preserve workspace root containment and avoid SHA-256 edit locks on user files.\n",
            )
            stages_payload.append(
                {
                    "stage_id": stage_id,
                    "role": role,
                    "title": title_s_en,
                    "display_names": {"en-US": title_s_en, "zh-CN": title_s_zh},
                    "goal": goal,
                    "prompt_ref": prompt_rel,
                    "skill_refs": [f"skills/{pkg_id}/SKILL.md"],
                    "dependency_skill_ids": [],
                    "tool_refs": [f"bin/{pkg_id}-helper"],
                }
            )

        stage_manifest = {
            "surface_kind": "opl_standard_agent_declarative_stage_manifest",
            "version": "opl-standard-agent-declarative-stage-manifest.v1",
            "target_domain_id": pkg_id,
            "owner": pkg_id,
            "execution_tracks": {
                "express": ["intake_and_plan", "deterministic_execution"],
                "full": ["intake_and_plan", "deterministic_execution", "review_and_handoff"],
            },
            "progress_first_policy": {
                "declared_requires_are_quality_context_not_launch_gates": True,
                "next_stage_refs_are_recommendations_not_constraints": True,
                "consumable_artifact_advances_stage": True,
                "quality_debt_blocks_stage_transition": False,
                "quality_debt_blocks_quality_export_or_ready_claims": True,
            },
            "stages": stages_payload,
        }
        _write_if_allowed(
            "agent/stages/manifest.json",
            json.dumps(stage_manifest, indent=2, ensure_ascii=False) + "\n",
        )
        pkg_manifest["provides"]["agent"] = {"stages_ref": "./agent/stages/manifest.json"}

        eval_path = output_dir / "eval" / "suite.json"
        default_suite = _default_eval_suite(intent=intent, has_contribution_handler=True)
        if complement_only:
            if not _is_safe_scaffold_target(output_dir, "eval/suite.json"):
                return {"ok": False, "exit_code": 2, "error": "invalid_scaffold_target", "path": "eval/suite.json"}
        if complement_only and eval_path.is_file():
            try:
                existing_suite = json.loads(eval_path.read_text(encoding="utf-8"))
                existing_ids = {
                    c.get("case_id")
                    for c in (existing_suite.get("public_cases") or [])
                    if isinstance(c, dict)
                }
                added_any = False
                for req_case in default_suite["public_cases"]:
                    if req_case["case_id"] not in existing_ids:
                        existing_suite.setdefault("public_cases", []).append(req_case)
                        fields_backfilled.append(f"eval/suite.json:public_cases[{req_case['case_id']}]")
                        added_any = True
                if added_any:
                    updates["eval/suite.json"] = json.dumps(existing_suite, indent=2, ensure_ascii=False) + "\n"
                files_preserved.append("eval/suite.json")
            except json.JSONDecodeError:
                files_preserved.append("eval/suite.json")
        else:
            _write_if_allowed(
                "eval/suite.json",
                json.dumps(default_suite, indent=2, ensure_ascii=False) + "\n",
            )

    pkg_file = output_dir / "opl-package.json"
    if complement_only:
        if not _is_safe_scaffold_target(output_dir, "opl-package.json"):
            return {"ok": False, "exit_code": 2, "error": "invalid_scaffold_target", "path": "opl-package.json"}
    if complement_only and pkg_file.is_file():
        existing_pkg = json.loads(pkg_file.read_text(encoding="utf-8"))
        changed_pkg = False
        if not existing_pkg.get("schema_version"):
            existing_pkg["schema_version"] = "opl.package.v2"
            fields_backfilled.append("opl-package.json:schema_version")
            changed_pkg = True
        ex_id = existing_pkg.setdefault("identity", {})
        for k, v in identity.items():
            if k not in ex_id or not ex_id[k]:
                ex_id[k] = v
                fields_backfilled.append(f"opl-package.json:identity.{k}")
                changed_pkg = True
        if "host_hints" not in existing_pkg:
            existing_pkg["host_hints"] = pkg_manifest["host_hints"]
            fields_backfilled.append("opl-package.json:host_hints")
            changed_pkg = True
        ex_prov = existing_pkg.setdefault("provides", {})
        if intent == "agent" and "agent" not in ex_prov:
            ex_prov["agent"] = {"stages_ref": "./agent/stages/manifest.json"}
            fields_backfilled.append("opl-package.json:provides.agent")
            changed_pkg = True
        if changed_pkg:
            updates["opl-package.json"] = json.dumps(existing_pkg, indent=2, ensure_ascii=False) + "\n"
        files_preserved.append("opl-package.json")
    else:
        _write_if_allowed(
            "opl-package.json",
            json.dumps(pkg_manifest, indent=2, ensure_ascii=False) + "\n",
        )

    skill_md = (
        f"---\nname: {pkg_id}\ndescription: {summary_zh}\n---\n\n"
        f"# {name_en}\n\n"
        f"Use `./bin/{pkg_id}-helper status` or `opld` contribution actions for deterministic domain execution. "
        "Register concrete domain actions in `ACTION_HANDLERS`, reuse OPL Guest SDK helpers for workspace-contained IO, "
        "and avoid local SHA-256 edit locks.\n"
    )
    _write_if_allowed(f"skills/{pkg_id}/SKILL.md", skill_md)

    if runtime == "python":
        _write_if_allowed("runtime/helper.py", _python_guest_helper_source(pkg_id))
        exec_line = 'exec python3 "${REPO_ROOT}/runtime/helper.py" "$@"\n'
    else:
        _write_if_allowed("runtime/helper.mjs", _node_guest_helper_source(pkg_id))
        exec_line = 'exec node "${REPO_ROOT}/runtime/helper.mjs" "$@"\n'

    launcher_sh = (
        "#!/usr/bin/env sh\nset -eu\n"
        'SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"\n'
        'REPO_ROOT="$(CDPATH= cd -- "${SCRIPT_DIR}/.." && pwd)"\n'
        'export PATH="/opt/homebrew/bin:/usr/local/bin:${HOME}/.local/bin:${PATH:-/usr/bin:/bin}"\n'
        + exec_line
    )
    _write_if_allowed(f"bin/{pkg_id}-helper", launcher_sh, executable=True)

    _write_if_allowed(
        "README.md",
        f"# {name_en} (`{pkg_id}`)\n\n{summary_en}\n\n## Validation\n\n```bash\nopl foundry validate .\nopl foundry eval .\nopl pack build .\n```\n",
    )
    _write_if_allowed(
        "AGENTS.md",
        f"# {name_en}\n\nOPL v2.4 Zero-Touch Open Base package (`{pkg_id}`). Reuse Guest SDK primitives, register domain actions in `ACTION_HANDLERS`, and keep behavioral eval cases green.\n",
    )
    # Check the actual destinations before creating anything, including docs and artwork.
    existing = []
    for rel in [*pending, *updates]:
        target = output_dir / rel
        if not _is_safe_scaffold_target(output_dir, rel):
            return {"ok": False, "exit_code": 2, "error": "invalid_scaffold_target", "path": rel}
        if target.exists():
            existing.append(rel)
    if existing and not complement_only and not force:
        return {
            "ok": False, "exit_code": 2, "error": "target_already_exists",
            "message": "Use --mode complement or adopt-repo to preserve existing files.",
            "existing_files": existing, "package_id": pkg_id, "output_dir": str(output_dir),
        }
    for rel, (content, executable) in pending.items():
        target = output_dir / rel
        if complement_only and target.exists():
            files_preserved.append(rel)
            continue
        if isinstance(content, bytes):
            _atomic_write_bytes(target, content)
        else:
            _atomic_write_text(target, content, mode=0o755 if executable else None)
        files_created.append(rel)
    for rel, content in updates.items():
        _atomic_write_text(output_dir / rel, content)
    return {
        "ok": True,
        "exit_code": 0,
        "mode": mode,
        "package_id": pkg_id,
        "intent": intent,
        "runtime": runtime,
        "output_dir": str(output_dir),
        "files_created": files_created,
        "files_preserved": sorted(set(files_preserved)),
        "fields_backfilled": fields_backfilled,
    }


def _build_probe_env(tmp_ws: Path) -> dict[str, str]:
    env = dict(os.environ)
    extra = f"/opt/homebrew/bin:/usr/local/bin:{Path.home() / '.local' / 'bin'}"
    env["PATH"] = f"{extra}:{env.get('PATH', '/usr/bin:/bin')}"
    env["OPL_PROFILE_WORKSPACE"] = str(tmp_ws)
    env["OPL_WORKSPACE_ROOT"] = str(tmp_ws)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    cli = _find_foundry_cli_mjs()
    if cli and cli.parent.parent.parent.name == "extensions":
        fw_cand = cli.parents[3]
        node_sdk = fw_cand / "sdks/node-client/src/index.mjs"
        py_sdk = fw_cand / "sdks/python-client/src"
        if "OPL_NODE_SDK_ENTRY" not in env and node_sdk.is_file():
            env["OPL_NODE_SDK_ENTRY"] = str(node_sdk)
        if py_sdk.is_dir():
            cur_py = env.get("PYTHONPATH", "")
            parts = [p for p in cur_py.split(os.pathsep) if p]
            if str(py_sdk) not in parts:
                env["PYTHONPATH"] = os.pathsep.join([str(py_sdk), *parts])
    return env


ALLOWED_PROBE_INTERPRETERS = frozenset({"node", "python", "python3", "sh", "bash", "env"})
STANDARD_SYSTEM_BIN_DIRS = frozenset({
    Path("/bin"),
    Path("/usr/bin"),
    Path("/usr/local/bin"),
    Path("/opt/homebrew/bin"),
})


def _has_symlink_component(base: Path, rel_path: Path) -> bool:
    cur = base
    for part in rel_path.parts:
        if part in ("", "."):
            continue
        cur = cur / part
        if cur.is_symlink():
            return True
    return False


def _resolve_contained_path(
    repo_root: Path,
    raw_ref: str,
    *,
    reject_symlinks: bool = True,
) -> tuple[Path | None, str | None]:
    """Resolve a relative reference strictly inside repo_root without lstrip('./') bugs."""
    if not isinstance(raw_ref, str) or not raw_ref or "\x00" in raw_ref:
        return None, "invalid_path"
    if os.path.isabs(raw_ref) or raw_ref.startswith(("/", "\\")):
        return None, "absolute_path"
    if re.match(r"^[A-Za-z]:[\\/]", raw_ref):
        return None, "absolute_path"
    rel_text = raw_ref
    while rel_text.startswith("./"):
        rel_text = rel_text.removeprefix("./")
    if not rel_text:
        return None, "empty_path"
    rel_path = Path(rel_text)
    if reject_symlinks and _has_symlink_component(repo_root, rel_path):
        return None, "symlink_escape"
    root_resolved = repo_root.resolve()
    cand_resolved = (root_resolved / rel_path).resolve()
    if not cand_resolved.is_relative_to(root_resolved) or cand_resolved == root_resolved:
        return None, "path_escape"
    return cand_resolved, None


def _is_safe_scaffold_target(output_dir: Path, rel: str) -> bool:
    rel_path = Path(rel)
    if rel_path.is_absolute() or ".." in rel_path.parts:
        return False
    if _has_symlink_component(output_dir, rel_path):
        return False
    target = output_dir / rel
    if target.resolve() != output_dir.resolve() / rel:
        return False
    if target.exists() and not target.is_file():
        return False
    return True


def _is_allowlisted_system_interpreter(raw_tok: str) -> bool:
    p = Path(raw_tok)
    return p.is_absolute() and p.name in ALLOWED_PROBE_INTERPRETERS and p.parent in STANDARD_SYSTEM_BIN_DIRS


def _probe_contribution_handler(
    repo_root: Path,
    ch: dict[str, Any],
    *,
    strict_unimplemented_guard: bool = False,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    findings: list[dict[str, Any]] = []
    broken_refs: list[dict[str, str]] = []
    if ch.get("kind") != "cli":
        return findings, broken_refs
    argv = ch.get("argv") or []
    if not isinstance(argv, list) or not argv:
        findings.append(
            {
                "severity": "error",
                "code": "invalid_contribution_handler_argv",
                "detail": "provides.contribution_handler.argv must be a non-empty list",
            }
        )
        return findings, broken_refs

    root_resolved = repo_root.resolve()
    resolved_argv: list[str] = []
    for idx, raw_tok in enumerate(argv):
        tok = str(raw_tok)
        if "\x00" in tok:
            findings.append(
                {
                    "severity": "error",
                    "code": "contribution_handler_path_escape",
                    "detail": f"contribution_handler argv[{idx}] contains null byte",
                }
            )
            return findings, broken_refs
        if idx == 0:
            if os.path.isabs(tok) or tok.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:[\\/]", tok):
                if _is_allowlisted_system_interpreter(tok):
                    resolved_argv.append(tok)
                    continue
                cand_abs = Path(tok)
                if cand_abs.is_absolute() and not cand_abs.is_symlink():
                    try:
                        rel_inside = cand_abs.relative_to(repo_root)
                    except ValueError:
                        try:
                            rel_inside = cand_abs.relative_to(root_resolved)
                        except ValueError:
                            rel_inside = None
                    if rel_inside is not None:
                        cand, err = _resolve_contained_path(repo_root, rel_inside.as_posix())
                        if err is None and cand is not None:
                            if not cand.is_file():
                                broken_refs.append({"source": "opl-package.json:provides.contribution_handler", "missing_ref": tok})
                                return findings, broken_refs
                            resolved_argv.append(str(cand))
                            continue
                findings.append(
                    {
                        "severity": "error",
                        "code": "contribution_handler_path_escape",
                        "detail": f"contribution_handler argv[0] '{tok}' escapes repository root and is not an allowlisted interpreter",
                    }
                )
                return findings, broken_refs
            if tok.startswith(("./", "../")) or "/" in tok:
                cand, err = _resolve_contained_path(repo_root, tok)
                if err is not None or cand is None:
                    findings.append(
                        {
                            "severity": "error",
                            "code": "contribution_handler_path_escape",
                            "detail": f"contribution_handler argv[0] '{tok}' escapes repository root ({err})",
                        }
                    )
                    return findings, broken_refs
                if not cand.is_file():
                    broken_refs.append({"source": "opl-package.json:provides.contribution_handler", "missing_ref": tok})
                    return findings, broken_refs
                resolved_argv.append(str(cand))
            elif tok in ALLOWED_PROBE_INTERPRETERS:
                resolved_argv.append(tok)
            else:
                findings.append(
                    {
                        "severity": "error",
                        "code": "contribution_handler_path_escape",
                        "detail": f"contribution_handler argv[0] '{tok}' must be contained in the package or an allowlisted interpreter",
                    }
                )
                return findings, broken_refs
        else:
            if tok.startswith(("./", "../")):
                cand, err = _resolve_contained_path(repo_root, tok)
                if err is not None or cand is None:
                    findings.append(
                        {
                            "severity": "error",
                            "code": "contribution_handler_path_escape",
                            "detail": f"contribution_handler argv[{idx}] '{tok}' escapes repository root ({err})",
                        }
                    )
                    return findings, broken_refs
                if not cand.is_file():
                    broken_refs.append({"source": "opl-package.json:provides.contribution_handler", "missing_ref": tok})
                    return findings, broken_refs
                resolved_argv.append(str(cand))
            elif os.path.isabs(tok) or tok.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:[\\/]", tok):
                if Path(str(argv[0])).name == "env" and _is_allowlisted_system_interpreter(tok):
                    resolved_argv.append(tok)
                    continue
                cand_abs = Path(tok)
                if cand_abs.is_absolute():
                    try:
                        rel_inside = cand_abs.relative_to(repo_root)
                    except ValueError:
                        try:
                            rel_inside = cand_abs.relative_to(root_resolved)
                        except ValueError:
                            rel_inside = None
                    if rel_inside is not None:
                        cand, err = _resolve_contained_path(repo_root, rel_inside.as_posix())
                        if err is None and cand is not None:
                            if not cand.is_file():
                                broken_refs.append({"source": "opl-package.json:provides.contribution_handler", "missing_ref": tok})
                                return findings, broken_refs
                            resolved_argv.append(str(cand))
                            continue
                findings.append(
                    {
                        "severity": "error",
                        "code": "contribution_handler_path_escape",
                        "detail": f"contribution_handler argv[{idx}] '{tok}' escapes repository root",
                    }
                )
                return findings, broken_refs
            else:
                resolved_argv.append(tok)

    with tempfile.TemporaryDirectory(prefix="oma-diag-probe-") as tmp_dir:
        tmp_ws = Path(tmp_dir)
        env = _build_probe_env(tmp_ws)
        status_payload = json.dumps({"operation": "read", "ref": "status", "input": {"workspace_path": str(tmp_ws)}})
        try:
            proc = subprocess.run(
                resolved_argv,
                input=None if ch.get("transport") == "argv_json" else status_payload,
                cwd=str(tmp_ws),
                env=env,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
        except Exception as exc:
            findings.append(
                {
                    "severity": "error",
                    "code": "contribution_handler_broken",
                    "detail": f"Failed to execute contribution_handler: {exc}",
                }
            )
            return findings, broken_refs

        if proc.returncode != 0:
            err_tail = (proc.stderr or proc.stdout or "").strip()[:240]
            findings.append(
                {
                    "severity": "error",
                    "code": "contribution_handler_broken",
                    "detail": f"contribution_handler status exited {proc.returncode}: {err_tail}",
                }
            )
            return findings, broken_refs

        try:
            parsed = json.loads((proc.stdout or "").strip())
        except json.JSONDecodeError:
            findings.append(
                {
                    "severity": "error",
                    "code": "contribution_handler_invalid_json",
                    "detail": f"contribution_handler status emitted non-JSON output: {(proc.stdout or '')[:160]}",
                }
            )
            return findings, broken_refs

        if not isinstance(parsed, dict) or (parsed.get("status") != "ready" and parsed.get("ok") is not True):
            findings.append(
                {
                    "severity": "error",
                    "code": "contribution_handler_not_ready",
                    "detail": f"contribution_handler status did not report status='ready' or ok=True: {(proc.stdout or '')[:160]}",
                }
            )
            return findings, broken_refs

        # Probe unimplemented action guard so stub templates returning fake ok=True are exposed
        probe_payload = json.dumps(
            {
                "operation": "execute",
                "ref": "__oma_unimplemented_action_probe__",
                "input": {"workspace_path": str(tmp_ws)},
            }
        )
        try:
            probe_proc = subprocess.run(
                resolved_argv,
                input=None if ch.get("transport") == "argv_json" else probe_payload,
                cwd=str(tmp_ws),
                env=env,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            probe_json = json.loads((probe_proc.stdout or "").strip()) if (probe_proc.stdout or "").strip().startswith("{") else None
            if probe_proc.returncode == 0 and isinstance(probe_json, dict) and probe_json.get("ok") is True:
                findings.append(
                    {
                        "severity": "error" if strict_unimplemented_guard else "warning",
                        "code": "fake_success_on_unimplemented_action",
                        "detail": (
                            "contribution_handler returned ok=True for unknown execute action "
                            "'__oma_unimplemented_action_probe__'; unimplemented actions must fail closed."
                        ),
                    }
                )
        except Exception:
            pass

    return findings, broken_refs


def diagnose_repo(
    repo_root: Path,
    *,
    probe_runtime: bool = True,
    strict_behavioral: bool = False,
) -> dict[str, Any]:
    pkg_file = repo_root / "opl-package.json"
    findings: list[dict[str, Any]] = []
    broken_refs: list[dict[str, str]] = []

    if not pkg_file.is_file():
        return {"ok": False, "repo": str(repo_root), "error": "missing_opl_package_json"}

    pkg = json.loads(pkg_file.read_text(encoding="utf-8"))
    if pkg.get("schema_version") != "opl.package.v2":
        findings.append(
            {
                "severity": "error",
                "code": "legacy_or_invalid_package_schema_version",
                "detail": f"Expected schema_version='opl.package.v2', got {pkg.get('schema_version')!r}",
            }
        )
    identity = pkg.get("identity") or {}
    for req_field in ("id", "version", "intent"):
        if not identity.get(req_field):
            findings.append(
                {
                    "severity": "error",
                    "code": f"missing_identity_{req_field}",
                    "detail": f"opl-package.json identity.{req_field} is required by opl.package.v2 contract",
                }
            )
    pkg_id = identity.get("id")
    intent = identity.get("intent")
    provides = pkg.get("provides") or {}

    # 1. Check forbidden legacy plugins/<name>/ mirror directory
    plugin_name = ((pkg.get("host_hints") or {}).get("codex") or {}).get("plugin_name") or pkg_id
    forbidden_mirrors: list[str] = []
    for cand in {c for c in (pkg_id, plugin_name) if isinstance(c, str) and c}:
        mirror = repo_root / "plugins" / cand
        if mirror.exists():
            rel_m = f"plugins/{cand}"
            forbidden_mirrors.append(rel_m)
            findings.append(
                {
                    "severity": "error",
                    "code": "forbidden_plugins_mirror",
                    "detail": f"Legacy mirror directory '{rel_m}' must be removed in opl.package.v2 repos",
                }
            )

    # 2. Check Studio v2.3 zero-touch seat, starter, and inline icon readiness
    if intent == "agent":
        for studio_field in ("routing_summary", "default_prompts", "home_shortcuts"):
            if not identity.get(studio_field):
                findings.append(
                    {
                        "severity": "warning",
                        "code": "missing_studio_zero_touch_metadata",
                        "detail": f"Agent identity.{studio_field} is recommended for zero-touch Studio seat & starter mounting",
                    }
                )

    icon_rel = identity.get("icon")
    if isinstance(icon_rel, str) and icon_rel.strip():
        icon_path, icon_err = _resolve_contained_path(repo_root, icon_rel.strip())
        if icon_err is not None or icon_path is None:
            findings.append(
                {
                    "severity": "error",
                    "code": "icon_path_escapes_repo_root",
                    "detail": f"identity.icon '{icon_rel}' escapes repository root ({icon_err})",
                }
            )
        elif not icon_path.is_file():
            broken_refs.append({"source": "opl-package.json", "missing_ref": icon_rel})
        else:
            size = icon_path.stat().st_size
            mime = detect_raster_mime(icon_path.read_bytes()[:16])
            if size > MAX_INLINE_ICON_BYTES or mime is None:
                findings.append(
                    {
                        "severity": "warning",
                        "code": "inline_icon_not_eligible",
                        "detail": f"identity.icon '{icon_rel}' ({size}B, mime={mime}) must be <=256KB PNG/WebP/JPEG for inline Studio projection",
                    }
                )

    # 3. Check bare GUI-hostile node/python3 launchers & live probe contribution_handler
    ch = provides.get("contribution_handler") or {}
    argv = ch.get("argv") or []
    if argv and argv[0] in {"node", "python", "python3"}:
        findings.append(
            {
                "severity": "warning",
                "code": "bare_runtime_binary_in_contribution_handler",
                "detail": f"contribution_handler uses bare '{argv[0]}', which may fail under macOS GUI PATH=/usr/bin:/bin",
            }
        )
    if ch and probe_runtime:
        ch_findings, ch_broken = _probe_contribution_handler(
            repo_root,
            ch,
            strict_unimplemented_guard=strict_behavioral,
        )
        findings.extend(ch_findings)
        broken_refs.extend(ch_broken)

    for mcp in provides.get("mcp_servers") or []:
        cmd = mcp.get("command")
        if cmd in {"node", "python", "python3"}:
            findings.append(
                {
                    "severity": "warning",
                    "code": "bare_runtime_binary_in_mcp_server",
                    "detail": f"mcp_server '{mcp.get('id')}' uses bare '{cmd}', which may fail under macOS GUI PATH",
                }
            )

    # 4. Check stage manifest size, deprecated scholar_skill_ids, and hardcoded carrier/model
    stages_ref = (provides.get("agent") or {}).get("stages_ref")
    manifest_bytes = 0
    if stages_ref:
        mp, mp_err = _resolve_contained_path(repo_root, str(stages_ref).strip())
        if mp_err is not None or mp is None:
            findings.append(
                {
                    "severity": "error",
                    "code": "stages_path_escapes_repo_root",
                    "detail": f"provides.agent.stages_ref '{stages_ref}' escapes repository root ({mp_err})",
                }
            )
        elif not mp.is_file():
            broken_refs.append({"source": "opl-package.json", "missing_ref": stages_ref})
        else:
            manifest_bytes = mp.stat().st_size
            try:
                sm = json.loads(mp.read_text(encoding="utf-8"))
                raw_stages = sm if isinstance(sm, list) else (sm.get("stages") or [])
                declared_ids = {
                    (st.get("stage_id") or st.get("id"))
                    for st in raw_stages
                    if isinstance(st, dict) and (st.get("stage_id") or st.get("id"))
                }
                if isinstance(sm, dict) and isinstance(sm.get("execution_tracks"), dict):
                    for track_name, track_stages in sm["execution_tracks"].items():
                        if isinstance(track_stages, list):
                            for ts in track_stages:
                                if ts not in declared_ids:
                                    findings.append(
                                        {
                                            "severity": "error",
                                            "code": "undeclared_stage_in_execution_track",
                                            "detail": f"execution_tracks.{track_name} references undeclared stage '{ts}'",
                                        }
                                    )
                for st in raw_stages:
                    if not isinstance(st, dict):
                        continue
                    sid = st.get("stage_id") or st.get("id") or "<unknown>"
                    if "scholar_skill_ids" in st:
                        findings.append(
                            {
                                "severity": "warning",
                                "code": "deprecated_scholar_skill_ids",
                                "detail": f"Stage '{sid}' uses deprecated 'scholar_skill_ids'; migrate to generic 'dependency_skill_ids'",
                            }
                        )
                    for carrier_key in ("executor", "executor_id", "model", "model_id"):
                        if st.get(carrier_key):
                            findings.append(
                                {
                                    "severity": "warning",
                                    "code": "hardcoded_stage_carrier",
                                    "detail": f"Stage '{sid}' hardcodes '{carrier_key}={st.get(carrier_key)}'; keep stages carrier-agnostic",
                                }
                            )
            except json.JSONDecodeError:
                findings.append(
                    {
                        "severity": "error",
                        "code": "malformed_stage_manifest_json",
                        "detail": f"Failed to parse JSON at {stages_ref}",
                    }
                )

    # 5. Scan key operational surfaces (including bin/* launchers, eval/suite.json, and stage prompts) for broken refs
    key_surfaces: list[Path] = [pkg_file]
    for cand in [
        "agent/stages/manifest.json",
        "agent/manifest.json",
        "agent/primary_skill/SKILL.md",
        "agent/tools/domain_affordances.md",
        "contracts/runtime-program/current-program.json",
        "eval/suite.json",
    ]:
        cp = repo_root / cand
        if cp.is_file():
            key_surfaces.append(cp)
    for extra_dir, pattern in (
        (repo_root / "skills", "SKILL.md"),
        (repo_root / "agent" / "prompts", "*.md"),
        (repo_root / "bin", "*"),
    ):
        if extra_dir.is_dir():
            for sp in sorted(extra_dir.rglob(pattern)):
                if sp.is_file():
                    key_surfaces.append(sp)

    seen_broken: set[tuple[str, str]] = set()
    for fp in key_surfaces:
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        rel_src = str(fp.relative_to(repo_root))
        for m in sorted(set(PATH_REF_RE.findall(txt))):
            if any(ch_tok in m for ch_tok in "*{}<>"):
                continue
            if not (repo_root / m).exists() and not (fp.parent / m).exists():
                key = (rel_src, m)
                if key not in seen_broken:
                    seen_broken.add(key)
                    broken_refs.append({"source": rel_src, "missing_ref": m})

    # 6. Audit eval/suite.json behavioral coverage when strict_behavioral is requested
    eval_file = repo_root / "eval" / "suite.json"
    behavioral_case_count = 0
    smoke_case_count = 0
    if eval_file.is_file():
        try:
            suite_obj = json.loads(eval_file.read_text(encoding="utf-8"))
            for pc in suite_obj.get("public_cases") or []:
                if not isinstance(pc, dict):
                    continue
                kind = pc.get("kind")
                if (kind in {"contribution_action", "command"} and pc.get("expect_ok") is not False
                        and pc.get("expect_exit_code", 0) == 0 and any(pc.get(field) for field in (
                            "expect_json", "expect_json_contains", "expect_json_min_lengths",
                            "expect_workspace_files", "expect_workspace_file_contains",
                        ))):
                    behavioral_case_count += 1
                elif kind == "contribution_smoke":
                    smoke_case_count += 1
        except json.JSONDecodeError:
            findings.append(
                {
                    "severity": "error",
                    "code": "malformed_eval_suite_json",
                    "detail": "Failed to parse JSON at eval/suite.json",
                }
            )
    if strict_behavioral and intent == "agent" and behavioral_case_count == 0:
        findings.append(
            {
                "severity": "error",
                "code": "missing_behavioral_eval_cases",
                "detail": "Add a successful action or command case with assertions on JSON results or workspace files.",
            }
        )

    # 7. Scan runtime code for Anti-Pattern G tokens & duplicated framework wheels
    anti_pattern_hits: list[str] = []
    for sub in ["src", "runtime", "python", "scripts"]:
        sd = repo_root / sub
        if not sd.is_dir():
            continue
        for dp, dns, fns in os.walk(sd):
            dns[:] = [d for d in dns if d not in {"__pycache__", ".venv", "node_modules"}]
            if Path(dp).name == "opl_framework":
                findings.append(
                    {
                        "severity": "warning",
                        "code": "private_opl_framework_wheel",
                        "detail": f"Private '{Path(dp).relative_to(repo_root)}' directory found; reuse opl_client.helpers or @opl/guest-sdk",
                    }
                )
            for fn in fns:
                if fn.endswith((".py", ".mjs", ".ts", ".js")) and fn != "oma_toolkit.py":
                    p = Path(dp) / fn
                    body = p.read_text(encoding="utf-8", errors="ignore")
                    for tok in ANTI_PATTERN_G_TOKENS:
                        if tok in body:
                            anti_pattern_hits.append(f"{p.relative_to(repo_root)}:{tok}")
                    for wtok in WHEEL_DUPLICATION_TOKENS:
                        if wtok in body:
                            findings.append(
                                {
                                    "severity": "warning",
                                    "code": "manual_sdk_pathfinder_boilerplate",
                                    "detail": f"{p.relative_to(repo_root)} contains '{wtok}'; delegate to opld-injected Guest SDK",
                                }
                            )

    has_error = any(f.get("severity") == "error" for f in findings)
    digest_info = None
    try:
        digest_info = compute_package_digest(repo_root)
    except ValueError as sym_err:
        findings.append({"severity": "error", "code": "symlink_forbidden", "detail": str(sym_err)})
        has_error = True

    return {
        "ok": len(broken_refs) == 0 and len(anti_pattern_hits) == 0 and not has_error,
        "package_id": pkg_id,
        "version": identity.get("version"),
        "intent": intent,
        "repo": str(repo_root),
        "candidate_digest": digest_info["digest"] if digest_info else None,
        "stage_manifest_bytes": manifest_bytes,
        "behavioral_case_count": behavioral_case_count,
        "smoke_case_count": smoke_case_count,
        "broken_ref_count": len(broken_refs),
        "broken_refs": broken_refs,
        "anti_pattern_g_hits": anti_pattern_hits,
        "forbidden_mirrors": forbidden_mirrors,
        "findings": findings,
    }


def adopt_repo(
    repo_root: Path,
    *,
    complement: bool = True,
    pkg_id_override: str | None = None,
) -> dict[str, Any]:
    """Non-destructively take over an existing repository and establish an exact baseline."""
    repo_root = repo_root.resolve()
    if not repo_root.is_dir():
        return {"ok": False, "exit_code": 2, "error": "repo_not_found", "repo": str(repo_root)}

    pkg_file = repo_root / "opl-package.json"
    inferred_id = pkg_id_override
    inferred_intent = "agent"
    inferred_runtime = "python"
    if pkg_file.is_file():
        pkg = json.loads(pkg_file.read_text(encoding="utf-8"))
        ident = pkg.get("identity") or {}
        inferred_id = inferred_id or ident.get("id")
        inferred_intent = ident.get("intent") or "agent"
        runtimes = ((pkg.get("dependencies") or {}).get("runtimes") or [])
        if any(isinstance(r, dict) and r.get("name") == "node" for r in runtimes):
            inferred_runtime = "node"
    else:
        if any(repo_root.glob("**/*.mjs")) or (repo_root / "package.json").is_file():
            inferred_runtime = "node"
    if not inferred_id:
        raw_slug = re.sub(r"[^a-z0-9]+", "-", repo_root.name.lower()).strip("-")
        inferred_id = raw_slug or "adopted-agent"

    complement_report: dict[str, Any] | None = None
    if complement:
        complement_report = scaffold_minimal_package(
            repo_root,
            pkg_id=inferred_id,
            intent=inferred_intent,
            runtime=inferred_runtime,
            mode="complement",
            force=False,
        )

    diag = diagnose_repo(repo_root, probe_runtime=True, strict_behavioral=False)
    git_head = None
    try:
        git_proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if git_proc.returncode == 0:
            git_head = git_proc.stdout.strip()
    except Exception:
        git_head = None

    return {
        "ok": diag["ok"],
        "exit_code": 0 if diag["ok"] else 1,
        "mode": "takeover",
        "package_id": diag.get("package_id") or inferred_id,
        "version": diag.get("version"),
        "repo": str(repo_root),
        "git_commit": git_head,
        "baseline_digest": diag.get("candidate_digest"),
        "complement": complement_report,
        "diagnosis": diag,
    }


def _find_foundry_cli_mjs() -> Path | None:
    relative = Path("extensions/foundry/src/cli.mjs")
    if root := os.environ.get("OPL_FRAMEWORK_ROOT"):
        explicit = Path(root).expanduser().resolve() / relative
        return explicit if explicit.is_file() else None
    sibling = Path(__file__).resolve().parents[2] / "one-person-lab" / relative
    if sibling.is_file():
        return sibling
    if opl := shutil.which("opl"):
        try:
            probe = subprocess.run([opl, "pack", "inspect", "opl-foundry", "--json"],
                                   capture_output=True, text=True, timeout=5, check=True)
            install = json.loads(probe.stdout).get("install_path")
            if install and (cli := Path(install) / "src" / "cli.mjs").is_file():
                return cli.resolve()
        except (OSError, subprocess.SubprocessError, ValueError, AttributeError):
            pass
        bundled = Path(opl).resolve().parent.parent / relative
        if bundled.is_file():
            return bundled
    return None


def _find_node_bin() -> str | None:
    for cand in (shutil.which("node"), "/opt/homebrew/bin/node", "/usr/local/bin/node"):
        if cand and Path(cand).is_file():
            return str(cand)
    return None


def _owning_surface_for_failure(failure_class: str) -> str:
    mapping = {
        "entrypoint_or_runtime_crash": "runtime_or_launcher",
        "unimplemented_business_action": "runtime_action_handlers",
        "behavioral_assertion_failed": "domain_method_or_prompt",
        "stage_or_manifest_defect": "package_or_stage_manifest",
        "safety_boundary_violation": "workspace_path_containment",
        "gate_threshold_unmet": "evaluation_quality_floor",
        "cost_or_latency_exceeded": "resource_efficiency",
    }
    return mapping.get(failure_class, "domain_implementation")


def verify_agent(
    repo_root: Path,
    *,
    baseline_dir: Path | None = None,
    state_dir: Path | None = None,
    require_behavioral_cases: bool = False,
) -> dict[str, Any]:
    """Closed-loop verification: diagnose-repo + Foundry behavioral eval (+ optional baseline compare)."""
    repo_root = repo_root.resolve()
    diag = diagnose_repo(
        repo_root,
        probe_runtime=True,
        strict_behavioral=require_behavioral_cases,
    )

    foundry_cli = _find_foundry_cli_mjs()
    node_bin = _find_node_bin()
    if foundry_cli is None or node_bin is None:
        return {
            "ok": False,
            "exit_code": 2,
            "error": "foundry_runtime_unavailable",
            "message": "Install Node.js and opl-foundry or set OPL_FRAMEWORK_ROOT to a Framework checkout.",
            "diagnosis": diag,
        }

    owns_temp_state = state_dir is None
    eff_state_dir = state_dir.resolve() if state_dir is not None else Path(tempfile.mkdtemp(prefix="oma-verify-state-"))
    try:
        js_driver = (
            "import { pathToFileURL } from 'node:url';\n"
            "const cliMod = await import(pathToFileURL(process.argv[1]).href);\n"
            "const ext = cliMod.registerFoundryCli({ caller_cwd: process.argv[2] });\n"
            "let cmpRes = null;\n"
            "if (process.argv[4]) {\n"
            "  cmpRes = ext.handlers.compare([], { baseline: process.argv[4], candidate: process.argv[2], 'state-dir': process.argv[3] });\n"
            "}\n"
            "const evalRes = cmpRes?.candidate_evaluation ?? ext.handlers.eval([process.argv[2]], { 'state-dir': process.argv[3] });\n"
            "if (cmpRes) delete cmpRes.candidate_evaluation;\n"
            "process.stdout.write(JSON.stringify({ eval: evalRes, compare: cmpRes }));\n"
        )
        proc = subprocess.run(
            [
                node_bin,
                "--input-type=module",
                "-e",
                js_driver,
                str(foundry_cli),
                str(repo_root),
                str(eff_state_dir),
                str(baseline_dir.resolve()) if baseline_dir is not None else "",
            ],
            cwd=str(repo_root),
            env=_build_probe_env(eff_state_dir),
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if proc.returncode != 0:
            return {
                "ok": False,
                "exit_code": 2,
                "error": "foundry_driver_failed",
                "stderr": (proc.stderr or proc.stdout)[:400],
                "diagnosis": diag,
            }

        foundry_payload = json.loads(proc.stdout)
        eval_res = foundry_payload["eval"]
        cmp_res = foundry_payload["compare"]

        root_causes: list[dict[str, Any]] = []
        for f in diag.get("findings") or []:
            if f.get("severity") == "error":
                root_causes.append(
                    {
                        "source": "diagnose_repo",
                        "failure_class": f.get("code"),
                        "owning_surface": "package_or_runtime_structure",
                        "detail": f.get("detail"),
                    }
                )
        for br in diag.get("broken_refs") or []:
            root_causes.append(
                {
                    "source": "diagnose_repo",
                    "failure_class": "broken_file_reference",
                    "owning_surface": br.get("source"),
                    "detail": f"Missing referenced file '{br.get('missing_ref')}'",
                }
            )
        for fc in eval_res.get("failure_classification") or []:
            f_cls = fc.get("failure_class") or "behavioral_assertion_failed"
            root_causes.append(
                {
                    "source": "foundry_eval",
                    "failure_class": f_cls,
                    "case_id": fc.get("case_id"),
                    "gate_id": fc.get("gate_id"),
                    "owning_surface": _owning_surface_for_failure(f_cls),
                    "detail": fc.get("detail"),
                }
            )

        cmp_ok = True if cmp_res is None else bool(cmp_res.get("ok"))
        # Older evaluators can report a passing score alongside failed business cases.
        case_results = eval_res.get("public_results", [])
        failed_execution = any(
            case.get("kind") in {"command", "contribution_action", "contribution_smoke"}
            and not case.get("passed") for case in case_results
        )
        if require_behavioral_cases and not any(
            case.get("kind") in {"command", "contribution_action"} and case.get("passed")
            for case in case_results
        ):
            failed_execution = True
            root_causes.append({"source": "foundry_eval", "failure_class": "no_passing_business_case"})
        overall_ok = bool(diag["ok"]) and bool(eval_res.get("ok")) and cmp_ok and not failed_execution

        return {
            "ok": overall_ok,
            "exit_code": 0 if overall_ok else 1,
            "package_id": diag.get("package_id"),
            "candidate_digest": eval_res.get("candidate_digest") or diag.get("candidate_digest"),
            "diagnosis": diag,
            "evaluation": eval_res,
            "comparison": cmp_res,
            "root_causes": root_causes,
        }
    finally:
        if owns_temp_state and eff_state_dir.exists():
            shutil.rmtree(eff_state_dir, ignore_errors=True)


def _default_lessons_ledger_path(explicit_ledger: Path | None) -> Path:
    if explicit_ledger is not None:
        return explicit_ledger.resolve()
    state_base = os.environ.get("OPL_STATE_DIR") or str(Path.home() / ".opl" / "state")
    return Path(state_base).expanduser().resolve() / "oma" / "self-evolution-lessons.jsonl"


def record_lesson(
    *,
    target_agent_id: str,
    failure_class: str,
    summary: str,
    repair_applied: str,
    preventive_template_rule: str | None = None,
    ledger_path: Path | None = None,
) -> dict[str, Any]:
    target = _default_lessons_ledger_path(ledger_path)
    entry = {
        "surface_kind": "oma_self_evolution_lesson",
        "version": "oma-self-evolution-lesson.v1",
        "recorded_at": _now_iso(),
        "target_agent_id": target_agent_id,
        "failure_class": failure_class,
        "summary": summary,
        "repair_applied": repair_applied,
        "preventive_template_rule": preventive_template_rule,
    }
    with _locked_directory(target.parent):
        existing_lines = target.read_text(encoding="utf-8").splitlines() if target.is_file() else []
        next_text = "\n".join([*existing_lines, json.dumps(entry, ensure_ascii=False)]) + "\n"
        _atomic_write_text(target, next_text)
    return {"ok": True, "ledger_path": str(target), "total_lessons": len(existing_lines) + 1, "entry": entry}


def summarize_lessons(*, ledger_path: Path | None = None, min_occurrences: int = 2) -> dict[str, Any]:
    target = _default_lessons_ledger_path(ledger_path)
    if not target.is_file():
        return {
            "ok": True,
            "ledger_path": str(target),
            "total_lessons": 0,
            "by_failure_class": {},
            "mother_machine_candidates": [],
        }
    by_class: dict[str, dict[str, Any]] = {}
    total = 0
    for raw in target.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        rec = json.loads(line)
        total += 1
        fc = str(rec.get("failure_class") or "unknown")
        bucket = by_class.setdefault(fc, {"count": 0, "agents": set(), "rules": []})
        bucket["count"] += 1
        if rec.get("target_agent_id"):
            bucket["agents"].add(str(rec["target_agent_id"]))
        rule = rec.get("preventive_template_rule")
        if rule and rule not in bucket["rules"]:
            bucket["rules"].append(rule)

    serialized_by_class: dict[str, Any] = {}
    candidates: list[dict[str, Any]] = []
    for fc, info in sorted(by_class.items(), key=lambda kv: (-kv[1]["count"], kv[0])):
        agents_sorted = sorted(info["agents"])
        serialized_by_class[fc] = {
            "count": info["count"],
            "distinct_agent_count": len(agents_sorted),
            "agents": agents_sorted,
            "proposed_rules": info["rules"],
        }
        if info["count"] >= min_occurrences or len(agents_sorted) >= min_occurrences:
            candidates.append(
                {
                    "failure_class": fc,
                    "occurrences": info["count"],
                    "affected_agents": agents_sorted,
                    "recommended_oma_upgrade": info["rules"][0]
                    if info["rules"]
                    else f"Promote '{fc}' guard into oma_toolkit scaffold & diagnose-repo.",
                }
            )
    return {
        "ok": True,
        "ledger_path": str(target),
        "total_lessons": total,
        "by_failure_class": serialized_by_class,
        "mother_machine_candidates": candidates,
    }


SERVE_WEBUI_TEMPLATES = (
    "medical-consult",
    "research-studio",
    "chat-copilot",
    "task-report",
    "headless-api",
)
SERVE_AUTH_MODES = (
    "public_demo",
    "invite_code",
    "email_password",
    "external_oidc",
)
SERVE_CODE_EXEC_ADAPTERS = (
    "none",
    "constrained_local",
    "opensandbox_fabric",
)
SERVE_MEDICAL_REVIEW_STATES = [
    "draft",
    "needs_review",
    "accepted",
    "rejected",
    "unsafe",
    "unknown",
    "superseded",
]
_MEDICAL_KEYWORDS = {
    "medical", "clinical", "patient", "phi", "diagnosis", "triage",
    "hospital", "ehr", "prescription", "healthcare", "pathology",
    "radiology", "oncology", "cardiology", "medicine",
}
_CODE_EXEC_TOKENS = {
    "code_exec", "python_sandbox", "shell_exec", "plotting",
    "notebook", "subprocess", "sandbox", "jupyter",
}
_SERVE_FORBIDDEN_KEY_NAMES = {
    "api_key", "apikey", "secret", "client_secret", "password",
    "access_token", "refresh_token", "bearer_token", "private_key",
    "kubeconfig", "registry_password",
}
_SERVE_SECRET_VALUE_RE = re.compile(
    r"(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)"
)
_SERVE_HOST_LEAK_RE = re.compile(
    r"(?:/Users/[A-Za-z0-9_.-]+|/home/[A-Za-z0-9_.-]+|"
    r"\b(?:192\.168|10\.\d+|172\.(?:1[6-9]|2\d|3[01])|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7]))\.\d+\.\d+\b)"
)
_DEFAULT_DISCLAIMER_ZH = "本服务生成结果仅供参考与辅助整理，不构成医疗诊断、处方或治疗建议；高风险结论须经授权临床人员复核。"
_DEFAULT_DISCLAIMER_EN = "Outputs are for assistive review only and do not constitute medical diagnosis, prescription, or treatment advice. High-risk conclusions require authorized clinician review."


def _pick_localized(val: Any, lang: str, fallback: str = "") -> str:
    if isinstance(val, dict):
        return str(val.get(lang) or val.get("en-US") or val.get("zh-CN") or fallback)
    if isinstance(val, str) and val.strip():
        return val.strip()
    return fallback


def _scan_serve_payload_forbidden(obj: Any, path_prefix: str = "$") -> list[str]:
    violations: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            kl = str(k).lower()
            cur = f"{path_prefix}.{k}"
            if kl in _SERVE_FORBIDDEN_KEY_NAMES:
                violations.append(f"forbidden secret-like field {cur}")
            violations.extend(_scan_serve_payload_forbidden(v, cur))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            violations.extend(_scan_serve_payload_forbidden(item, f"{path_prefix}[{idx}]"))
    elif isinstance(obj, str):
        if _SERVE_SECRET_VALUE_RE.search(obj):
            violations.append(f"secret token literal detected at {path_prefix}")
        if _SERVE_HOST_LEAK_RE.search(obj):
            violations.append(f"host path or private IP detected at {path_prefix}")
    return violations


def _normalize_actions(pkg: dict[str, Any], action_catalog: Any | None) -> tuple[list[dict[str, Any]], list[str]]:
    warnings: list[str] = []
    raw_actions: list[dict[str, Any]] = []
    if isinstance(action_catalog, list):
        raw_actions = [a for a in action_catalog if isinstance(a, dict)]
    elif isinstance(action_catalog, dict) and isinstance(action_catalog.get("actions"), list):
        raw_actions = [a for a in action_catalog["actions"] if isinstance(a, dict)]
    elif action_catalog is None:
        warnings.append("action_catalog_missing_fallback")

    actions: list[dict[str, Any]] = []
    for entry in raw_actions:
        aid = str(entry.get("id") or entry.get("action_id") or "").strip()
        if not aid:
            continue
        scope_obj = entry.get("execution_scope")
        if isinstance(scope_obj, dict):
            scope = "work_item" if scope_obj.get("kind") == "work_item" else "workspace"
        elif scope_obj == "work_item":
            scope = "work_item"
        else:
            scope = "workspace"
        inp_schema = entry.get("input_schema") if isinstance(entry.get("input_schema"), dict) else {"type": "object"}
        out_schema = entry.get("output_schema") if isinstance(entry.get("output_schema"), dict) else {"type": "object"}
        streaming = bool(entry.get("streaming", False))
        long_running = bool(entry.get("long_running", False))
        item: dict[str, Any] = {
            "id": aid,
            "execution_scope": scope,
            "input_schema": inp_schema,
            "output_schema": out_schema,
            "streaming": streaming,
            "long_running": long_running,
        }
        title_zh = _pick_localized(entry.get("title") or entry.get("name"), "zh-CN", str(entry.get("title_zh") or ""))
        title_en = _pick_localized(entry.get("title") or entry.get("name"), "en-US", str(entry.get("title_en") or ""))
        if title_zh:
            item["title_zh"] = title_zh[:120]
        if title_en:
            item["title_en"] = title_en[:120]
        actions.append(item)

    if not actions:
        ident = pkg.get("identity") or {}
        shortcuts = ident.get("home_shortcuts") or []
        fallback_id = ""
        if shortcuts and isinstance(shortcuts[0], dict):
            fallback_id = str(shortcuts[0].get("id") or "").strip()
        if not fallback_id:
            fallback_id = str(ident.get("id") or "invoke").strip()
        actions.append(
            {
                "id": fallback_id,
                "title_zh": _pick_localized(ident.get("name"), "zh-CN", fallback_id)[:120],
                "title_en": _pick_localized(ident.get("name"), "en-US", fallback_id)[:120],
                "execution_scope": "workspace",
                "input_schema": {"type": "object"},
                "output_schema": {"type": "object"},
                "streaming": (ident.get("intent") != "channel"),
                "long_running": False,
            }
        )
    return actions, warnings


def _detect_medical_gate(pkg: dict[str, Any], raw_actions: list[dict[str, Any]], forced: bool) -> bool:
    if forced:
        return True
    ident = pkg.get("identity") or {}
    keywords = {str(k).strip().lower() for k in (ident.get("keywords") or [])}
    if keywords & _MEDICAL_KEYWORDS:
        return True
    provides = pkg.get("provides") or {}
    domain_tag = str(provides.get("domain") or "").strip().lower()
    if domain_tag in _MEDICAL_KEYWORDS:
        return True
    for act in raw_actions:
        data_class = act.get("data_class") or []
        if isinstance(data_class, str):
            data_class = [data_class]
        if any(str(dc).strip().lower() in {"phi", "clinical", "patient"} for dc in data_class):
            return True
        if bool(act.get("requires_human_review", False)):
            return True
    return False


def _detect_code_exec_required(pkg: dict[str, Any], raw_actions: list[dict[str, Any]], forced: bool) -> bool:
    if forced:
        return True
    for act in raw_actions:
        for field in ("side_effects", "capabilities", "requires"):
            vals = act.get(field) or []
            if isinstance(vals, str):
                vals = [vals]
            if any(str(v).strip().lower() in _CODE_EXEC_TOKENS for v in vals):
                return True
    deps = pkg.get("dependencies") or {}
    dep_pkgs = deps.get("packages") or deps.get("runtimes") or []
    for item in dep_pkgs:
        name = str(item.get("id") or item.get("name") or "").strip().lower() if isinstance(item, dict) else str(item).strip().lower()
        if any(tok in name for tok in ("sandbox", "code-exec", "code_exec", "jupyter")):
            return True
    return False


def _detect_has_multi_file_artifact_io(raw_actions: list[dict[str, Any]]) -> bool:
    for act in raw_actions:
        inp = json.dumps(act.get("input_schema") or {}, ensure_ascii=False).lower()
        out = json.dumps(act.get("output_schema") or {}, ensure_ascii=False).lower()
        if ("file" in inp or "upload" in inp or "table" in inp or "document" in inp) and (
            "chart" in out or "figure" in out or "artifact" in out or "report" in out or "table" in out
        ):
            return True
    return False


def _read_eval_receipt(eval_receipt_path: Path | None, allow_draft_preview: bool) -> tuple[bool, str | None, list[str]]:
    if eval_receipt_path is None:
        if allow_draft_preview:
            return False, None, ["draft_preview_without_eval_receipt"]
        raise ValueError("Refusing export without --eval-receipt showing passed Foundry eval (use --allow-draft-preview for local drafts).")
    raw = json.loads(eval_receipt_path.read_text(encoding="utf-8"))
    eval_obj = raw.get("evaluation") if isinstance(raw.get("evaluation"), dict) else raw
    passed = bool(raw.get("ok") is True and (eval_obj is raw or eval_obj.get("ok") is not False))
    if "evaluation" not in raw and "passed" in raw:
        passed = bool(raw.get("passed") is True)
    eval_ref = raw.get("candidate_digest") or eval_obj.get("candidate_digest") or raw.get("eval_ref") or eval_receipt_path.name
    if eval_ref is not None:
        eval_ref = str(eval_ref)[:256]
    if not passed:
        if allow_draft_preview:
            return False, eval_ref, ["draft_preview_eval_not_passed"]
        raise ValueError("Foundry eval receipt did not pass; export blocked (fail-closed).")
    return True, eval_ref, []


def export_serve_manifest(
    repo_root: Path,
    *,
    eval_receipt_path: Path | None = None,
    output_path: Path | None = None,
    template_override: str | None = None,
    auth_mode_override: str | None = None,
    force_code_exec: bool = False,
    force_medical_gate: bool = False,
    allow_draft_preview: bool = False,
) -> dict[str, Any]:
    """Deterministically derive opl.serve_manifest.v1 and stack_profile_projection."""
    repo_root = repo_root.resolve()
    pkg_path = repo_root / "opl-package.json"
    if not pkg_path.is_file():
        return {"ok": False, "exit_code": 1, "error": "missing_opl_package_json"}

    pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
    if pkg.get("schema_version") != "opl.package.v2":
        return {"ok": False, "exit_code": 1, "error": "unsupported_package_schema", "schema_version": pkg.get("schema_version")}

    diag = diagnose_repo(repo_root, probe_runtime=False, strict_behavioral=False)
    if not diag.get("ok"):
        return {
            "ok": False,
            "exit_code": 1,
            "error": "diagnose_repo_failed",
            "findings": [f for f in diag.get("findings") or [] if f.get("severity") == "error"],
            "broken_refs": diag.get("broken_refs") or [],
        }

    try:
        eval_passed, eval_ref, warnings = _read_eval_receipt(eval_receipt_path, allow_draft_preview)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return {"ok": False, "exit_code": 1, "error": "eval_receipt_gate_failed", "message": str(exc)}

    action_catalog_path = repo_root / "contracts" / "action_catalog.json"
    action_catalog: Any | None = None
    if action_catalog_path.is_file():
        action_catalog = json.loads(action_catalog_path.read_text(encoding="utf-8"))
    raw_actions: list[dict[str, Any]] = []
    if isinstance(action_catalog, list):
        raw_actions = [a for a in action_catalog if isinstance(a, dict)]
    elif isinstance(action_catalog, dict) and isinstance(action_catalog.get("actions"), list):
        raw_actions = [a for a in action_catalog["actions"] if isinstance(a, dict)]

    # Scan source inputs for secret or private host leaks before deriving anything.
    input_leaks = _scan_serve_payload_forbidden(pkg, "opl-package.json") + _scan_serve_payload_forbidden(action_catalog or {}, "action_catalog.json")
    if input_leaks:
        return {"ok": False, "exit_code": 1, "error": "forbidden_sensitive_content", "violations": input_leaks}

    actions, action_warnings = _normalize_actions(pkg, action_catalog)
    warnings.extend(action_warnings)

    ident = pkg.get("identity") or {}
    pkg_id = str(ident.get("id") or "").strip()
    pkg_version = str(ident.get("version") or "0.1.0").strip()
    intent = str(ident.get("intent") or "agent").strip()
    if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", pkg_id):
        return {"ok": False, "exit_code": 1, "error": "invalid_package_id", "package_id": pkg_id}

    medical_enabled = _detect_medical_gate(pkg, raw_actions, force_medical_gate)
    code_exec_required = _detect_code_exec_required(pkg, raw_actions, force_code_exec)
    has_streaming = any(a.get("streaming") for a in actions)
    has_long_running = any(a.get("long_running") for a in actions)

    # 3.3 deterministic template priority
    if medical_enabled:
        recommended_template = "medical-consult"
        allowed_templates = ["medical-consult", "chat-copilot", "task-report"]
    elif intent == "channel" or (not has_streaming and not has_long_running and len(raw_actions) > 0 and all(str(a.get("surface") or "").lower() == "api" for a in raw_actions)):
        recommended_template = "headless-api"
        allowed_templates = ["headless-api", "task-report"]
    elif _detect_has_multi_file_artifact_io(raw_actions) or (code_exec_required and not all(a.get("streaming") for a in actions)):
        recommended_template = "research-studio"
        allowed_templates = ["research-studio", "task-report", "chat-copilot"]
    elif has_long_running and not has_streaming:
        recommended_template = "task-report"
        allowed_templates = ["task-report", "chat-copilot", "headless-api"]
    else:
        recommended_template = "chat-copilot"
        allowed_templates = ["chat-copilot", "task-report", "research-studio", "headless-api"]

    if template_override is not None:
        if template_override not in SERVE_WEBUI_TEMPLATES:
            return {"ok": False, "exit_code": 1, "error": "invalid_template", "template": template_override}
        selected_template = template_override
        if selected_template not in allowed_templates:
            allowed_templates = [selected_template, *allowed_templates]
    else:
        selected_template = recommended_template

    # If medical-consult is explicitly chosen, activate medical_review_gate (never weaken).
    if selected_template == "medical-consult":
        medical_enabled = True

    # 3.4 auth recommendation
    has_sensitive_write = any(
        bool(a.get("mutating") or a.get("write_scope") or a.get("requires_auth"))
        for a in raw_actions
    )
    if medical_enabled or has_sensitive_write:
        recommended_auth = "invite_code"
        allowed_auth_modes = ["invite_code", "email_password", "external_oidc"]
    elif code_exec_required:
        recommended_auth = "invite_code"
        allowed_auth_modes = ["invite_code", "email_password", "external_oidc", "public_demo"]
    else:
        recommended_auth = "public_demo"
        allowed_auth_modes = ["public_demo", "invite_code", "email_password", "external_oidc"]

    selected_auth = auth_mode_override or recommended_auth
    if selected_auth not in SERVE_AUTH_MODES:
        return {"ok": False, "exit_code": 1, "error": "invalid_auth_mode", "auth_mode": selected_auth}
    if medical_enabled and selected_auth == "public_demo":
        return {"ok": False, "exit_code": 1, "error": "medical_gate_forbids_public_demo"}

    quotas = {
        "max_requests_per_day": 10 if (code_exec_required and selected_auth == "public_demo") else 50,
        "max_tokens_per_day": 100000,
        "max_storage_mb_per_user": 100,
        "max_concurrent_sessions_per_user": 2,
        "max_upload_mb": 20,
        "retention_days": 90,
    }
    max_exec_seconds = 15 if (code_exec_required and selected_auth == "public_demo") else 30
    max_memory_mb = 512

    isolation_tier = "tier_b_code_exec" if code_exec_required else "tier_a_shared_process"
    code_exec_adapter = "constrained_local" if code_exec_required else "none"

    title_zh = _pick_localized(ident.get("name"), "zh-CN", pkg_id)[:120]
    title_en = _pick_localized(ident.get("name"), "en-US", pkg_id)[:120]
    summary_zh = _pick_localized(ident.get("summary"), "zh-CN", "")[:500]
    summary_en = _pick_localized(ident.get("summary"), "en-US", "")[:500]

    branding_core: dict[str, Any] = {
        "title_zh": title_zh,
        "title_en": title_en,
        "summary_zh": summary_zh,
        "summary_en": summary_en,
    }
    if medical_enabled:
        serve_hints = pkg.get("host_hints", {}).get("serve", {}) if isinstance(pkg.get("host_hints"), dict) else {}
        disc_zh = str(serve_hints.get("disclaimer_text_zh") or "").strip() if isinstance(serve_hints, dict) else ""
        disc_en = str(serve_hints.get("disclaimer_text_en") or "").strip() if isinstance(serve_hints, dict) else ""
        if not disc_zh and not disc_en:
            disc_zh = _DEFAULT_DISCLAIMER_ZH
            disc_en = _DEFAULT_DISCLAIMER_EN
            warnings.append("default_medical_disclaimer_applied")
        if disc_zh:
            branding_core["disclaimer_text_zh"] = disc_zh[:1000]
        if disc_en:
            branding_core["disclaimer_text_en"] = disc_en[:1000]

    ui_branding = dict(branding_core)
    icon_ref = ident.get("icon")
    if isinstance(icon_ref, str) and icon_ref.strip():
        ui_branding["icon_ref"] = icon_ref.strip()[:256]

    medical_gate = {
        "enabled": medical_enabled,
        "disclaimer_required": medical_enabled,
        "phi_redaction_level": "strict_phi" if medical_enabled else "none",
        "review_states": list(SERVE_MEDICAL_REVIEW_STATES),
        "require_human_signoff_before_release": medical_enabled,
    }
    persistence = {
        "root_path": "/var/lib/opl-serve",
        "tenant_isolation": "directory_and_sqlite_wal",
        "required_subdirs": ["tenants", "migrations", "audit", "cache"],
        "backup_before_upgrade": True,
    }

    runtimes = (pkg.get("dependencies") or {}).get("runtimes") or []
    runtime_names = {str(r.get("name") or "").lower() for r in runtimes if isinstance(r, dict)}
    if "python" in runtime_names and "node" in runtime_names:
        language = "mixed"
    elif "node" in runtime_names:
        language = "node"
    elif "go" in runtime_names:
        language = "go"
    else:
        language = "python"

    entrypoint_kind = "action_catalog" if raw_actions else ("headless_rpc" if intent == "channel" else "agent_stages")
    pkg_digest = compute_package_digest(repo_root)["digest"]

    stack_profile_projection: dict[str, Any] = {
        "schema_version": "opl.service_stack_profile.v1",
        "webui_template": selected_template,
        "isolation_tier": isolation_tier,
        "code_exec": {
            "adapter": code_exec_adapter,
            "network_egress": "none",
            "max_exec_seconds": max_exec_seconds,
            "max_memory_mb": max_memory_mb,
        },
        "auth": {
            "mode": selected_auth,
            "owner_admin_path": "/_owner_admin",
            "quotas": quotas,
            "oidc": {
                "issuer_url": None,
                "client_id": None,
                "client_secret_ref": None,
            },
        },
        "medical_review_gate": medical_gate,
        "persistence": persistence,
        "branding": branding_core,
        "source_manifest_ref": {
            "schema_version": "opl.serve_manifest.v1",
            "package_id": pkg_id,
            "package_version": pkg_version,
            "package_digest": pkg_digest,
            "foundry_eval_passed": eval_passed,
        },
    }

    manifest: dict[str, Any] = {
        "schema_version": "opl.serve_manifest.v1",
        "package": {
            "id": pkg_id,
            "version": pkg_version,
            "intent": intent,
            "package_digest": pkg_digest,
            "foundry_eval_ref": eval_ref,
            "foundry_eval_passed": eval_passed,
        },
        "runtime": {
            "language": language,
            "min_runtime_abi": "opl-runtime-abi/v1",
            "entrypoint_kind": entrypoint_kind,
        },
        "io_schema": {
            "primary_action_id": actions[0]["id"],
            "actions": actions,
        },
        "ui": {
            "recommended_template": selected_template,
            "allowed_templates": allowed_templates,
            "branding": ui_branding,
        },
        "auth_recommendation": {
            "recommended_mode": selected_auth,
            "allowed_modes": allowed_auth_modes,
            "default_quotas": dict(quotas),
        },
        "execution": {
            "code_exec_required": code_exec_required,
            "recommended_adapter": code_exec_adapter,
            "network_egress_policy": "none",
            "max_exec_seconds": max_exec_seconds,
            "max_memory_mb": max_memory_mb,
        },
        "medical_review_gate": dict(medical_gate),
        "persistence": dict(persistence),
        "stack_profile_projection": stack_profile_projection,
    }

    # Final output fail-closed leak & invariant verification.
    out_leaks = _scan_serve_payload_forbidden(manifest, "serve_manifest")
    if out_leaks:
        return {"ok": False, "exit_code": 1, "error": "forbidden_sensitive_content", "violations": out_leaks}

    target = output_path.resolve() if output_path is not None else (repo_root / "contracts" / "serve_manifest.json")
    _atomic_write_text(target, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    return {
        "ok": True,
        "exit_code": 0,
        "output_path": str(target),
        "warnings": warnings,
        "manifest": manifest,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OMA v2.4 Autonomous Agent Engineering & Evolution CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_sc = sub.add_parser("scaffold", help="Generate or complement a v2.4 Zero-Touch Open Base OPL package")
    p_sc.add_argument("--id", required=True)
    p_sc.add_argument("--intent", default="agent", choices=["agent", "app", "extension", "channel"])
    p_sc.add_argument("--runtime", default="python", choices=["python", "node"])
    p_sc.add_argument("--mode", default="create", choices=["create", "complement"])
    p_sc.add_argument("--force", action="store_true", help="Allow overwriting existing package surfaces in create mode")
    p_sc.add_argument("--output", "--target", dest="output", required=True, type=Path)
    p_sc.add_argument("--title-zh", default=None)
    p_sc.add_argument("--title-en", default=None)

    p_adopt = sub.add_parser("adopt-repo", help="Take over an existing repository non-destructively and record baseline")
    p_adopt.add_argument("--repo", required=True, type=Path)
    p_adopt.add_argument("--id", default=None)
    p_adopt.add_argument("--no-complement", action="store_true", help="Inspect only without backfilling missing v2.3 surfaces")

    p_diag = sub.add_parser("diagnose-repo", help="Audit an OPL repository for v2.4 conformance, runtime health, and anti-patterns")
    p_diag.add_argument("--repo", required=True, type=Path)
    p_diag.add_argument("--no-runtime-probe", action="store_true")
    p_diag.add_argument("--strict-behavioral", action="store_true")
    p_diag.add_argument("--json", action="store_true")

    p_ver = sub.add_parser("verify-agent", help="Run closed-loop diagnosis, behavioral evaluation, and optional baseline comparison")
    p_ver.add_argument("--repo", required=True, type=Path)
    p_ver.add_argument("--baseline", default=None, type=Path)
    p_ver.add_argument("--state-dir", default=None, type=Path)
    p_ver.add_argument("--require-behavioral-cases", action="store_true")

    p_rec = sub.add_parser("record-lesson", help="Record an engineering failure & repair lesson for OMA Layer-3 self-evolution")
    p_rec.add_argument("--agent-id", required=True)
    p_rec.add_argument("--failure-class", required=True)
    p_rec.add_argument("--summary", required=True)
    p_rec.add_argument("--repair", required=True)
    p_rec.add_argument("--rule", default=None)
    p_rec.add_argument("--ledger", default=None, type=Path)

    p_sum = sub.add_parser("summarize-lessons", help="Aggregate cross-agent failure lessons to surface OMA mother-machine upgrades")
    p_sum.add_argument("--ledger", default=None, type=Path)
    p_sum.add_argument("--min-occurrences", default=2, type=int)

    p_exp = sub.add_parser("export-serve-manifest", help="Export validated opl.serve_manifest.v1 and ServiceStackProfile projection")
    p_exp.add_argument("--repo", required=True, type=Path)
    p_exp.add_argument("--eval-receipt", default=None, type=Path)
    p_exp.add_argument("--output", default=None, type=Path)
    p_exp.add_argument("--template", default=None, choices=list(SERVE_WEBUI_TEMPLATES))
    p_exp.add_argument("--auth", "--auth-mode", dest="auth", default=None, choices=list(SERVE_AUTH_MODES))
    p_exp.add_argument("--code-exec", action="store_true")
    p_exp.add_argument("--medical-review-gate", action="store_true")
    p_exp.add_argument("--allow-draft-preview", action="store_true")

    args = parser.parse_args(argv)
    if args.cmd == "scaffold":
        res = scaffold_minimal_package(
            args.output,
            pkg_id=args.id,
            intent=args.intent,
            runtime=args.runtime,
            mode=args.mode,
            force=args.force,
            title_zh=args.title_zh,
            title_en=args.title_en,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return int(res.get("exit_code", 0 if res["ok"] else 2))

    if args.cmd == "adopt-repo":
        res = adopt_repo(
            args.repo,
            complement=not args.no_complement,
            pkg_id_override=args.id,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return int(res.get("exit_code", 0 if res["ok"] else 1))

    if args.cmd == "diagnose-repo":
        res = diagnose_repo(
            args.repo.resolve(),
            probe_runtime=not args.no_runtime_probe,
            strict_behavioral=args.strict_behavioral,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res["ok"] else 1

    if args.cmd == "verify-agent":
        res = verify_agent(
            args.repo,
            baseline_dir=args.baseline,
            state_dir=args.state_dir,
            require_behavioral_cases=args.require_behavioral_cases,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return int(res.get("exit_code", 0 if res["ok"] else 1))

    if args.cmd == "record-lesson":
        res = record_lesson(
            target_agent_id=args.agent_id,
            failure_class=args.failure_class,
            summary=args.summary,
            repair_applied=args.repair,
            preventive_template_rule=args.rule,
            ledger_path=args.ledger,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    if args.cmd == "export-serve-manifest":
        res = export_serve_manifest(
            args.repo,
            eval_receipt_path=args.eval_receipt,
            output_path=args.output,
            template_override=args.template,
            auth_mode_override=args.auth,
            force_code_exec=args.code_exec,
            force_medical_gate=args.medical_review_gate,
            allow_draft_preview=args.allow_draft_preview,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return int(res.get("exit_code", 0 if res["ok"] else 1))

    res = summarize_lessons(ledger_path=args.ledger, min_occurrences=args.min_occurrences)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
