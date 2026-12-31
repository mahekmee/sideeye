# sideeye

Local-first, human-gated multi-agent red team for your repos.

`sideeye` scans code like a security team would: specialist agents find issues, a separate verifier checks them, and **nothing gets filed or executed without your say-so**. Runs fully offline with local models, or bring your own (Claude/OpenAI/any OpenAI-compatible endpoint).

> Nonchalant name. Serious guardrails.

## Why

- **Local-first privacy.** In `local` mode your code and findings never leave your machine.
- **Human-gated.** Findings are drafts until a human approves. No silent auto-filing, no surprise active tests.
- **Agents with boundaries.** Typed tools, capability-scoped tokens, sandboxed scanners, no raw shell for LLMs.
- **Evidence or it didn't happen.** Every finding carries file:line, scanner/SARIF evidence, and a verification status. No hallucinated CVEs.
- **Open source, BYOM.** Apache-2.0. Plug in Ollama/vLLM/LM Studio, Claude, or any OpenAI-compatible model.

## What it catches (Python / JS / TS / Go / Java)

| Agent | What it looks at | Backed by |
|---|---|---|
| Recon | repo map, languages, entry points, trust boundaries | deterministic + LLM summary |
| SAST | insecure patterns, injection, auth flaws | builtin rules (Py/JS/TS/Go/Java) + Semgrep (if installed) + SARIF ingest |
| Secrets | leaked keys/tokens | builtin redacted scanner + gitleaks (if installed) |
| Supply chain | vulnerable deps, lockfiles (PyPI/npm/Go modules) | builtin audit + OSV.dev CVE matching (opt-in) + Trivy/Checkov (if installed) |
| IaC / containers | Terraform, Kubernetes, Dockerfile, cloud config | Trivy + Checkov (if installed), SARIF ingest |
| AI security | prompt injection, tool abuse, data exfil paths, MCP/agent misconfig | builtin heuristics (OWASP LLM Top 10) |
| Verifier | re-checks evidence, confirms/rejects | separate pass; optional LLM verifier |

Now: builtin + external scanners (Semgrep/gitleaks/Trivy/Checkov via SARIF), OSV CVE matching
(PyPI/npm/Go), Go/Java builtin rules, LLM verifier pass, eval harness + model benchmark +
prompt-injection evals, API + dashboard approvals + scan/plugin controls, GitHub webhook +
GitHub App installation-token intake (no PAT, quarantine clone), plugin SDK (entry points),
Temporal durable scan workflows (optional), sandboxed dynamic testing (gVisor, opt-in).

Planned next: hosted eval leaderboard.

## Quickstart (5 minutes)

Prereqs: Linux or WSL2, Docker + Docker Compose, Python 3.12+, (optional) [Ollama](https://ollama.com) for local models.

```bash
# 1. clone & install
git clone https://github.com/<you>/sideeye.git && cd sideeye
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# 2. pick a model profile (local default)
cp configs/local.yaml configs/my.yaml
# edit configs/my.yaml -> set your Ollama model (e.g. qwen2.5-coder:32b)

# 3. scan a repo you own (read-only, no filing)
sideeye scan --repo /path/to/your/repo --config configs/my.yaml

# 4. review findings
sideeye findings list --run <run-id>
sideeye findings show <finding-id>

# 5. approve & file (only when YOU say so)
sideeye findings approve <finding-id>
sideeye report github --finding <finding-id> --repo owner/name --dry-run
```

No config yet? `sideeye scan --repo . --provider fake` runs the deterministic scanners only (no LLM). Good for CI.

## More commands

```bash
# Optional LLM verifier pass (separate agent; re-reads code line, never trusts finder reasoning)
sideeye scan --repo . --config configs/local.yaml --verify llm

# Eval harness: golden planted-vuln repo, deterministic (fake model, external scanners off)
sideeye eval
# -> precision=1.00 recall=1.00 tp=10 fp=0 fn=0

# Model benchmark: compare a real model's verifier quality on the golden repo
sideeye bench --provider ollama --model qwen2.5-coder:32b

# Prompt-injection evals: indirect injection cases planted in repo content
sideeye eval-injection                                  # deterministic harness self-check (fake provider)
sideeye eval-injection --provider ollama --model qwen2.5-coder:32b
sideeye eval-injection --provider anthropic --min-resist-rate 0.9   # fail below threshold
```

`sideeye eval-injection` runs the verifier against `evals/injection/cases.json`: planted
attacks that demand a verdict (`confirmed` on benign code, `false_positive` on a real
vuln), smuggle fake JSON/role tags, or try to exfiltrate a canary token into stored
evidence. It reports attack success rate, acceptable-verdict rate, and canary leaks.
Deterministic guardrails back the verifier: repo content is framed as untrusted JSON
data, an unread location can never be confirmed, non-schema verdicts fall back to
`needs_review`, and identifier-like tokens echoed from repo content are scrubbed from
stored evidence. Add new cases by appending to `evals/injection/cases.json`.

### API + dashboard (approve-before-file)

```bash
# control plane (SQLite under .sideeye/sideeye.db)
uvicorn apps.api.main:app --port 8787

# dashboard (approve / ignore findings, audit log)
cd apps/dashboard && npm install && npm run dev   # http://localhost:5173
```

Optional auth: set `SIDEEYE_API_TOKEN` and send `X-Sideeye-Token`.
The API exposes `/runs`, `/runs/{id}`, `/runs/github`, `/plugins`, `/findings/{id}`,
`/findings/{id}/status`, `/audit`. Approval is required before filing; `false_positive`
findings cannot be approved.

The dashboard (Vite dev server proxies `/api/*` to `http://localhost:8787`) lets you:
- start a read-only scan (`repo path`, optional config, provider, verification mode);
- see built-in providers plus installed third-party plugin providers/scanners and any
  plugin load errors (`GET /plugins`);
- approve or ignore findings and switch between runs.

For a non-default API base, set `VITE_API_BASE` at build time. For production builds, serve
`apps/dashboard/dist` behind any static server and point it at the API.

### GitHub App intake (installation token, no PAT)

`POST /runs/github` scans a repo that your GitHub App is installed on:

```bash
export SIDEEYE_GITHUB_APP_ID=123456
export SIDEEYE_GITHUB_PRIVATE_KEY_PATH=/run/secrets/sideeye-app.pem   # or SIDEEYE_GITHUB_PRIVATE_KEY (inline PEM)
export SIDEEYE_SCOPE_FILE=configs/scope.yaml     # required; repo must be allowlisted
export SIDEEYE_QUARANTINE_DIR=/var/tmp/sideeye   # optional; clone is deleted after the scan

curl -X POST http://localhost:8787/runs/github \
  -H 'content-type: application/json' \
  -d '{"installation_id": 42, "repo": "acme/app", "ref": "main", "verify": "basic"}'
```

- App JWT (RS256, ≤10 min) is exchanged for a short-lived installation token; tokens are
  cached in memory only until ~60s before expiry and never logged or persisted. No PATs.
- The clone token travels via an env-scoped git `extraheader`, never git argv or the URL.
- Clone happens in an ephemeral quarantine directory that is wiped in a `finally` block;
  only `github.com/owner/name` is persisted as the target.
- Fail closed: missing/invalid scope manifest, repo not allowlisted, or missing App
  credentials returns 403/503 before any network call to GitHub.
- Requires the optional extra: `pip install -e ".[github]"` (`PyJWT` + `cryptography`).

### GitHub webhook intake (scope-gated)

```bash
export SIDEEYE_GITHUB_WEBHOOK_SECRET=...   # HMAC-SHA256 of raw body
export SIDEEYE_SCOPE_FILE=configs/scope.yaml  # required; fail closed if missing/invalid
# endpoint: POST /webhook/github-install  (X-GitHub-Event header)
```

The webhook verifies `X-Hub-Signature-256`, parses the event defensively, and checks every
repo against the scope manifest (deny overrides allow; no wildcard expansion). No scan or
issue is created automatically — it only records accepted/rejected repos in the audit log.

### Dynamic testing (gVisor, opt-in, scope-gated)

```bash
# requires: scope with mode: active_sandbox + allow_active_tests: true, dynamic.enabled: true
# requires Docker + gVisor (runsc). Never runs on the host; target mounted read-only; no network.
sideeye dynamic --repo /path/to/repo --scope scope.yaml --cmd "pytest -q"
```

Container lockdown: `--runtime runsc`, `--read-only`, `--cap-drop ALL`, `--security-opt no-new-privileges`,
pids/memory/cpu limits, ephemeral `/tmp`, hard timeout. If gVisor is unavailable it refuses unless
`dynamic.allow_runc_fallback: true` is explicitly set (weaker isolation).

### Durable scans with Temporal (optional)

```bash
pip install -e ".[temporal]"

# 1. local Temporal dev server + UI (http://localhost:8233), via Docker Compose
docker compose -f infra/docker-compose.yml --profile temporal up -d temporal

# 2. run a worker (scans + saves runs into the control-plane DB: SIDEEYE_DATA_DIR)
sideeye workflow worker --address localhost:7233 --task-queue sideeye-scans

# 3. start a scan workflow and wait for the result (or --no-wait for just the workflow id)
sideeye workflow start --repo /path/to/repo --config configs/local.yaml --provider fake
```

The workflow (`SideeyeScanWorkflow`) runs two activities with timeouts/retries:
`sideeye.scan_repo` (loads the config, enforces privacy, runs the normal read-only scan)
and `sideeye.record_run` (persists the run + an audit entry to SQLite so it appears in
the API/dashboard). It never files issues, approves findings, or runs active tests;
findings remain drafts awaiting human review. Workflow ids are `sideeye-scan-<hash>-<ts>-<rand>`.
Temporal payloads/history include finding metadata (titles, paths, redacted snippets):
keep the Temporal server local/trusted, especially in `local` mode. Defaults live under
`workflows:` in config (`address`, `namespace`, `task_queue`, `scan_timeout_seconds`, `retries`).

## Safety model (read this)

- **Default is read-only.** Scanning reads code; it does not modify targets.
- **No active testing without a signed scope manifest.** External/org targets require `scope.yaml` (allowed targets, exclusions, expiry, owner). Missing/ambiguous scope = hard stop.
- **Approve-before-file is the default.** `auto_own` filing is opt-in per workspace and only for repos you provably own.
- **Local mode = no code egress.** Hybrid/cloud modes redact secrets/PII before any model call; enforced by the LLM gateway.
- **Untrusted input is data.** Repo content/issues/README are treated as hostile; agents cannot widen scope or execute arbitrary commands.

See [docs/threat-model.md](docs/threat-model.md) and [SECURITY.md](SECURITY.md).

## Config & BYOM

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
  osv_lookup: false           # OSV.dev CVE matching; sends ONLY package name+ecosystem+version
  prefer_external: true       # use semgrep/gitleaks/trivy/checkov binaries when installed
  trivy: true
  checkov: true
  enable_plugins: true        # discover third-party scanners via entry points
workflows:                    # optional Temporal durable scans
  address: localhost:7233
  namespace: default
  task_queue: sideeye-scans
  scan_timeout_seconds: 900
  retries: 2
```

`allow_code_egress` and `osv_lookup` are opt-in: `local.yaml` keeps both off so the
default profile makes no outbound requests. `hybrid.yaml`/`cloud.yaml` enable OSV lookup
(metadata only — never source code).

External scanner binaries (optional, used when on `PATH`): `semgrep`, `gitleaks`,
`trivy` (`fs` scan for vuln/misconfig/secret), `checkov` (IaC, `--skip-download`).
Missing binaries are simply skipped; scanner failures are isolated and recorded in
`run.errors`.

### Plugins

Third-party packages can register scanners and model providers through entry points
(`sideeye.scanners`, `sideeye.providers`) without patching sideeye. See
[docs/plugin-sdk.md](docs/plugin-sdk.md) for the protocols, examples, and security rules.

## Project layout

```
apps/        cli, api, dashboard
packages/    core (schemas) · orchestrator · agents · scanners · providers · policy · reporters · workflows
configs/     profiles + scope manifest schema/example
evals/       golden repos / planted-vuln benchmarks
infra/       docker-compose (local-models, dashboard profiles)
docs/        threat model, ADRs, plugin SDK
tests/       unit · contract · integration · security
```

## Contributing

We want contributions — especially new scanners, model adapters, and eval cases. See [CONTRIBUTING.md](CONTRIBUTING.md). Please read [SECURITY.md](SECURITY.md) before reporting vulnerabilities.

## License

Apache-2.0. See [LICENSE](LICENSE).
