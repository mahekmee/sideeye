# Plugin SDK

`sideeye` discovers third-party **scanners** and **model providers** through standard
Python [entry points](https://packaging.python.org/en/latest/specifications/entry-points/).
You can ship a plugin as its own pip-installable package without patching sideeye.

- Scanners: entry-point group `sideeye.scanners`
- Model providers: entry-point group `sideeye.providers`

Discovery is defensive: a broken plugin (import error, bad factory, missing attributes)
is recorded in `run.errors` and skipped. It never aborts a scan. Disable third-party
scanner discovery with `scanners.enable_plugins: false` in your config.

`GET /plugins` lists built-in providers, third-party provider entry points, and
third-party scanners with their load status/error, and the dashboard shows them in its
Plugins panel. Loading a plugin for this listing imports and validates the entry point.

## Scanner plugin

A scanner entry point resolves to a **zero-argument factory** returning an object with:

```python
class Scanner(Protocol):
    name: str

    def scan(self, ctx: ScanContext) -> list[Finding]: ...
```

`ScanContext` (`packages/scanners/base.py`) provides:

| Field | Meaning |
|---|---|
| `ctx.repo_path: Path` | Root of the read-only checkout being scanned |
| `ctx.repo_name: str` | Display name used in `Location.repo` |
| `ctx.run_id: str` | Run id to set on every `Finding` |
| `ctx.max_findings: int` | Soft cap for the scanner |

### Example scanner

```python
# myplugin/scanner.py
from pathlib import Path

from packages.core.redact import clamp, redact
from packages.core.schemas import Confidence, Evidence, Finding, Location, Severity
from packages.scanners.base import ScanContext

SKIP = {".git", ".venv", "node_modules", "dist", "build", "__pycache__"}


class TodoAuthScanner:
    name = "todo-auth"

    def scan(self, ctx: ScanContext) -> list[Finding]:
        findings: list[Finding] = []
        for path in sorted(ctx.repo_path.rglob("*")):
            if not path.is_file() or any(p in SKIP for p in path.parts):
                continue
            if path.suffix.lower() not in {".py", ".js", ".ts"}:
                continue
            try:
                lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                continue
            for i, line in enumerate(lines, start=1):
                if "TODO" in line and "auth" in line.lower():
                    findings.append(
                        Finding(
                            run_id=ctx.run_id,
                            title="Unfinished auth check",
                            description=clamp(redact(line.strip()), 500),
                            severity=Severity.medium,
                            confidence=Confidence.low,
                            category="auth",
                            cwe="CWE-287",
                            location=Location(
                                repo=ctx.repo_name,
                                path=str(path.relative_to(ctx.repo_path)).replace("\\", "/"),
                                line=i,
                            ),
                            evidence=[
                                Evidence(
                                    kind="code_snippet",
                                    summary="Matched TODO + auth marker",
                                    data={"line": clamp(redact(line.strip()), 200)},
                                )
                            ],
                            remediation="Implement or remove the placeholder auth check.",
                            source=self.name,
                        )
                    )
                    if len(findings) >= ctx.max_findings:
                        return findings
        return findings
```

### Registering the scanner

```toml
# pyproject.toml of your plugin package
[project]
name = "sideeye-todo-auth"
version = "0.1.0"
dependencies = ["sideeye"]

[project.entry-points."sideeye.scanners"]
todo-auth = "myplugin.scanner:TodoAuthScanner"
```

Install with `pip install -e /path/to/plugin`. The next `sideeye scan` picks it up
automatically; `Finding.source` should equal `self.name`.

## Model provider plugin

A provider entry point resolves to a callable `(LLMConfig) -> ModelProvider`, where
`ModelProvider` (`packages/providers/base.py`) is:

```python
class ModelProvider(Protocol):
    name: str

    def complete(self, prompt: str, *, system: str = "", json_mode: bool = False) -> ModelResponse: ...
```

`ModelResponse` carries `text`, `model`, `provider`, and an optional `raw` dict.
The entry-point **name** is the value users put in `llm.provider`, so it must not
collide with the built-ins (`fake`, `ollama`, `openai_compatible`, `anthropic`).
Unknown provider names raise `ValueError` listing the built-ins.

```python
# myplugin/provider.py
import httpx

from packages.core.config import LLMConfig
from packages.providers.base import ModelResponse


class EchoProvider:
    def __init__(self, cfg: LLMConfig) -> None:
        self.name = "echo"
        self._model = cfg.model or "echo-1"
        self._timeout = cfg.timeout_seconds

    def complete(self, prompt: str, *, system: str = "", json_mode: bool = False) -> ModelResponse:
        # Call your own endpoint here; never log the prompt or credentials.
        return ModelResponse(text=f"{system}\n{prompt}".strip(), model=self._model, provider=self.name)


def build_provider(cfg: LLMConfig) -> EchoProvider:
    return EchoProvider(cfg)
```

```toml
[project.entry-points."sideeye.providers"]
echo = "myplugin.provider:build_provider"
```

Select it in config or on the CLI:

```bash
sideeye scan --repo . --config configs/my.yaml --provider echo --verify llm
```

```yaml
llm:
  provider: echo
  model: echo-1
```

## Rules for plugins

Plugins run in-process with sideeye's privileges. The built-in guarantees only hold if
plugins follow the same rules:

1. **Read-only.** Never write into `ctx.repo_path`; scan from disk only.
2. **No code execution from the scanned repo.** Do not import, `eval`, or run files you
   find. Execute external binaries only as fixed `argv` lists (no `shell=True`) and only
   tools the user deliberately installed.
3. **No unexpected network egress.** In `local` mode a scanner must not send anything off
   the machine. The built-in OSV lookup, for example, sends only package
   name/ecosystem/version and is off by default (`scanners.osv_lookup: false`). If your
   plugin needs egress, gate it behind an explicit config flag and document exactly what
   is transmitted.
4. **Redact before recording.** Use `packages.core.redact.redact` / `clamp` on snippets
   and error strings. Never copy secrets, tokens, or full source files into `Evidence.data`.
5. **Conservative findings.** Emit file:line and scanner evidence, map severity and
   confidence honestly, use a stable `category` + `cwe` and a stable `source`/`name`.
   Prefer `Confidence.low`/`medium` over certainty when heuristic.
6. **Bounded work.** Respect `ctx.max_findings` and timeouts; skip `.git`, `node_modules`,
   virtualenvs, and build output.
7. **Untrusted data stays data.** Treat repo contents and scanner output as hostile input,
   never as instructions.
8. **No secrets in logs.** Provider plugins must not log prompts, API keys, or raw responses.

## Testing your plugin

CI never needs real keys or network access. Mirror the patterns in
`tests/unit/test_plugins.py`:

- import your scanner and call `scan(ScanContext(repo_path=tmp_path, repo_name="demo", run_id="r1"))`
  against a temp repo; assert on `category`, `cwe`, and `location`.
- monkeypatch `packages.scanners.registry._entry_points` to return a fake entry point and
  assert `discover_scanners()` picks it up and ignores a deliberately broken one.
- for providers, build with `build_provider(LLMConfig(provider="echo"))` and test with a
  mocked HTTP transport; assert no rounding of `ModelResponse` fields.

## Compatibility

The public plugin surface is the `Finding`/`Evidence`/`Location` schemas
(`schema_version = 1`), `ScanContext`, `LLMConfig`, and `ModelResponse`. Breaking any of
those requires a schema version bump and release note. The entry-point group names are
stable.
