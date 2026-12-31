# Governance

sideeye is an open-source, security-first project. Trust is earned by safe defaults.

## Roles

- **Maintainers:** merge access, release authority, security triage. Responsible for upholding guardrails.
- **Reviewers:** regular contributors trusted to review specific areas (scanners, providers, policy, docs).
- **Contributors:** anyone submitting issues/PRs.

## Decisions

- Normal changes: lazy consensus in PRs; one maintainer approval + green CI.
- Security-sensitive changes (scope/policy/sandbox/auth/filing): two maintainer approvals and a threat-model note.
- Breaking schema/contract changes: RFC issue, version bump, migration note.

## Releases

- Semantic versioning for CLI/config; schema versions for `Finding`/`ScopeManifest`.
- Releases are tagged, signed (cosign), and include SBOM + changelog.
- Dependencies pinned; automated updates via Dependabot/Renovate.

## Security

Maintainers handle private vulnerability reports per [SECURITY.md](SECURITY.md). A fix may be embargoed until a patched release is available.

## Becoming a maintainer

Consistent, high-quality contributions; sound security judgment; reviewed by existing maintainers.
