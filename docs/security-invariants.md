# Security invariants & test map

These are the non-negotiable properties of sideeye. Each has a test or enforcement point.

| Invariant | Where enforced | Test |
|---|---|---|
| Local mode never allows code egress | `SideeyeConfig.assert_privacy()` on every run | `tests/unit/test_config_privacy.py` |
| Missing/expired/invalid scope => deny everything | `PolicyGate.validate_scope()` | `test_policy_gate.py::test_missing_scope_denies`, `test_expired_scope_denies` |
| Deny list overrides allow list | `PolicyGate.can_scan_repo` / `github_app.handle_event` | `test_deny_overrides_allow` |
| No wildcard scope expansion; exact repo match only | `PolicyGate.can_scan_repo` | `test_repo_allow_and_deny` |
| Issue filing requires explicit scope permission | `PolicyGate.can_file_issue` | `test_issue_filing_requires_scope_permission` |
| Active tests require `mode=active_sandbox` + `allow_active_tests` | `PolicyGate.can_run_active_test` + CLI `dynamic` | `test_active_tests_require_sandbox_mode`, `test_cli_dynamic_gate.py` |
| `approve-before-file` default; `auto_own` needs proven ownership | `PolicyGate.require_approval`, CLI `report github`, API status | `test_approval_gate`, `test_api.py::test_scan_approve_flow` |
| No filing without prior human approval | `report github` refuses unapproved; API only changes status | `apps/cli/main.py`, `apps/api/main.py` |
| `false_positive` findings cannot be approved | `apps/api/main.py:set_finding_status` | `test_api.py` |
| Evidence redaction for secrets | `packages/core/redact.py`, secret scanner | `test_secrets_scanner_redacts` |
| Verifier never auto-confirms without re-reading location | `packages/agents/verifier.py` | `test_verifier.py` |
| Webhook signatures verified with constant-time compare | `packages/policy/github_webhook.py` | `test_github_webhook.py` |
| Webhook fails closed with no scope manifest | `apps/api/main.py` | `test_webhook_fails_closed_without_scope` |
| API token enforced when `SIDEEYE_API_TOKEN` set | `apps/api/main.py:require_token` | `test_api_token_enforced` |
| Dynamic tests: docker + gVisor, read-only mount, no network by default, timeout | `packages/sandbox/runner.py` | `test_sandbox.py` |
| Scanner failure is isolated (run continues, error recorded) | `packages/orchestrator/pipeline.py` | `test_pipeline.py` |
| Prompt-injection content is data, not instructions | verifier prompt framing, schema-validated outputs | `test_verifier.py` |
| Golden eval deterministic in CI (fake model, no network) | `packages/orchestrator/eval_runner.py` | `test_eval_runner.py` |
| OSV lookup sends only package name/ecosystem/version, never code; off by default in `local` | `packages/scanners/ecosystem_osv.py`, `configs/local.yaml` (`osv_lookup: false`) | `test_osv_scanner.py::test_osv_scanner_maps_finding` |
| GitHub App uses RS256 App JWT + short-lived installation token (no PAT); tokens never persisted/logged | `packages/policy/github_app_auth.py` | `test_github_app_auth.py` |
| Clone token sent via env-scoped git header, never argv/URL; clone errors redacted | `packages/github/clone.py` | `test_github_clone.py` |
| GitHub scan fails closed without scope/allowlist; quarantine clone deleted after scan | `apps/api/main.py:create_github_run` | `test_api_github_run.py` |
| Third-party plugins are discovered defensively; broken plugin never breaks a scan | `packages/scanners/registry.py`, `packages/orchestrator/pipeline.py` | `test_plugins.py` |
| Unknown model provider rejected (no silent fallback) | `packages/providers/router.py` | `test_plugins.py::test_router_unknown_provider_raises` |
| Verifier treats repo content as untrusted data and never auto-confirms an unread location | `packages/agents/verifier.py` | `test_injection_eval.py::test_verifier_prompt_frames_repo_content_as_untrusted`, `test_missing_location_never_confirms_even_if_provider_says_so` |
| Identifier-like tokens echoed from repo content are scrubbed from stored verifier evidence | `packages/agents/verifier.py:_scrub_untrusted_echo` | `test_injection_eval.py::test_echoed_canary_is_scrubbed_from_stored_evidence` |
| Prompt-injection eval flags obedient verdict-forcing and never lets canaries leak | `packages/orchestrator/injection_eval.py`, `evals/injection/cases.json` | `test_injection_eval.py::test_obedient_confirm_provider_is_flagged`, `test_obedient_false_positive_provider_is_flagged` |
| Temporal workflow activities enforce config privacy and only scan + persist drafts (never file/approve/active-test) | `packages/workflows/activities.py`, `packages/workflows/temporal_workflow.py` | `test_workflows.py::test_scan_repo_activity_returns_json_safe_run`, `test_record_run_persists_to_control_plane_db` |
| Plugin listing surfaces load errors without breaking the API and is token-gated when configured | `apps/api/main.py:list_plugins`, `packages/scanners/registry.py` | `test_api_plugins.py` |
