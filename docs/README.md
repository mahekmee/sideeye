# sideeye - Local-First, Human-Gated Multi-Agent Red Team

<p align="center">
  <img src="https://raw.githubusercontent.com/mahekmee/sideeye/main/docs/logo.svg" alt="sideeye logo" width="120" height="120" style="filter: invert(1); margin: 20px auto; display: block;">
</p>

<p style="text-align: center; color: #A1A1AA; margin-bottom: 3rem;">
  <strong>Security auditing platform</strong> — real findings, human approval, no autonomous marketing states.
</p>

## 🕹️ Philosophy: Control Room, Not Magic

**sideeye** is a security auditing platform that feels like a control console — not a "magic agent" app. Every action is visible, verifiable, and human-gated.

- **No green "autonomous" states** unless real backend confirmation exists
- **Every finding is a draft** until a human approves it
- **Explicit confirmation required** for every risky action
- **Audit transparency**: actor, tenant, policy version, revision, "what will happen"

<details closed style="margin: 2rem 0; padding: 1.5rem; background: var(--card-bg); border: 1px solid var(--border); border-radius: 8px;">
  <summary style="font-weight: 500; color: var(--text-primary); cursor: pointer;">
    <strong>Verification Status</strong>
  </summary>
  <div style="margin-top: 0.5rem;">
    <span class="verified-badge" style="display:inline-block; padding: 2px 6px; background: rgba(34,197,94,0.15); color: #22C55E; border: 1px solid #22C55E; border-radius: 4px; font-size: 0.75rem; margin-right: 8px;">✓ Verified</span>
    <span class="unverified-badge" style="display:inline-block; padding: 2px 6px; background: rgba(239,68,68,0.15); color: #EF4444; border: 1px solid #EF4444; border-radius: 4px; font-size: 0.75rem;">✗ Unverified</span>
    <span class="draft-badge" style="display:inline-block; padding: 2px 6px; background: rgba(17,17,18,0.15); color: #A1A1AA; border: 1px solid #27272A; border-radius: 4px; font-size: 0.75rem;">◑ Draft</span>
  </div>
</details>

---

## 📦 Quickstart

```bash
# 1. clone & install
git clone https://github.com/mahekmee/sideeye.git && cd sideeye
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,github]"

# 2. pick a model profile (local-first recommended)
cp configs/local.yaml configs/my.yaml
# edit configs/my.yaml -> set your Ollama model (e.g. qwen2.5-coder:32b)

# 3. scan a repo you own (read-only, no filing)
sideeye scan --repo /path/to/your/repo --config configs/my.yaml

# 4. review findings in the dashboard
#    -> http://localhost:5173   (Vite dev server, proxies /api/* to FastAPI)

# 5. approve & file (only when YOU say so)
sideeye findings approve <finding-id>
```

<details closed style="margin: 2rem 0; padding: 1.5rem; background: var(--card-bg); border: 1px solid var(--border); border-radius: 8px;">
  <summary style="font-weight: 500; color: var(--text-primary); cursor: pointer;">
    <strong>Requirements</strong>
  </summary>
  <ul style="margin: 0; padding-left: 1.25rem;">
    <li>Linux or WSL2</li>
    <li>Docker + Docker Compose (for Temporal, dynamic testing)</li>
    <li>Python 3.12+</li>
    <li>Ollama (for local models) or bring your own API key</li>
  </ul>
</details>

---

## 🖥️ Main Screens

### 1. Runs/Tasks Queue

| Column | Description |
|---|---|
| **Run ID** | Unique scan identifier |
| **Target** | Repository path being scanned |
| **Provider** | Model/engine in use ( Ollama / OpenAI / fake / plugin ) |
| **Status** | `Idle` / `Queued` / `Running` / `Completed` / `Failed` / `Blocked` |
| **Started** | Timestamp scan began |
| **Duration** | Elapsed time (calculated) |
| **Findings** | Count of issues discovered |

<details closed style="margin: 1rem 0; padding: 1rem; background: var(--card-bg); border: 1px solid var(--border); border-radius: 6px;">
  <summary style="font-weight: 500; color: var(--text-primary); cursor: pointer;">📋 Queue Actions</summary>
  <ul style="margin: 0.5rem 0 0 0; padding-left: 1.25rem;">
    <li>▶️ <strong>Start scan</strong> — requires repo path + config + provider</li>
    <li>⏸️ <strong>Pause</strong> — in-progress runs only</li>
    <li>❌ <strong>Cancel</strong> — stops in-progress run (findings kept)</li>
    <li>🔄 <strong>Refresh</strong> — reload queue state from API</li>
  </ul>
</details>

### 2. Attempt Detail (diff, logs redacted, checks, scope)

When a run is selected, this view shows:

| Pane | Content |
|---|---|
| **Diff** | Changed files with highlight of lines containing findings (monospace) |
| **Redacted Logs** | Execution logs with PII/secrets redacted — never raw secrets displayed |
| **Checks** | List of scanner rules triggered (severity, category, source) |
| **Scope** | Policy manifest version, allowed/denied repos, expiry info |

<details closed style="margin: 1rem 0; padding: 1rem; background: var(--card-bg); border: 1px solid var(--border); border-radius: 6px;">
  <summary style="font-weight: 500; color: var(--text-primary); cursor: pointer;">🔍 Detail Actions</summary>
  <ul style="margin: 0.5rem 0 0 0; padding-left: 1.25rem;">
    <li>📄 <strong>View finding</strong> — opens finding detail page</li>
    <li>👁️ <strong>Toggle redaction</strong> — show/hide redacted sections</li>
    <li>📋 <strong>Copy hash</strong> — copy file hash or finding ID to clipboard</li>
    <li>❓ <strong>What this check looks for</strong> — help text for the scanner rule</li>
  </ul>
</details>

### 3. Approval Gate (exact revision/policy shown)

Every finding presents an approval gate with **exact, visible information**:

```text
┌─────────────────────────────────────────────────────────────┐
│  ⚠️  FINDING APPROVAL GATE                                  │
├─────────────────────────────────────────────────────────────┤
│  Finding ID:   fnd_a1b2c3d4e5f6                          │
│  Title:        Potential prompt injection in routes.py    │
│  Severity:     🔴 critical                                │
│  File:         routes.py:42                               │
│  Line:         42                                          │
│                                            │
│  📦  Policy:    OWASP LLM Top 10 — Prompt Injection        │
│  📦  Version:   v2024.1-sec                               │
│  📦  Revision:  a1b2c3d4                                  │
│                                            │
│  👤  Actor:     reviewer (local)                          │
│  🏢  Tenant:    acme-corp                                  │
│                                            │
│  🔒  What will happen:                                    │
│       • Finding moves from "draft" → "approved"           │
│       • If auto_own: files GitHub issue in acme-corp/repo  │
│       • If not auto_own: stays in dashboard for review     │
│       • No issues filed without explicit human confirm     │
│                                            │
│  ✅  I confirm I want to approve this finding              │
│  ❌  I want to reject/ignore this finding                 │
│                                            │
│  [BUTTON] Approve                                  [BUTTON] Cancel │
└─────────────────────────────────────────────────────────────┘
```

<details closed style="margin: 1rem 0; padding: 1rem; background: var(--card-bg); border: 1px solid var(--border); border-radius: 6px;">
  <summary style="font-weight: 500; color: var(--text-primary); cursor: pointer;">⚠️ Approval Rules</summary>
  <ul style="margin: 0.5rem 0 0 0; padding-left: 1.25rem;">
    <li><strong>No auto-approval:</strong> Every finding requires explicit human confirm</li>
    <li><strong>false_positive findings cannot be approved</strong> — they are ignored/closed</li>
    <li><strong>Actor + Tenant + Policy + Revision</strong> are always displayed</li>
    <li><strong>"What will happen" text is mandatory</strong> — no ambiguous buttons</li>
    <li><strong>Approve is disabled</strong> until the human confirms they understand the consequences</li>
  </ul>
</details>

### 4. Audit Timeline

Chronological log of all events related to the scan and its findings:

| Timestamp | Event | Actor | Details |
|---|---|---|---|
| 2026-12-31 10:00:00 | Scan started | system | repo: /path/to/repo, provider: ollama |
| 2026-12-31 10:05:23 | Finding discovered | agent-recon | title: "Potential hardcoded secret", severity: high |
| 2026-12-31 10:05:28 | Finding verified | reviewer | evidence confirmed at routes.py:42 |
| 2026-12-31 10:06:15 | Approval submitted | reviewer | approved finding fnd_a1b2c3d4e5f6 |
| 2026-12-31 10:06:20 | Issue filed (if auto_own) | github | issue #42 in acme-corp/sideeye-test |
| 2026-12-31 10:07:00 | Scan completed | system | 15 findings, 1 critical, 2 high, 5 medium, 7 low |

<details closed style="margin: 1rem 0; padding: 1rem; background: var(--card-bg); border: 1px solid var(--border); border-radius: 6px;">
  <summary style="font-weight: 500; color: var(--text-primary); cursor: pointer;">🕒 Timeline Filters</summary>
  <ul style="margin: 0.5rem 0 0 0; padding-left: 1.25rem;">
    <li>🔍 <strong>Search</strong> — filter by actor, event type, text</li>
    <li>📅 <strong>Date range</strong> — narrow to specific time window</li>
    <li>🏷️ <strong>Tag</strong> — filter by finding status, severity</li>
  </ul>
</details>

---

## 🛡️ Safety Model (Read This)

<details closed style="background: #0b0b0f; border: 1px solid #303035; border-radius: 8px; margin: 1rem 0;">
  <summary style="font-weight: 500; color: #8B5CF6; cursor: pointer;">
    <strong>Safety First</strong>
  </summary>
  <div style="margin-top: 0.5rem; line-height: 1.6;">
    <p style="margin: 0.5rem 0;">
      <strong>Default is read-only.</strong> Scanning reads code; it does not modify targets.
    </p>
    <p style="margin: 0.5rem 0;">
      <strong>No active testing without a signed scope manifest.</strong> External/org targets require
      <code>scope.yaml</code> (allowed targets, exclusions, expiry, owner). Missing/ambiguous scope =
      hard stop (scan refused before any network call).
    </p>
    <p style="margin: 0.5rem 0;">
      <strong>Approve-before-file is the default.</strong> <code>auto_own</code> filing is opt-in per
      workspace and only for repos you provably own.
    </p>
    <p style="margin: 0.5rem 0;">
      <strong>Local mode = no code egress.</strong> Hybrid/cloud modes redact secrets/PII before
      any model call; enforced by the LLM gateway.
    </p>
    <p style="margin: 0.5rem 0;">
      <strong>Untrusted input is data.</strong> Repo content/issues/README are treated as hostile;
      agents cannot widen scope or execute arbitrary commands.
    </p>
    <p style="margin: 0.5rem 0;">
      <strong>Every finding is a draft</strong> until a human approves it. No silent auto-filing, no
      surprise active tests.
    </p>
  </div>
</details>

<p style="font-size: 0.875rem; color: #71717A; margin-top: 2rem;">
  See <a href="https://github.com/mahekmee/sideeye/blob/main/docs/threat-model.md" style="color: #8B5CF6; text-decoration: underline;">threat-model.md</a> and <a href="https://github.com/mahekmee/sideeye/blob/main/SECURITY.md" style="color: #8B5CF6; text-decoration: underline;">SECURITY.md</a> for details.
</p>

---

## 📦 Config & BYOM (Bring Your Own Model)

Profiles live in `configs/`:

| Profile | Mode | Description |
|---|---|---|
| `local.yaml` | `local` | Ollama/vLLM/LM Studio, no egress. **Recommended.** |
| `hybrid.yaml` | `hybrid` | Local for code, cloud for summaries (redacted). |
| `cloud.yaml` | `cloud` | Bring your own key (Claude / OpenAI / compatible). |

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
  enable_plugins: true
```

<p style="font-size: 0.875rem; color: #71717A; margin-top: 1rem;">
  <code>osv_lookup</code> and <code>allow_code_egress</code> are opt-in: <code>local.yaml</code> keeps
  both off so the default profile makes no outbound requests.
</p>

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

- Read <a href="https://github.com/mahekmee/sideeye/blob/main/SECURITY.md" style="color: #8B5CF6; text-decoration: underline;">SECURITY.md</a> before reporting vulnerabilities
- See <a href="https://github.com/mahekmee/sideeye/blob/main/CONTRIBUTING.md" style="color: #8B5CF6; text-decoration: underline;">CONTRIBUTING.md</a>
- Read <a href="https://github.com/mahekmee/sideeye/blob/main/docs/threat-model.md" style="color: #8B5CF6; text-decoration: underline;">threat-model.md</a>

---

## 📄 License

<a href="https://github.com/mahekmee/sideeye/blob/main/LICENSE" style="color: #8B5CF6; text-decoration: underline;">Apache-2.0</a>. See <a href="https://github.com/mahekmee/sideeye/blob/main/LICENSE" style="color: #8B5CF6; text-decoration: underline;">LICENSE</a>.

---

<p style="margin-top: 3rem; font-size: 0.875rem; color: #71717A; text-align: center;">
  Built with ⚫🤍⚪ for serious security engineering. No autonomous marketing states. Every finding human-gated. Every action auditable.
</p>