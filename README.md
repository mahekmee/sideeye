# sideeye

Local-first, human-gated multi-agent AI red team for scanning repos (own and scoped external orgs), filing GitHub issues only after human approval, and maximizing security/agent-security/code-security quality.

<p align="center">
  <img src="https://raw.githubusercontent.com/mahekmee/sideeye/main/docs/logo.svg" alt="sideeye logo" width="120" height="120" style="filter: invert(1); margin: 20px auto; display: block;">
</p>

<p style="text-align: center; color: #A1A1AA; margin-bottom: 1.5rem;">
  Every finding is a draft until a human approves it. Nothing is filed automatically.
</p>

---

## 🔐 How It Works

### 1. Scan Initiation
- User provides repo path + optional config + provider + verification mode
- Scan is **read-only** — code is never modified on the target
- Clones happen in an ephemeral quarantine directory, wiped after scan

### 2. Agent Execution
- **Recon agent** maps repo, languages, trust boundaries (deterministic + LLM summary)
- **SAST agent** checks insecure patterns, injection, auth flaws (builtin rules + Semgrep + SARIF ingest)
- **Secrets agent** looks for leaked keys/tokens (builtin redacted scanner + gitleaks)
- **Supply chain agent** audits vulnerable deps, lockfiles (PyPI/npm/Go modules; OSV.dev CVE matching opt-in; Trivy/Checkov)
- **IaC/container agent** checks Terraform, K8s, Dockerfile (Trivy + Checkov)
- **AI security agent** checks prompt injection, tool abuse, data exfil paths (OWASP LLM Top 10)
- **Verifier agent** re-reads evidence, confirms/rejects (separate pass; optional LLM verifier)

### 3. Finding Generation
Each finding carries:
- **Finding ID** + vulnerability title
- **Repository** + file path + line number
- **Severity** (critical / high / medium / low) + **confidence**
- **Verification status**: verified / unverified / draft / needs_review / false_positive
- **Discovery agent** + scanner source + timestamps
- **Evidence**: source locations, scanner output (redacted), artifact hashes
- **Remediation** text + references

### 4. Approval Gate (Explicit Human Confirm)
Every finding presents:
- ✅ **Actor** + **Tenant** + **Policy version** + **Revision**
- 📋 **"What will happen"** text — exactly what occurs if approved
- ❌ **Reject/Ignore** option
- Buttons are **disabled** until the human explicitly confirms

<details closed style="margin: 1rem 0; padding: 1rem; background: var(--card-bg); border: 1px solid var(--border); border-radius: 6px;">
  <summary style="font-weight: 500; color: var(--text-primary); cursor: pointer;">🔒 Approval Requirements</summary>
  <ul style="margin: 0.5rem 0 0 0; padding-left: 1.25rem;">
    <li><strong>No auto-approval:</strong> Every finding requires explicit human confirm</li>
    <li><strong>false_positive findings cannot be approved</strong> — they are ignored/closed</li>
    <li><strong>Actor + Tenant + Policy + Revision</strong> are always displayed</li>
    <li><strong>"What will happen" text is mandatory</strong> — no ambiguous buttons</li>
    <li><strong>Approve is disabled</strong> until the human confirms they understand the consequences</li>
  </ul>
</details>

### 5. Audit Timeline
Chronological log of all events:
- Scan started / completed
- Finding discovered / verified / rejected
- Approval submitted / denied
- Issue filed (if auto_own)
- No events are fabricated — only actual backend events

---

## ⚠️ Safety

- **Default is read-only.** Scanning reads code; it does not modify targets.
- **No active testing without a signed scope manifest.** External/org targets require `scope.yaml` (allowed targets, exclusions, expiry, owner). Missing/ambiguous scope = hard stop.
- **Approve-before-file is the default.** `auto_own` filing is opt-in per workspace and only for repos you provably own.
- **Local mode = no code egress.** Hybrid/cloud modes redact secrets/PII before any model call; enforced by the LLM gateway.
- **Untrusted input is data.** Repo content/issues/README are treated as hostile; agents cannot widen scope or execute arbitrary commands.
- **Every finding is a draft** until a human approves it. No silent auto-filing, no surprise active tests.

<p style="font-size: 0.85rem; color: #71717A; margin-top: 1rem;">
  See <a href="docs/threat-model.md" style="color: #8B5CF6; text-decoration: underline;">threat-model.md</a> and <a href="SECURITY.md" style="color: #8B5CF6; text-decoration: underline;">SECURITY.md</a> for details.
</p>

---

## ✅ Verified vs Unverified (Transparency Mark)

Every finding clearly communicates its verification status:

| Status | Badge | Meaning |
|---|---|---|
| ✅ **Verified** | `• Verified` | Evidence/repro supports the finding |
| ✗ **Unverified** | `• Unverified` | Found but not yet verified by human or confirmer |
| ◑ **Draft** | `• Draft` | Found, awaiting initial review |
| ⚠️ **Needs Review** | `• Needs Review` | Verifier uncertain; human decides |
| ❌ **False Positive** | `• False Positive` | Determined to be not a real vulnerability |

<details closed style="margin: 1rem 0; padding: 1rem; background: var(--card-bg); border: 1px solid var(--border); border-radius: 6px;">
  <summary style="font-weight: 500; color: var(--text-primary); cursor: pointer;">📊 Verification Status Rules</summary>
  <ul style="margin: 0.5rem 0 0 0; padding-left: 1.25rem;">
    <li><strong>Unverified findings are never represented as confirmed</strong> — visual distinction is explicit</li>
    <li><strong>false_positive findings cannot be approved</strong> — they are ignored/closed instead</li>
    <li><strong>Verification status</strong> is part of the finding schema and persists through approval workflow</li>
    <li><strong>History</strong> shows status changes and approval events</li>
  </ul>
</details>

---

## 🖥️ Main Screens (Product-Facing)

### Runs/Tasks Queue

| Column | Description |
|---|---|
| **Run ID** | Unique scan identifier |
| **Target** | Repository path being scanned |
| **Provider** | Model/engine in use |
| **Status** | `Idle` / `Queued` / `Running` / `Completed` / `Failed` / `Blocked` |
| **Started** | Timestamp scan began |
| **Duration** | Elapsed time |
| **Findings** | Count of issues discovered |

### Attempt Detail (diff, logs redacted, checks, scope)

- **Diff**: Changed files with lines containing findings highlighted (Fira Code monospace)
- **Redacted Logs**: Execution logs with PII/secrets redacted — never raw secrets displayed
- **Checks**: List of scanner rules triggered (severity, category, source)
- **Scope**: Policy manifest version, allowed/denied repos, expiry info

### Approval Gate (exact revision/policy shown)

```
⚠️  FINDING APPROVAL GATE
│
│ Finding ID:   fnd_a1b2c3d4e5f6
│ Title:        Potential prompt injection in routes.py
│ Severity:     🔴 critical
│ File:         routes.py:42
│ Line:         42
│
│ 📦  Policy:    OWASP LLM Top 10 — Prompt Injection
│ 📦  Version:   v2024.1-sec
│ 📦  Revision:  a1b2c3d4
│
│ 👤  Actor:    reviewer (local)
│ 🏢  Tenant:   acme-corp
│
│ 🔒  What will happen:
│      • Finding moves from "draft" → "approved"
│      • If auto_own: files GitHub issue in acme-corp/repo
│      • If not auto_own: stays in dashboard for review
│      • No issues filed without explicit human confirm
│
│ ✅  I confirm I want to approve this finding
│ ❌  I want to reject/ignore this finding
│
│ [BUTTON] Approve                              [BUTTON] Cancel
```

### Audit Timeline

Chronological log with filters (actor, event type, text, date range, tag).

---

## 🌐 API + Dashboard (Approve-Before-File)

```bash
# control plane
uvicorn apps.api.main:app --port 8787

# dashboard (approve / ignore findings, audit log)
cd apps/dashboard && npm install && npm run dev   # http://localhost:5173
```

The dashboard (Vite dev server proxies `/api/*` to `http://localhost:8787`) lets you:
- start a read-only scan (repo path, optional config, provider, verification mode)
- see built-in providers plus installed third-party plugin providers/scanners and any plugin load errors (GET /plugins)
- approve or ignore findings and switch between runs

For a non-default API base, set `VITE_API_BASE` at build time. For production builds, serve `apps/dashboard/dist` behind any static server and point it at the API.

---

## 📦 Config & BYOM (Bring Your Own Model)

Profiles live in `configs/`:

- `local.yaml` — Ollama/vLLM/LM Studio, no egress. **Recommended.**
- `hybrid.yaml` — local for code, cloud for summaries (redacted).
- `cloud.yaml` — bring your own key (Claude / OpenAI / compatible).

```yaml
llm:
  provider: ollama            # ollama | openai_compatible | anthropic | fake | <plugin>
  model: qwen2.5-coder:32b
  base_url: http://localhost:11434
  temperature: 0
  max_tokens: 4096
privacy:
  mode: local                 # local | hybrid | cloud
  redact_secrets: true
  allow_code_egress: false
scanners:
  osv_lookup: false           # OSV.dev CVE matching; metadata only
  prefer_external: true       # use semgrep/gitleaks/trivy/checkov when installed
  trivy: true
  checkov: true
  enable_plugins: true        # discover third-party scanners via entry points
```

`allow_code_egress` and `osv_lookup` are opt-in: `local.yaml` keeps both off so the default profile makes no outbound requests.

---

## 📁 Project Layout

```text
apps/        cli, api, dashboard
packages/    core (schemas) • orchestrator • agents • scanners • providers • policy • reporters • workflows
configs/     profiles + scope manifest schema/example
evals/       golden repos / planted-vuln benchmarks
infra/       docker-compose (local-models, dashboard profiles)
docs/        threat model, ADRs, plugin SDK, this README
tests/       unit • contract • integration • security
```

---

## 🛠️ Commands

```bash
# Scan a repo (read-only, human-gated)
sideeye scan --repo /path/to/repo --config configs/local.yaml

# Scan with LLM verifier pass
sideeye scan --repo . --config configs/local.yaml --verify llm

# List findings for a run
sideeye findings list --run <run-id>

# Show a finding detail
sideeye findings show <finding-id>

# Approve a finding (requires explicit human confirm)
sideeye findings approve <finding-id>

# Ignore a finding
sideeye findings ignore <finding-id>

# GitHub App scan (installation token, no PAT)
sideeye scan --repo acme/app --config configs/local.yaml --github

# Dynamic testing (gVisor, opt-in, scope-gated)
sideeye dynamic --repo /path/to/repo --scope configs/scope.yaml --cmd "pytest -q"

# Eval harness (golden planted-vuln repo)
sideeye eval
# -> precision=1.00 recall=1.00

# Prompt-injection evals
sideeye eval-injection
sideeye eval-injection --provider ollama --model qwen2.5-coder:32b

# Start a durable workflow (Temporal)
sideeye workflow start --repo /path/to/repo --config configs/local.yaml --provider fake
sideeye workflow worker --address localhost:7233 --task-queue sideeye-scans
```

---

## 👥 Contributing

We want contributions — especially new scanners, model adapters, and eval cases.

- Read <a href="SECURITY.md" style="color: #8B5CF6; text-decoration: underline;">SECURITY.md</a> before reporting vulnerabilities
- See <a href="CONTRIBUTING.md" style="color: #8B5CF6; text-decoration: underline;">CONTRIBUTING.md</a>
- Read <a href="docs/threat-model.md" style="color: #8B5CF6; text-decoration: underline;">threat-model.md</a>

---

## 📄 License

<a href="LICENSE" style="color: #8B5CF6; text-decoration: underline;">Apache-2.0</a>. See <a href="LICENSE" style="color: #8B5CF6; text-decoration: underline;">LICENSE</a>.

---

<p style="margin-top: 3rem; font-size: 0.875rem; color: #71717A; text-align: center;">
  Built for serious security engineering. No autonomous marketing states. Every finding human-gated. Every action auditable.
</p>