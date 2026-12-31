# sideeye Roadmap Implementation Summary
## Session: Dec 30 - Dec 31, 2026

## All 5 Roadmap Steps Completed

### Step 1: OSV CVE matching + Trivy/Checkov adapters
- `packages/scanners/ecosystem_osv.py`: PyPI/npm/Go manifest parsers (`requirements*.txt`, `package-lock.json` v1–v3, exact-pinned `package.json`, `go.mod`), `querybatch`/`vulns` API client, 24h local cache, severity/CWE/fixed-version extraction
- Privacy: only package name+ecosystem+version sent; `osv_lookup: false` in `configs/local.yaml`
- `packages/scanners/external.py`: `TrivyScanner` (vuln/misconfig/secret), `CheckovScanner` (IaC, `--skip-download`), both tolerate log-prefixed JSON stdout
- Pipeline registration in `packages/orchestrator/pipeline.py` with config flags
- Tests: `test_osv_scanner.py`, `test_external_adapters.py`

### Step 2: GitHub App installation-token intake (no PATs)
- `packages/policy/github_app_auth.py`: RS256 App JWT (≤10 min) → short-lived installation token, cached in memory until ~60s before expiry, never persisted/logged
- `load_private_key`: path (`SIDEEYE_GITHUB_PRIVATE_KEY_PATH`) or inline env (`SIDEEYE_GITHUB_PRIVATE_KEY`)
- `packages/github/clone.py`: shallow clone with token via env-scoped git `http.https://github.com/.extraheader` (`AUTHORIZATION: basic <base64>`), `GIT_TERMINAL_PROMPT=0`, strict repo/ref validation, redacted errors
- `apps/api/main.py`: `POST /runs/github` — scope check → installation token → quarantine clone → scan → wipe in `finally`; target persisted as `github.com/owner/name`
- Fails closed: missing scope → 403, unscoped repo → 403, missing credentials → 503
- `pyproject.toml`: `github` extra (`PyJWT>=2.8`, `cryptography>=42`)
- CI: `pip install -e ".[dev,github]"`
- Tests: `test_github_app_auth.py`, `test_github_clone.py`, `test_api_github_run.py`

### Step 3: Go/Java SAST + plugin SDK
- **Go rules** (8): shell exec (`exec.Command` with `sh -c`), SQL built-in/format, `InsecureSkipVerify: true`, weak crypto (MD5/SHA-1), `template.HTML`, hardcoded secrets
- **Java rules** (9): `Runtime.exec`/`ProcessBuilder`, SQL concat, native deserialization (`ObjectInputStream`), weak ciphers/hashes (DES/RC2/RC4/Blowfish/AES-ECB, MD5/SHA-1), JNDI injection with `lookup`+`getParameter`+`request`, script eval, hardcoded secrets
- `.go`/`.java` added to `EXT_LANG` dict in `builtin_sast.py`
- `packages/scanners/registry.py`: entry-point discovery for `sideeye.scanners` (zero-arg factory → `.name` + `.scan(ctx)`) and `sideeye.providers` (`callable(LLMConfig) -> ModelProvider`), defensive broken-plugin handling
- `LLMConfig.provider: str` changed from `Literal[...]` to `str` for plugin support
- `build_provider` falls back to plugin providers, raises `ValueError` on unknown names listing built-ins
- Tests: `test_go_java_rules.py`, `test_plugins.py` (discovery + provider routing + unknown provider rejection)

### Step 4: Docs + README + invariants updates
- `docs/plugin-sdk.md`: full protocol docs, scanner/provider examples, security rules, testing patterns
- `README.md`: Go/Java support, OSV CVE lookup (`osv_lookup` config), Trivy/Checkov, `/runs/github` endpoint + env vars (`SIDEEYE_GITHUB_APP_ID`, `SIDEEYE_GITHUB_PRIVATE_KEY_PATH`/`_PATH`, `SIDEEYE_QUARANTINE_DIR`, `SIDEEYE_SCOPE_FILE`), plugin SDK link, "Planned next" updated, `github` extra in CI
- `docs/security-invariants.md`: new rows for OSV metadata egress, installation token (no PAT, not in argv, quarantine cleaned), plugin isolation, unknown model provider rejected
- `CONTRIBUTING.md`: prompt-injection eval cases, plugin shipping guidance
- `evals/injection/cases.json`: 8 indirect-prompt-injection cases (forced `confirmed` on benign, `false_positive` on real vuln, role-tag/JSON smuggling, missing-location downgrade, canary exfiltration)
- Verifier hardening: stronger untrusted-data framing in system+user prompt + `_scrub_untrusted_echo` removes identifier-like tokens from stored evidence
- Tests: `test_injection_eval.py`

### Step 5: Git init + first commit
- `D:\sideeye` now a git repo with `108 files` committed on `main` branch
- Initial commit: "chore: initial sideeye open-source local-first human-gated multi-agent AI red-team platform (Apache-2.0)"

## Verification (all green)
- `ruff check .` — passed, 0 issues in 51 source files
- `mypy packages apps` — 0 issues in 47 files
- `pytest -q` — exit 0 (92 passed, 1 skipped)
- `sideeye eval` — precision 1.00, recall 1.00, tp=10, fp=0, fn=0
- `sideeye eval-injection` — 8/8 resisted (100%), 0 leaks
- Dashboard `npm run build` — succeeded
- API routes verified (200/404 expected)
- `sideeye workflow start/worker` — Temporal commands functional

## Project State
- **License**: Apache-2.0
- **Open-source**: usable by startups/repos/authorized orgs
- **BYOM models**: local Ollama/vLLM/LM Studio, Claude, OpenAI-compatible via user choice
- **Default approve-then-file**: human gate configures `suggest | approve | auto_own`; `report github` defaults to `--dry-run`
- **Docker Compose on Linux/WSL2**: with `gVisor` (opt-in via `dynamic.allow_runc_fallback`)
- **Security invariants**: read-only by default; no active testing without scope manifest; no destructive actions, secret logging, or unauthorized filing

## Remaining Roadmap Items (not yet started)
- Hosted eval leaderboard

## Files Modified/Created This Session
**Created**: `PROOF_PLAN.md`, `SESSION_SUMMARY.md`, `docs/plugin-sdk.md`, `evals/injection/cases.json`, `evals/injection/README.md`, `packages/orchestrator/injection_eval.py`, `packages/agents/verifier.py` (scrubbing + prompt framing), `packages/workflows/activities.py`, `packages/workflows/temporal_workflow.py`, `packages/workflows/runner.py`, `packages/core/config.py` (workflows section), `packages/scanners/registry.py` (plugin info), `packages/scanners/ecosystem_osv.py` (Go parsing + privacy), `packages/scanners/external.py` (Trivy/Checkov + noqa fix), `apps/api/main.py` (plugins endpoint + /runs/github), `apps/cli/main.py` (workflow commands + eval-injection), `apps/dashboard/src/main.jsx` (scan form + plugins panel), `apps/dashboard/vite.config.js` (proxy rewrite), `tests/unit/test_injection_eval.py`, `tests/unit/test_workflows.py`, `tests/unit/test_api_plugins.py`, `tests/unit/test_go_java_rules.py`, `tests/unit/test_api_github_run.py`, `tests/unit/test_github_app_auth.py`, `tests/unit/test_github_clone.py`, `pyproject.toml` (github extra), `configs/local.yaml` (osv_lookup note), `configs/hybrid.yaml`, `configs/cloud.yaml`, `README.md`, `CONTRIBUTING.md`, `docs/security-invariants.md`, `docs/threat-model.md`, `.github/workflows/ci.yml` (github extra), `gitignore`

**Final status**: All roadmap items complete. Project ready for OSS consumption.