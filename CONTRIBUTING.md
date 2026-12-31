# Contributing to sideeye

Thanks for helping make sideeye useful and safe.

## Ground rules

- **Security first.** No feature that weakens default guardrails (approve-before-file, scope gate, sandboxing, redaction) will be accepted without an explicit design review.
- **Evidence over claims.** Scanners/agents must emit structured findings with evidence. No "looks vulnerable" without location + signal.
- **Small, reviewable PRs.** One concern per PR.

## Dev setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
ruff check .
mypy
```

## What to contribute

High-value areas:
- new scanner adapters (or builtin rules for more languages) implementing `packages.scanners.base`
- model provider adapters implementing `packages.providers.base`
- golden eval cases (`evals/golden/`) — planted vulns + expected findings
- prompt-injection eval cases (`evals/injection/cases.json`) — indirect attacks planted in repo content
- false-positive reductions (include a regression test)
- docs and threat-model improvements

You can ship scanners and providers either in-tree or as a separate plugin package.
Plugins register through Python entry points and need no changes to sideeye; see
[docs/plugin-sdk.md](docs/plugin-sdk.md).

## Adding a scanner

1. Implement `Scanner` (`name` + `scan(ctx) -> list[Finding]`) in `packages/scanners/`
   or in your plugin package.
2. Emit `Finding` objects (see `packages/core/schemas.py`) with file:line and evidence.
   Keep `category`/`cwe`/`source` stable; redact snippets with `packages/core/redact.py`.
3. Map severity/confidence conservatively; prefer `needs_review` over false certainty.
4. No repo code execution, no writes to the scanned repo, no shell with untrusted input.
5. Add unit tests and, if possible, a golden fixture. For shell-out adapters, pin
   tool/container versions by digest.

## Adding a model provider

1. Implement `ModelProvider` (`name` + `complete(prompt, system=..., json_mode=...)`)
   in `packages/providers/` or as a `sideeye.providers` entry point.
2. Never log prompts/responses containing unredacted code/secrets.
3. Support `temperature=0` and structured JSON output.
4. Add contract tests using the fake provider/mock HTTP transport (CI must not need real keys).

## Pull requests

- include tests
- run `ruff check . && mypy && pytest`
- update docs/config examples if behavior changes
- for security-sensitive changes, explain threat model impact in the PR description

## Commit/PR hygiene

- no secrets in tests/fixtures
- no real vulnerable customer data; use synthetic fixtures
- keep scanner/tool versions pinned

## Code of Conduct

See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
