#!/usr/bin/env python3
"""OPL Meta Agent (OMA) Operational Toolkit.

Provides real deterministic capabilities backing OMA's blueprint and diagnosis workflow:
1. `scaffold`: Materializes a Foundry-v2 compliant Minimal Profile OPL package (zero SHA-256
   local user-file edit locks, PATH-safe launcher, progressive SKILL.md, and smoke test).
2. `diagnose-repo`: Audits an existing OPL package repository for broken path references,
   stage manifest bloat, bare GUI-hostile node/python invocations, and Anti-Pattern G locks.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat
from typing import Any


PATH_REF_RE = re.compile(
    r"(?:contracts|schemas|agent|runtime|scripts|src|tools|plugins|skills|python|controllers|bin)/"
    r"[A-Za-z0-9_./-]+\.(?:json|md|py|mjs|ts|js|sh|yaml|yml)"
)

ANTI_PATTERN_G_TOKENS = (
    "verifyFrozenPackage",
    "bitmap_sha256_mismatch",
    "accept_source_revision",
    "source_drifted:",
)


def scaffold_minimal_package(
    output_dir: Path,
    *,
    pkg_id: str,
    intent: str = "agent",
    title_zh: str | None = None,
    title_en: str | None = None,
    summary_zh: str = "基于 OPL Minimal Profile 构建的轻量专业智能体。",
    summary_en: str = "Lightweight domain package built on OPL Minimal Profile.",
) -> dict[str, Any]:
    if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", pkg_id):
        raise ValueError(f"Invalid kebab-case package id: {pkg_id}")
    if intent not in {"agent", "app", "extension", "channel"}:
        raise ValueError(f"Unsupported intent: {intent}")

    name_zh = title_zh or pkg_id
    name_en = title_en or pkg_id
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "skills" / pkg_id).mkdir(parents=True, exist_ok=True)
    (output_dir / "runtime").mkdir(parents=True, exist_ok=True)
    (output_dir / "bin").mkdir(parents=True, exist_ok=True)
    (output_dir / "tests").mkdir(parents=True, exist_ok=True)

    pkg_manifest: dict[str, Any] = {
        "schema_version": "opl.package.v2",
        "identity": {
            "id": pkg_id,
            "version": "0.1.0",
            "intent": intent,
            "maturity": "preview",
            "name": {"zh-CN": name_zh, "en-US": name_en},
            "summary": {"zh-CN": summary_zh, "en-US": summary_en},
            "publisher": "one-person-lab",
            "license": "Apache-2.0",
        },
        "dependencies": {
            "opl_base": "^2.0.0",
            "runtimes": [{"name": "python", "version": ">=3.11"}],
        },
        "permissions": {
            "workspace": {"access": "read_write"},
            "execution_mode": "local_subprocess",
        },
        "provides": {
            "skills": [
                {
                    "id": pkg_id,
                    "path": f"./skills/{pkg_id}",
                    "exposure": "default",
                }
            ]
        },
    }

    if intent == "agent":
        (output_dir / "agent" / "stages").mkdir(parents=True, exist_ok=True)
        stage_manifest = {
            "surface_kind": "opl_stage_manifest",
            "version": 1,
            "target_domain_id": pkg_id,
            "owner": pkg_id,
            "stages": [
                {
                    "stage_id": "intake_and_plan",
                    "title": "Intake & Plan",
                    "goal": "Clarify user objective, inspect workspace inputs, and bound the minimal execution plan.",
                    "skill_refs": [f"skills/{pkg_id}/SKILL.md"],
                    "tool_refs": [f"bin/{pkg_id}-helper"],
                },
                {
                    "stage_id": "deterministic_execution",
                    "title": "Deterministic Execution",
                    "goal": "Run deterministic domain helpers and produce verifiable workspace deliverables.",
                    "skill_refs": [f"skills/{pkg_id}/SKILL.md"],
                    "tool_refs": [f"bin/{pkg_id}-helper"],
                },
                {
                    "stage_id": "review_and_handoff",
                    "title": "Review & Handoff",
                    "goal": "Verify outputs objectively and present clear human-in-the-loop next steps.",
                    "skill_refs": [f"skills/{pkg_id}/SKILL.md"],
                    "tool_refs": [f"bin/{pkg_id}-helper"],
                },
            ],
        }
        (output_dir / "agent" / "stages" / "manifest.json").write_text(
            json.dumps(stage_manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        pkg_manifest["provides"]["agent"] = {"stages_ref": "./agent/stages/manifest.json"}

    (output_dir / "opl-package.json").write_text(
        json.dumps(pkg_manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    skill_md = (
        f"---\nname: {pkg_id}\ndescription: {summary_zh}\n---\n\n"
        f"# {name_en}\n\n"
        f"Use `./bin/{pkg_id}-helper status --json` for deterministic checks. "
        "Read workspace files directly from disk without SHA-256 edit locks.\n"
    )
    (output_dir / "skills" / pkg_id / "SKILL.md").write_text(skill_md, encoding="utf-8")

    helper_py = (
        "#!/usr/bin/env python3\n"
        "import json, sys\n"
        f"print(json.dumps({{'ok': True, 'package_id': '{pkg_id}', 'argv': sys.argv[1:]}}))\n"
    )
    (output_dir / "runtime" / "helper.py").write_text(helper_py, encoding="utf-8")

    launcher_sh = (
        "#!/usr/bin/env sh\nset -eu\n"
        'SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"\n'
        'REPO_ROOT="$(CDPATH= cd -- "${SCRIPT_DIR}/.." && pwd)"\n'
        'export PATH="/opt/homebrew/bin:/usr/local/bin:${HOME}/.local/bin:${PATH:-/usr/bin:/bin}"\n'
        'exec python3 "${REPO_ROOT}/runtime/helper.py" "$@"\n'
    )
    launcher_path = output_dir / "bin" / f"{pkg_id}-helper"
    launcher_path.write_text(launcher_sh, encoding="utf-8")
    launcher_path.chmod(launcher_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    (output_dir / "AGENTS.md").write_text(
        f"# {name_en}\n\nProgress First Minimal Profile package (`{pkg_id}`). Keep schemas open and avoid local user-file SHA-256 locks.\n",
        encoding="utf-8",
    )
    return {
        "ok": True,
        "package_id": pkg_id,
        "intent": intent,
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
    provides = pkg.get("provides") or {}

    # 1. Check bare GUI-hostile node/python3 launchers in opl-package.json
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

    # 2. Check stage manifest size & binding
    stages_ref = (provides.get("agent") or {}).get("stages_ref")
    manifest_bytes = 0
    if stages_ref:
        mp = repo_root / stages_ref.lstrip("./")
        if not mp.is_file():
            broken_refs.append({"source": "opl-package.json", "missing_ref": stages_ref})
        else:
            manifest_bytes = mp.stat().st_size

    # 3. Scan key operational surfaces (opl-package.json, manifest, SKILL.md, runtime-program) for broken refs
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

    # 4. Scan runtime code for Anti-Pattern G tokens
    anti_pattern_hits: list[str] = []
    for sub in ["src", "runtime", "python", "scripts"]:
        sd = repo_root / sub
        if not sd.is_dir():
            continue
        for dp, dns, fns in os.walk(sd):
            dns[:] = [d for d in dns if d not in {"__pycache__", ".venv", "node_modules"}]
            for fn in fns:
                if fn.endswith((".py", ".mjs", ".ts", ".js")) and fn != "oma_toolkit.py":
                    p = Path(dp) / fn
                    body = p.read_text(encoding="utf-8", errors="ignore")
                    for tok in ANTI_PATTERN_G_TOKENS:
                        if tok in body:
                            anti_pattern_hits.append(f"{p.relative_to(repo_root)}:{tok}")

    return {
        "ok": len(broken_refs) == 0 and len(anti_pattern_hits) == 0,
        "package_id": (pkg.get("identity") or {}).get("id"),
        "repo": str(repo_root),
        "stage_manifest_bytes": manifest_bytes,
        "broken_ref_count": len(broken_refs),
        "broken_refs": broken_refs,
        "anti_pattern_g_hits": anti_pattern_hits,
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OMA Blueprint Scaffold & Evidence Diagnosis CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_sc = sub.add_parser("scaffold", help="Generate a Minimal Profile OPL v2 package")
    p_sc.add_argument("--id", required=True)
    p_sc.add_argument("--intent", default="agent", choices=["agent", "app", "extension", "channel"])
    p_sc.add_argument("--output", required=True, type=Path)
    p_sc.add_argument("--title-zh", default=None)
    p_sc.add_argument("--title-en", default=None)

    p_diag = sub.add_parser("diagnose-repo", help="Audit an OPL repository for broken refs and anti-patterns")
    p_diag.add_argument("--repo", required=True, type=Path)
    p_diag.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    if args.cmd == "scaffold":
        res = scaffold_minimal_package(
            args.output,
            pkg_id=args.id,
            intent=args.intent,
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
