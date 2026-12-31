# sideeye Threat Model (v0)

## Assets
- Source code under scan (may be proprietary)
- Findings/evidence (may contain vuln details)
- Tokens/keys (GitHub, model providers)
- Scope manifests and audit logs

## Trust boundaries
1. **Untrusted repo content** (code/comments/README/issues) -> scanner/agent input. Treated as data, never instructions.
2. **LLM boundary** -> prompts may contain code; local mode forbids egress. Gateway redacts secrets/PII.
3. **Tool boundary** -> scanners run as subprocess/container with allowlisted args; no raw shell from LLM.
4. **Filing boundary** -> GitHub issue/PR creation requires human approval and valid scope/policy.

## Main threats & mitigations

| Threat | Impact | Mitigation |
|---|---|---|
| Prompt injection in repo makes agent widen scope / exfil secrets | Critical | Untrusted-data framing, schema-validated tool calls, no raw shell, egress deny by default, redaction, verifier separate from finder |
| Hallucinated finding filed as real | High | Evidence required (file:line/snippet), verifier pass, human approval default |
| Secret leakage to cloud model/logs | High | local mode hard-blocks egress; redaction; keys only in gateway env; never log prompts |
| Malicious dependency/scanner image | High | pinned versions/digests, SBOM, CI scanning, minimal permissions |
| SSRF / scanning unintended targets | High | scope manifest required for non-owned targets, no wildcard expansion, deny overrides allow, no arbitrary URL/IP in MVP |
| Destructive action on target | High | read-only default; no PR/issue/delete without approval; active tests sandbox-only |
| Runaway cost/loop | Medium | max findings, timeouts, token budgets (gateway), kill switch |

## Non-goals (MVP)
- No autonomous exploitation
- No scanning arbitrary internet hosts
- No auto-filing to third-party repos
- No credential spraying / DoS / social engineering

## Security invariants (must hold)
- Local mode => no code egress.
- Missing/invalid scope => deny.
- No approval => no external filing.
- Evidence missing => finding cannot be auto-confirmed.
- Scanner/tool failure => isolated; run records error.
