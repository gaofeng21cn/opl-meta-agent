#!/usr/bin/env python3
"""OPL Meta Agent (OMA) Operational Toolkit (v2.3 Zero-Touch Open Base).

Provides deterministic scaffolding and repository diagnosis backing OMA's blueprint
and evolution workflow:
1. `scaffold`: Materializes a Foundry-v2 & Studio zero-touch compliant OPL package
   (self-describing seat/starter metadata, <=256KB magic-verified PNG icon,
   carrier-agnostic declarative stage manifest with `dependency_skill_ids`,
   dual-language Guest SDK contribution handler with stdlib floor, and eval suite).
2. `diagnose-repo`: Audits an existing OPL package repository for broken path refs,
   deprecated `scholar_skill_ids`, hardcoded stage carriers/models, missing Studio
   zero-touch metadata, oversized/invalid inline icons, forbidden `plugins/` mirrors,
   duplicated framework wheels, bare GUI-hostile binaries, and Anti-Pattern G locks.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat
import struct
from typing import Any
import zlib


MAX_INLINE_ICON_BYTES = 256 * 1024

PATH_REF_RE = re.compile(
    r"(?:contracts|schemas|agent|runtime|scripts|src|tools|plugins|skills|python|controllers|bin|assets|eval)/"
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


def _python_guest_helper_source(pkg_id: str) -> str:
    return f'''#!/usr/bin/env python3
"""Deterministic Guest SDK contribution & status helper for `{pkg_id}`.

Follows OPL v2.3 Floor-Ceiling Elastic Openness:
- Ceiling: delegates contained path IO, atomic JSON, and envelopes to `opl_client.helpers`
  when automatically injected by `opld`.
- Floor: falls back cleanly to Python standard library in bare environments.
"""
from __future__ import annotations

import importlib
import json
import os
from pathlib import Path
import sys
from typing import Any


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


def handle_request(payload: dict[str, Any]) -> dict[str, Any]:
    helpers = _load_opl_helpers()
    ws_root = _contained_workspace_root(payload)
    operation = str(payload.get("operation") or "read")
    ref = str(payload.get("ref") or payload.get("action") or "status")
    result_data = {{
        "ref": ref,
        "workspace_root": str(ws_root),
        "sdk_mode": "opl_client.helpers" if helpers is not None else "stdlib_floor",
    }}
    if operation == "execute":
        if helpers is not None and hasattr(helpers, "action_response_envelope"):
            return helpers.action_response_envelope(
                package_id="{pkg_id}",
                ref=ref,
                ok=True,
                result=result_data,
            )
        return {{
            "schema_version": "opl-package-app-contribution-response.v1",
            "package_id": "{pkg_id}",
            "operation": "execute",
            "ref": ref,
            "ok": True,
            "result": result_data,
        }}
    if helpers is not None and hasattr(helpers, "ready_envelope"):
        return helpers.ready_envelope(
            package_id="{pkg_id}",
            summary=f"{pkg_id} ready ({{ref}})",
            data=result_data,
        )
    return {{
        "status": "ready",
        "package_id": "{pkg_id}",
        "summary": f"{pkg_id} ready ({{ref}})",
        "data": result_data,
    }}


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "status":
        print(json.dumps(handle_request({{"operation": "read", "ref": "status"}}), ensure_ascii=False))
        return 0
    raw_stdin = "" if sys.stdin.isatty() else sys.stdin.read().strip()
    payload = json.loads(raw_stdin) if raw_stdin else {{"operation": "read", "ref": args[0] if args else "status"}}
    print(json.dumps(handle_request(payload), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _node_guest_helper_source(pkg_id: str) -> str:
    return f'''#!/usr/bin/env node
/**
 * Deterministic Node Guest SDK contribution & status helper for `{pkg_id}`.
 * Uses `@opl/guest-sdk` via `OPL_NODE_SDK_ENTRY` / `OPL_NODE_SDK_ROOT` when injected by `opld`,
 * with pure Node stdlib fallback.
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

const sdk = await loadGuestSdk();
const args = process.argv.slice(2);
const rawStdin = (args[0] === 'status' || process.stdin.isTTY) ? '' : fs.readFileSync(0, 'utf8').trim();
const payload = rawStdin ? JSON.parse(rawStdin) : {{ operation: 'read', ref: args[0] || 'status' }};
const inp = payload.input || payload.payload || {{}};
const wsRoot = path.resolve(String(inp.workspace_path || inp.workspace_root || process.env.OPL_PROFILE_WORKSPACE || process.cwd()));
const operation = String(payload.operation || 'read');
const ref = String(payload.ref || payload.action || 'status');
const data = {{
  ref,
  workspace_root: wsRoot,
  sdk_mode: sdk ? '@opl/guest-sdk' : 'stdlib_floor',
}};
const out = operation === 'execute'
  ? (sdk?.actionResponseEnvelope
      ? sdk.actionResponseEnvelope({{ packageId: '{pkg_id}', ref, ok: true, result: data }})
      : {{ schema_version: 'opl-package-app-contribution-response.v1', package_id: '{pkg_id}', operation: 'execute', ref, ok: true, result: data }})
  : (sdk?.readyEnvelope
      ? sdk.readyEnvelope({{ packageId: '{pkg_id}', summary: `{pkg_id} ready (${{ref}})`, data }})
      : {{ status: 'ready', package_id: '{pkg_id}', summary: `{pkg_id} ready (${{ref}})`, data }});
process.stdout.write(`${{JSON.stringify(out)}}\\n`);
'''


def scaffold_minimal_package(
    output_dir: Path,
    *,
    pkg_id: str,
    intent: str = "agent",
    runtime: str = "python",
    title_zh: str | None = None,
    title_en: str | None = None,
    summary_zh: str = "基于 OPL v2.3 开放基座构建的轻量标准包。",
    summary_en: str = "Lightweight standard package built on OPL v2.3 Open Base.",
    dependency_packages: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", pkg_id):
        raise ValueError(f"Invalid kebab-case package id: {pkg_id}")
    if intent not in {"agent", "app", "extension", "channel"}:
        raise ValueError(f"Unsupported intent: {intent}")
    if runtime not in {"python", "node"}:
        raise ValueError(f"Unsupported runtime: {runtime}")

    default_title = " ".join(part.capitalize() for part in pkg_id.split("-") if part)
    name_zh = title_zh or default_title
    name_en = title_en or default_title

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "assets" / "branding").mkdir(parents=True, exist_ok=True)
    (output_dir / "skills" / pkg_id).mkdir(parents=True, exist_ok=True)
    (output_dir / "runtime").mkdir(parents=True, exist_ok=True)
    (output_dir / "bin").mkdir(parents=True, exist_ok=True)
    (output_dir / "tests").mkdir(parents=True, exist_ok=True)

    icon_rel = f"assets/branding/{pkg_id}-icon.png"
    (output_dir / icon_rel).write_bytes(build_minimal_brand_png(pkg_id))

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
        (output_dir / "agent" / "stages").mkdir(parents=True, exist_ok=True)
        (output_dir / "agent" / "prompts").mkdir(parents=True, exist_ok=True)
        (output_dir / "eval").mkdir(parents=True, exist_ok=True)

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
            (output_dir / prompt_rel).write_text(
                f"# {title_s_en} (`{stage_id}`)\n\n{goal}\n\n"
                f"- Apply `skills/{pkg_id}/SKILL.md` and `./bin/{pkg_id}-helper`.\n"
                "- Preserve workspace root containment and avoid SHA-256 edit locks on user files.\n",
                encoding="utf-8",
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
        (output_dir / "agent" / "stages" / "manifest.json").write_text(
            json.dumps(stage_manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        pkg_manifest["provides"]["agent"] = {"stages_ref": "./agent/stages/manifest.json"}

        eval_suite = {
            "version": "opl-eval-suite.v1",
            "public_cases": [
                {
                    "case_id": "manifest-conformance",
                    "kind": "conformance",
                    "weight": 1.0,
                    "description": "Verify opl.package.v2 manifest, skills, icon, and stages_ref conformance.",
                },
                {
                    "case_id": "stage-graph-declared",
                    "kind": "stages_check",
                    "weight": 1.0,
                    "description": "Verify stages_ref declares carrier-agnostic producer/reviewer stages.",
                },
            ],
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
        (output_dir / "eval" / "suite.json").write_text(
            json.dumps(eval_suite, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    (output_dir / "opl-package.json").write_text(
        json.dumps(pkg_manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    skill_md = (
        f"---\nname: {pkg_id}\ndescription: {summary_zh}\n---\n\n"
        f"# {name_en}\n\n"
        f"Use `./bin/{pkg_id}-helper status` or `opld` contribution actions for deterministic checks. "
        "Reuse OPL Guest SDK helpers for workspace-contained IO and avoid local SHA-256 edit locks.\n"
    )
    (output_dir / "skills" / pkg_id / "SKILL.md").write_text(skill_md, encoding="utf-8")

    if runtime == "python":
        (output_dir / "runtime" / "helper.py").write_text(_python_guest_helper_source(pkg_id), encoding="utf-8")
        exec_line = 'exec python3 "${REPO_ROOT}/runtime/helper.py" "$@"\n'
    else:
        (output_dir / "runtime" / "helper.mjs").write_text(_node_guest_helper_source(pkg_id), encoding="utf-8")
        exec_line = 'exec node "${REPO_ROOT}/runtime/helper.mjs" "$@"\n'

    launcher_sh = (
        "#!/usr/bin/env sh\nset -eu\n"
        'SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"\n'
        'REPO_ROOT="$(CDPATH= cd -- "${SCRIPT_DIR}/.." && pwd)"\n'
        'export PATH="/opt/homebrew/bin:/usr/local/bin:${HOME}/.local/bin:${PATH:-/usr/bin:/bin}"\n'
        + exec_line
    )
    launcher_path = output_dir / "bin" / f"{pkg_id}-helper"
    launcher_path.write_text(launcher_sh, encoding="utf-8")
    launcher_path.chmod(launcher_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    (output_dir / "README.md").write_text(
        f"# {name_en} (`{pkg_id}`)\n\n{summary_en}\n\n## Validation\n\n```bash\nopl foundry validate .\nopl pack build .\n```\n",
        encoding="utf-8",
    )
    (output_dir / "AGENTS.md").write_text(
        f"# {name_en}\n\nOPL v2.3 Zero-Touch Open Base package (`{pkg_id}`). Reuse Guest SDK primitives and keep schemas open.\n",
        encoding="utf-8",
    )
    return {
        "ok": True,
        "package_id": pkg_id,
        "intent": intent,
        "runtime": runtime,
        "output_dir": str(output_dir),
    }


def diagnose_repo(repo_root: Path) -> dict[str, Any]:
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
        icon_path = repo_root / icon_rel.lstrip("./")
        if not icon_path.is_file():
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

    # 3. Check bare GUI-hostile node/python3 launchers in opl-package.json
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
        mp = repo_root / stages_ref.lstrip("./")
        if not mp.is_file():
            broken_refs.append({"source": "opl-package.json", "missing_ref": stages_ref})
        else:
            manifest_bytes = mp.stat().st_size
            try:
                sm = json.loads(mp.read_text(encoding="utf-8"))
                raw_stages = sm if isinstance(sm, list) else (sm.get("stages") or [])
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

    # 5. Scan key operational surfaces for broken refs
    key_surfaces: list[Path] = [pkg_file]
    for cand in [
        "agent/stages/manifest.json",
        "agent/manifest.json",
        "agent/primary_skill/SKILL.md",
        "agent/tools/domain_affordances.md",
        "contracts/runtime-program/current-program.json",
    ]:
        cp = repo_root / cand
        if cp.is_file():
            key_surfaces.append(cp)
    skills_dir = repo_root / "skills"
    if skills_dir.is_dir():
        for sp in skills_dir.rglob("SKILL.md"):
            key_surfaces.append(sp)

    for fp in key_surfaces:
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        rel_src = str(fp.relative_to(repo_root))
        for m in sorted(set(PATH_REF_RE.findall(txt))):
            if any(ch in m for ch in "*{}<>"):
                continue
            if not (repo_root / m).exists() and not (fp.parent / m).exists():
                broken_refs.append({"source": rel_src, "missing_ref": m})

    # 6. Scan runtime code for Anti-Pattern G tokens & duplicated framework wheels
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
    return {
        "ok": len(broken_refs) == 0 and len(anti_pattern_hits) == 0 and not has_error,
        "package_id": pkg_id,
        "repo": str(repo_root),
        "stage_manifest_bytes": manifest_bytes,
        "broken_ref_count": len(broken_refs),
        "broken_refs": broken_refs,
        "anti_pattern_g_hits": anti_pattern_hits,
        "forbidden_mirrors": forbidden_mirrors,
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OMA v2.3 Blueprint Scaffold & Evidence Diagnosis CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_sc = sub.add_parser("scaffold", help="Generate a v2.3 Zero-Touch Open Base OPL package")
    p_sc.add_argument("--id", required=True)
    p_sc.add_argument("--intent", default="agent", choices=["agent", "app", "extension", "channel"])
    p_sc.add_argument("--runtime", default="python", choices=["python", "node"])
    p_sc.add_argument("--output", "--target", dest="output", required=True, type=Path)
    p_sc.add_argument("--title-zh", default=None)
    p_sc.add_argument("--title-en", default=None)

    p_diag = sub.add_parser("diagnose-repo", help="Audit an OPL repository for v2.3 conformance and anti-patterns")
    p_diag.add_argument("--repo", required=True, type=Path)
    p_diag.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    if args.cmd == "scaffold":
        res = scaffold_minimal_package(
            args.output,
            pkg_id=args.id,
            intent=args.intent,
            runtime=args.runtime,
            title_zh=args.title_zh,
            title_en=args.title_en,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0
    res = diagnose_repo(args.repo.resolve())
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
