# OMA → OPL Serve `serve_manifest.v1` 与 Harness 衔接 SSOT

Owner: `oma` (`opl-meta-agent`)
Purpose: `serve_manifest_and_harness_ssot`
State: `active_ssot`（OMA 侧 Phase C.1 交付物 `contracts/serve-manifest.v1.schema.json`、`export-serve-manifest` 与单元测试已随 PR `#31` (`d8a884f`) 与 PR `#32` (`94aef80`) 合入 `main`；下游 `one-person-lab-cloud` Phase C.1 剩余接线与 Phase C.2 联动规划已分节显式区分）
Paired downstream spec: `one-person-lab-cloud:docs/product/serve-modular-service-docker-ssot.md`（契约 `opl.serve_manifest.v1` ↔ `opl.service_stack_profile.v1` 严格对齐）

本文档定义 `serve_manifest.v1` 的规范 Schema、从已通过 `opl foundry eval` 的 `opl.package.v2` 与 `contracts/action_catalog.json` 确定性推导各项服务参数的映射规则，以及 OMA → `OPL Serve` BuildKit（3+1 冻结输入）的一键衔接链路。

---

## 1. 现状、规划与权责边界

### 1.1 现状（已落地）与下一阶段衔接规划

- **OMA 本仓已落地（`main` 基线，PR `#31` `d8a884f` & PR `#32` `94aef80`）**：
  - 根清单 `opl-package.json` 采用 `opl.package.v2`；业务包可通过 `contracts/action_catalog.json` 声明 `execution_scope` 等动作契约（见 [architecture.md](./architecture.md#hosted-work-item-registration)）；
  - [contracts/serve-manifest.v1.schema.json](../contracts/serve-manifest.v1.schema.json)（`$id: "urn:opl:serve-manifest:v1"`，`schema_version: "opl.serve_manifest.v1"`）已合入 `main`，定义完整 JSON Schema 及下游投影 `stack_profile_projection`（`opl.service_stack_profile.v1`）；
  - [scripts/oma_toolkit.py](../scripts/oma_toolkit.py) 已实现 `scaffold`、`adopt-repo`、`diagnose-repo`、`verify-agent`、`record-lesson`、`summarize-lessons`，并已落地确定性导出命令 `export-serve-manifest`（默认输出目标包内 `contracts/serve_manifest.json`）；
  - [tests/serve-manifest.test.mjs](../tests/serve-manifest.test.mjs) 已落地并通过全量回归，覆盖 Schema 枚举一致性、4+1 模板确定性推导、医疗门控 `strict_phi` 与禁 `public_demo`、`tier_b_code_exec`、eval receipt 门禁与敏感内容/宿主机泄露 fail-closed 拦截；
  - 严格遵守 [invariants.md](./invariants.md) 第 1、2、3、4、7、13 条：未新增第二个公开 OMA action，不写入云端版本 ID、密钥或集群状态。
- **下一阶段跨仓衔接规划（下游 `one-person-lab-cloud` Phase C.1 剩余接线 → Phase C.2）**：
  - **Phase C.1 剩余 Cloud 接线（`one-person-lab-cloud`，OMA 契约已就绪）**：
    - 下游 `one-person-lab-cloud` 已落地 `docs/spec/service-stack-profile.v1.schema.json`、`services/build/internal/build/stack_profile.go`（`BuildInputDigestWithProfile` / `FixedDockerfileWithProfile` 单元测试通过）与 `runtime/serve-stack/` 基础模块；
    - 尚待完成的 Cloud 主链路接线：`packages/contracts/proto/internal.proto` 追加可选 `service_stack_profile` 与 digest 字段、`services/capability/catalog/build_input.go` & `services/build/internal/build/runner.go` 将 3+1 Profile 接入线上 `SnapshotDigest` 与 BuildKit、`services/serve/internal/delivery/{tke_adapter.go,access.go}` 挂载 `/var/lib/opl-serve/` 与 `/_owner_admin` 票据边界、`webui/cloud-agent/` 4+1 前端模板页面打包。
  - **Phase C.2 联动演进（OPL Console 发布向导 + TKE 旁挂 `opensandbox_fabric`）**：
    - `OPL Console` 积木式发布向导导入 OMA 导出的 `serve_manifest.json`（读取 `stack_profile_projection` 预填表单，支持选择 4+1 模板、鉴权模式、配额与 Tier A/B 隔离档位，Cloud 侧以自身 `publicjson.Marshal` 重新校验并冻结）；
    - TKE 同 Workspace Namespace 旁挂 `eklet` Super Node OpenSandbox Pod（`services/fabric/internal/fabric/` `opensandbox_fabric` 适配器，复用 `PodSecurityGroup` + `eNP` 隔离、idle TTL 自动回收与孤儿 Pod 清扫），并补齐 `research-studio` 完整模板；
    - 落地 Console 签发 `/_owner_admin` 一次性 SSO 票据及 Tier B 执行秒数精确计量归口（`services/serve/` → `services/workspace/` / `services/ledger/`）；
    - OMA 在 Phase C.1 剩余接线与 Phase C.2 中均保持“纯语义导出层”定位（Schema 已预留 `code_exec.adapter: "opensandbox_fabric"` 供 Console 切换），不持有任何云端版本指针、凭证、计量账本或集群运行时状态。

### 1.2 权责边界（严守 [invariants.md](./invariants.md)）

| 层 | 负责 | 严禁越权 |
| --- | --- | --- |
| **OMA（本仓）** | 定义 `opl.serve_manifest.v1` 语义契约；从 `opl.package.v2`、`contracts/action_catalog.json` 与 `opl foundry eval` 结果确定性推导模板、IO Schema、鉴权建议、`code_exec_required`、`medical_review_gate` 与 `stack_profile_projection`。 | 不新增公开 action（仅保留 `engineer-agent`）；不写入云端 `package_version_id` / `runtime_version_id` / `webui_version_id`、registry 凭证、模型密钥、宿主机路径或集群状态；不宣称 `foundry_eval_passed: true` 等价于临床审批或生产激活。 |
| **OPL Foundry / Carrier** | 执行 `opl foundry eval` 并产出可核验的评测摘要与不可变包摘要（`candidate_digest` / `package_digest`）。 | 不改写领域医学/安全门控判定。 |
| **OPL Cloud（`Capability` / `Build` / `Serve`）** | 绑定精确 `PackageVersionId + RuntimeVersionId + WebuiVersionId`，以自身 `publicjson.Marshal` 校验并冻结 `ServiceStackProfile` 进 `SnapshotDigest`，执行 `--network=none` BuildKit 单参数化构建并部署至单一 `Workspace` 槽位。 | 不信任上游预计算的原始空白敏感哈希；不将 `serve_manifest.json` 当作 Dockerfile 或构建脚本执行。 |

---

## 2. `serve_manifest.v1` JSON 契约规范

规范 Schema 路径：[contracts/serve-manifest.v1.schema.json](../contracts/serve-manifest.v1.schema.json)（已随 PR `#32` 落地）；默认导出产物路径：目标 Agent 包内 `contracts/serve_manifest.json`。

```json
{
  "schema_version": "opl.serve_manifest.v1",
  "package": {
    "id": "<kebab-case-package-id>",
    "version": "<semver>",
    "intent": "agent",
    "package_digest": "sha256:<64-hex>",
    "foundry_eval_ref": "<opaque-eval-run-or-digest-ref>",
    "foundry_eval_passed": true
  },
  "runtime": {
    "language": "python",
    "min_runtime_abi": "opl-runtime-abi/v1",
    "entrypoint_kind": "action_catalog"
  },
  "io_schema": {
    "primary_action_id": "<action-id>",
    "actions": [
      {
        "id": "<action-id>",
        "title_zh": "<动作中文名>",
        "title_en": "<Action Name>",
        "execution_scope": "workspace",
        "input_schema": { "type": "object" },
        "output_schema": { "type": "object" },
        "streaming": true,
        "long_running": false
      }
    ]
  },
  "ui": {
    "recommended_template": "medical-consult",
    "allowed_templates": ["medical-consult", "chat-copilot", "task-report"],
    "branding": {
      "title_zh": "<服务中文名称>",
      "title_en": "<Service Display Name>",
      "summary_zh": "<服务简介>",
      "summary_en": "<Service summary>",
      "icon_ref": "assets/branding/icon.png",
      "disclaimer_text_zh": "<免责声明（医疗模板必填）>",
      "disclaimer_text_en": "<Disclaimer (required for medical-consult)>"
    }
  },
  "auth_recommendation": {
    "recommended_mode": "invite_code",
    "allowed_modes": ["invite_code", "email_password", "external_oidc"],
    "default_quotas": {
      "max_requests_per_day": 50,
      "max_tokens_per_day": 100000,
      "max_storage_mb_per_user": 100,
      "max_concurrent_sessions_per_user": 2,
      "max_upload_mb": 20,
      "retention_days": 90
    }
  },
  "execution": {
    "code_exec_required": false,
    "recommended_adapter": "none",
    "network_egress_policy": "none",
    "max_exec_seconds": 30,
    "max_memory_mb": 512
  },
  "medical_review_gate": {
    "enabled": true,
    "disclaimer_required": true,
    "phi_redaction_level": "strict_phi",
    "review_states": [
      "draft",
      "needs_review",
      "accepted",
      "rejected",
      "unsafe",
      "unknown",
      "superseded"
    ],
    "require_human_signoff_before_release": true
  },
  "persistence": {
    "root_path": "/var/lib/opl-serve",
    "tenant_isolation": "directory_and_sqlite_wal",
    "required_subdirs": ["tenants", "migrations", "audit", "cache"],
    "backup_before_upgrade": true
  },
  "stack_profile_projection": {
    "schema_version": "opl.service_stack_profile.v1",
    "webui_template": "medical-consult",
    "isolation_tier": "tier_a_shared_process",
    "code_exec": {
      "adapter": "none",
      "network_egress": "none",
      "max_exec_seconds": 30,
      "max_memory_mb": 512
    },
    "auth": {
      "mode": "invite_code",
      "owner_admin_path": "/_owner_admin",
      "quotas": {
        "max_requests_per_day": 50,
        "max_tokens_per_day": 100000,
        "max_storage_mb_per_user": 100,
        "max_concurrent_sessions_per_user": 2,
        "max_upload_mb": 20,
        "retention_days": 90
      },
      "oidc": {
        "issuer_url": null,
        "client_id": null,
        "client_secret_ref": null
      }
    },
    "medical_review_gate": {
      "enabled": true,
      "disclaimer_required": true,
      "phi_redaction_level": "strict_phi",
      "review_states": [
        "draft",
        "needs_review",
        "accepted",
        "rejected",
        "unsafe",
        "unknown",
        "superseded"
      ],
      "require_human_signoff_before_release": true
    },
    "persistence": {
      "root_path": "/var/lib/opl-serve",
      "tenant_isolation": "directory_and_sqlite_wal",
      "required_subdirs": ["tenants", "migrations", "audit", "cache"],
      "backup_before_upgrade": true
    },
    "branding": {
      "title_zh": "<服务中文名称>",
      "title_en": "<Service Display Name>",
      "summary_zh": "<服务简介>",
      "summary_en": "<Service summary>",
      "disclaimer_text_zh": "<免责声明（医疗模板必填）>",
      "disclaimer_text_en": "<Disclaimer (required for medical-consult)>"
    },
    "source_manifest_ref": {
      "schema_version": "opl.serve_manifest.v1",
      "package_id": "<kebab-case-package-id>",
      "package_version": "<semver>",
      "package_digest": "sha256:<64-hex>",
      "foundry_eval_passed": true
    }
  }
}
```

### 字段严禁内容（导出器 fail-closed 检查）

导出器必须拒绝生成并报错退出（非零码），一旦检测到以下任一违规：
- `package.foundry_eval_passed != true`（除非用户显式传 `--allow-draft-preview`，此时产物标为 `foundry_eval_passed: false` 且 Cloud BuildKit 生产入库拒绝）；
- 任何字段值出现 API Key / Secret Token / 明文密码 / `client_secret`（仅允许 `client_secret_ref` Secret 名称）；
- 任何绝对宿主机路径、私网/回环 IP、集群 kubeconfig 或私人主机名；
- `medical_review_gate.enabled == true` 但 `phi_redaction_level != "strict_phi"` 或缺少 `disclaimer_text_zh`/`disclaimer_text_en`；
- `execution.code_exec_required == false` 却将 `recommended_adapter` 设成非 `"none"`，或 `code_exec_required == true` 却设为 `"none"`；
- `io_schema.actions` 为空（除非显式为 `headless-api` 且声明 health/invoke 入口）。

---

## 3. 自动推导规则（`opl.package.v2` + `action_catalog.json` → `serve_manifest.v1`）

导出链路采用**纯确定性规则优先级**（可被包作者在 `opl-package.json` 的可选声明或 CLI 覆盖参数显式收紧，但不得弱化医疗/安全门控）：

### 3.1 `medical_review_gate` 推导

命中以下任一信号即判定 `medical_review_gate.enabled = true`：
1. `opl-package.json` `identity.keywords` 或 `provides` 领域标签命中医疗/临床/患者/处方/检验等受控关键词（如 `medical`、`clinical`、`patient`、`phi`、`diagnosis`、`triage`、`hospital`、`ehr`）；
2. `action_catalog.json` 中任一动作声明 `data_class` 包含 `phi` / `clinical` 或 `requires_human_review: true`；
3. CLI 显式指定 `--medical-review-gate`。

启用后强制写入：
- `disclaimer_required: true`
- `phi_redaction_level: "strict_phi"`
- `review_states: ["draft", "needs_review", "accepted", "rejected", "unsafe", "unknown", "superseded"]`
- `require_human_signoff_before_release: true`
- 缺省免责声明若未由包作者提供，则填入标准非诊断科普/需人工复核占位声明并在输出中给出 `warning` 提示上线前由医学主体审核。

### 3.2 `code_exec_required` 与隔离档位推导

命中以下任一信号即判定 `execution.code_exec_required = true`：
1. `action_catalog.json` 中任一动作声明 `side_effects` / `capabilities` / `requires` 包含 `code_exec`、`python_sandbox`、`shell_exec`、`plotting`、`notebook` 或 `subprocess`；
2. `opl-package.json` `dependencies` 显式声明代码沙箱或动态执行依赖；
3. CLI 显式指定 `--code-exec`。

映射规则：
- `code_exec_required == false` → `isolation_tier: "tier_a_shared_process"`，`code_exec.adapter: "none"`；
- `code_exec_required == true` → `isolation_tier: "tier_b_code_exec"`，OMA 默认导出 `code_exec.adapter: "constrained_local"`（无网受限子进程，禁 DinD；Schema 已预留 `"opensandbox_fabric"`）；部署到支持 OpenSandbox 的 `tencent-tke-serverless` 集群时，开发者可在 OPL Console 向导 / Build 冻结前切换为 `"opensandbox_fabric"`（Phase C.2）。

### 3.3 默认 WebUI 模板推导（4+1 标准化目录）

严格按以下优先级确定 `ui.recommended_template`（枚举集合与 `one-person-lab-cloud` 100% 一致）：

| 优先级 | 命中条件 | `recommended_template` | 默认 `allowed_templates` |
| --- | --- | --- | --- |
| 1 | `medical_review_gate.enabled == true` | `medical-consult` | `["medical-consult", "chat-copilot", "task-report"]` |
| 2 | `opl-package.json` `identity.intent == "channel"` 或无交互式 UI/仅 API 动作（且无 `streaming` 会话） | `headless-api` | `["headless-api", "task-report"]` |
| 3 | `action_catalog.json` 存在多文件/表格输入 + 图表/数据制品输出或 `code_exec_required == true` 且非纯对话 | `research-studio` | `["research-studio", "task-report", "chat-copilot"]` |
| 4 | 存在 `long_running: true` 异步任务或结构化表单输入 + 单次报告/制品输出（无多轮 `streaming`） | `task-report` | `["task-report", "chat-copilot", "headless-api"]` |
| 5 | 默认回退（存在对话/流式交互动作或通用 Agent） | `chat-copilot` | `["chat-copilot", "task-report", "research-studio", "headless-api"]` |

> **安全护栏**：一旦 `medical_review_gate.enabled == true`，无论开发者后续如何切换模板，导出器和 Cloud 侧复验都要求保留 `disclaimer_required`、`strict_phi` 与人工复核状态机；不得通过切换为 `chat-copilot` 或 `headless-api` 静默绕过复核门控。

### 3.4 `auth_recommendation` 推导

- 若 `medical_review_gate.enabled == true` 或 `action_catalog.json` 含敏感/写操作：`recommended_mode: "invite_code"`，`allowed_modes: ["invite_code", "email_password", "external_oidc"]`（禁止默认推荐 `public_demo`）。
- 若 `code_exec_required == true`：`recommended_mode: "invite_code"`（若允许 `public_demo`，必须强制收紧 `max_requests_per_day <= 10`、`max_exec_seconds <= 15`）。
- 若为纯公开科普/演示且无敏感数据/无代码执行：`recommended_mode: "public_demo"`，`allowed_modes: ["public_demo", "invite_code", "email_password", "external_oidc"]`。

### 3.5 `io_schema` 推导

- 逐项读取目标包 `contracts/action_catalog.json`（若存在）中的 `actions`（兼容数组或 `{ "actions": [...] }`），提取：
  - `id`、`title_zh` / `title_en`
  - `execution_scope`（保留 `"work_item"` 或 `"workspace"`，与 [architecture.md](./architecture.md#hosted-work-item-registration) 保持一致）
  - `input_schema`、`output_schema`（缺省回退 `{ "type": "object" }`）
  - `streaming`（默认根据是否声明 SSE/对话流布尔推导）
  - `long_running`（默认根据是否声明异步任务/队列/轮询推导）
- 若目标包尚无 `action_catalog.json`，从 `opl-package.json` 的 `provides.agent` / `identity.home_shortcuts` 推导最小 `primary_action_id` 与默认 `{ "type": "object" }` IO 占位并在导出报告中标记 `warning: "action_catalog_missing_fallback"`。

---

## 4. OMA → OPL Serve BuildKit 一键衔接链路

```text
1. [OMA]   engineer-agent 设计与演进 → 生成 opl.package.v2 + contracts/action_catalog.json + eval/suite.json
2. [OMA]   python3 scripts/oma_toolkit.py verify-agent --repo <pkg_dir> --require-behavioral-cases
           (等价底层门禁: opl foundry eval <pkg_dir> 通过并产出 candidate_digest / eval ref)
3. [OMA]   python3 scripts/oma_toolkit.py export-serve-manifest --repo <pkg_dir> --eval-receipt <eval.json>
           (已落地，PR #32) → 产出 contracts/serve_manifest.json（含 stack_profile_projection）
           → 由 Package 构建校验（compute_package_digest 校验零符号链接、零密钥、零违禁文件）
4. [Cloud] 上传 Package ZIP → Capability 登记不可变 PackageVersionId
           选定批准的 RuntimeVersionId + 对应 4+1 WebuiVersionId
           载入 serve_manifest.json.stack_profile_projection（Phase C.2 Console 向导将导入预填，可收紧配额/鉴权/切换 opensandbox_fabric）
5. [Cloud] Build 按 3+1 输入计算 SnapshotDigest（publicjson.Marshal）
           单一参数化 FixedDockerfile (--network=none) 写入 /etc/opl-serve/stack-profile.json
           推送不可变 OCI digest → Serve 单槽交付至 Workspace（待 Phase C.1 剩余 Cloud 主链路接线合入）
6. [Cloud] 运行时挂载 /var/lib/opl-serve/（service.db + auth.db + tenants/<uid>/）
           开启 serve-auth-kit + /_owner_admin + Workspace Entitlement Gate
           （Phase C.2 联动 Console /_owner_admin 一次性 SSO 票据、TKE 旁挂 opensandbox_fabric 与执行秒数计量）
```

### 与既有 `oma_toolkit.py` 的实现对接（已落地）

已直接复用 [scripts/oma_toolkit.py](../scripts/oma_toolkit.py) 现有原语，未引入平行脚本仓库：
- `compute_package_digest(repo_root)`：直接复用，填充 `package.package_digest`；
- `_atomic_write_text(...)`：原子写入 `contracts/serve_manifest.json`；
- `diagnose_repo(...)`：导出前强制确认 `ok == True` 且无 broken refs / 未实现假 `ok: true`；
- `export-serve-manifest` 命令行参数（已实现）：
  - `--repo <dir>`（必填）
  - `--eval-receipt <file>`（推荐；未传时仅在 `--allow-draft-preview` 下导出草稿清单）
  - `--output <file>`（默认 `<repo>/contracts/serve_manifest.json`）
  - `--template <id>`（可选收紧/覆盖，禁止弱化 `medical_review_gate`）
  - `--auth` / `--auth-mode <mode>`（可选覆盖，若启用 `medical_review_gate` 则强制拦截 `public_demo`）
  - `--code-exec` / `--medical-review-gate`（可选显式开启）
  - `--allow-draft-preview`（仅本地联调，生产 BuildKit 拒绝 `foundry_eval_passed: false`）

---

## 5. 双仓契约一致性校验清单（已对齐基线与后续门禁）

OMA 侧 `tests/serve-manifest.test.mjs` 与 `one-person-lab-cloud` 侧 `docs/spec/service-stack-profile.v1.schema.json` / `services/build/internal/build/stack_profile.go` 已按本清单完成第一轮契约对齐；下游后续推进 Phase C.1 剩余主链路接线（`internal.proto`、`build_input.go`、`runner.go`、`tke_adapter.go`、`webui/cloud-agent`）与 Phase C.2（Console 向导、`opensandbox_fabric`、执行秒数计量、`/_owner_admin` 一次性 SSO 票据）时须持续满足下表全部约束：

| 契约项 | `opl-meta-agent`（本仓） | `one-person-lab-cloud` | 必须一致 |
| --- | --- | --- | --- |
| 上游清单版本 | `opl.serve_manifest.v1` | `source_manifest_ref.schema_version` | 逐字一致 |
| 下游 Profile 版本 | `stack_profile_projection.schema_version` | `opl.service_stack_profile.v1` | 逐字一致 |
| 4+1 WebUI 模板枚举 | `medical-consult` / `research-studio` / `chat-copilot` / `task-report` / `headless-api` | `webui_template` | 逐字一致 |
| 双档隔离枚举 | `tier_a_shared_process` / `tier_b_code_exec` | `isolation_tier` | 逐字一致 |
| CodeExec 适配器枚举 | `none` / `constrained_local` / `opensandbox_fabric` | `code_exec.adapter` | 逐字一致 |
| 鉴权模式枚举 | `public_demo` / `invite_code` / `email_password` / `external_oidc` | `auth.mode` | 逐字一致 |
| 管理面路径 | `/_owner_admin` | `auth.owner_admin_path` | 逐字一致 |
| 医学复核状态机 | `draft`, `needs_review`, `accepted`, `rejected`, `unsafe`, `unknown`, `superseded` | `medical_review_gate.review_states` | 逐字一致 |
| 持久化根路径 | `/var/lib/opl-serve`（含 `tenants`, `migrations`, `audit`, `cache`） | `persistence.root_path` | 逐字一致 |
| 零泄漏与零越权 | 导出阶段 fail-closed | Capability + Build 阶段二次 fail-closed | 双端独立守门 |
