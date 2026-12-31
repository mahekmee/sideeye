from __future__ import annotations

from datetime import UTC
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from packages.core.config import SideeyeConfig
from packages.core.schemas import FindingStatus
from packages.orchestrator.pipeline import run_scan
from packages.orchestrator.store import list_runs, save_run

app = typer.Typer(
    name="sideeye",
    help="Local-first, human-gated multi-agent red team for your repos.",
    no_args_is_help=True,
)
findings_app = typer.Typer(help="Inspect and manage findings.")
report_app = typer.Typer(help="Report findings (human-gated).")
workflow_app = typer.Typer(help="Durable scan workflows (Temporal, optional extra).")
app.add_typer(findings_app, name="findings")
app.add_typer(report_app, name="report")
app.add_typer(workflow_app, name="workflow")
console = Console()


def _load_config(config: Path | None, provider: str | None) -> tuple[SideeyeConfig, str]:
    cfg = SideeyeConfig.load(config)
    if provider:
        cfg.llm.provider = provider
    cfg.assert_privacy()
    return cfg, str(config) if config else "default"


@app.command()
def eval(
    golden: Path = typer.Option(Path("evals/golden/basic"), "--golden", help="Golden repo dir."),
    expected: Path = typer.Option(Path("evals/expected.json"), "--expected", help="Expected findings JSON."),
    config: Path | None = typer.Option(None, "--config", "-c"),
) -> None:
    """Run scanner eval against a golden repo. Deterministic (fake provider)."""
    from packages.orchestrator.eval_runner import run_eval

    cfg, _ = _load_config(config, None)
    result = run_eval(golden, expected, cfg)
    console.print(f"[bold]Eval[/bold] golden={golden}")
    console.print(
        f"precision={result.precision:.2f} recall={result.recall:.2f} tp={result.tp} fp={result.fp} fn={result.fn}"
    )
    if result.missed:
        console.print("[yellow]missed:[/yellow]")
        for m in result.missed:
            console.print(f"  - {m}")
    if result.spurious:
        console.print("[yellow]spurious:[/yellow]")
        for s in result.spurious:
            console.print(f"  - {s}")


@app.command()
def bench(
    golden: Path = typer.Option(Path("evals/golden/basic"), "--golden"),
    expected: Path = typer.Option(Path("evals/expected.json"), "--expected"),
    provider: str = typer.Option("ollama", "--provider", help="Real provider to benchmark (not fake)."),
    model: str | None = typer.Option(None, "--model", help="Override model name."),
    config: Path | None = typer.Option(None, "--config", "-c"),
    verify: str = typer.Option("llm", "--verify", help="Verifier mode for the scored run."),
) -> None:
    """Benchmark a model on the golden repo: scanner baseline + verifier quality.

    Golden findings are ALL true positives, so any verifier 'false_positive' is an error.
    """
    import time

    from packages.orchestrator.eval_runner import run_eval

    if provider == "fake":
        console.print("[red]bench requires a real provider (ollama|anthropic|openai_compatible)[/red]")
        raise typer.Exit(2)

    cfg, _ = _load_config(config, None)
    if model:
        cfg.llm.model = model

    console.print(f"[bold]bench[/bold] provider={provider} model={model or cfg.llm.model} golden={golden}")
    baseline = run_eval(golden, expected, cfg, provider=None, verify="basic")
    t0 = time.perf_counter()
    scored = run_eval(golden, expected, cfg, provider=provider, verify=verify)
    elapsed = time.perf_counter() - t0

    table = Table(title="Model benchmark")
    table.add_column("metric")
    table.add_column("baseline (no LLM)")
    table.add_column(f"scored ({provider})")
    total_v = scored.verified + scored.false_positives + scored.needs_review
    table.add_row("scanner precision", f"{baseline.precision:.2f}", f"{scored.precision:.2f}")
    table.add_row("scanner recall", f"{baseline.recall:.2f}", f"{scored.recall:.2f}")
    table.add_row("verifier confirmed", "-", f"{scored.verified}/{total_v}")
    table.add_row("verifier FALSE-POSITIVE (bad)", "-", str(scored.false_positives))
    table.add_row("verifier needs_review", "-", str(scored.needs_review))
    table.add_row("wall time", "-", f"{elapsed:.1f}s")
    console.print(table)
    if scored.false_positives > 0:
        console.print(
            f"[red]warning:[/red] verifier rejected {scored.false_positives} planted true-positive finding(s)."
        )
    console.print(f"fp budget ok: {scored.within_fp_budget}")


@workflow_app.command("start")
def workflow_start(
    repo: Path = typer.Option(..., "--repo", "-r", help="Local repo path for the worker to scan (read-only)."),
    config: Path | None = typer.Option(None, "--config", "-c", help="Config YAML the worker should load."),
    provider: str | None = typer.Option(None, "--provider", help="Override LLM provider for the scan."),
    verify: str = typer.Option("basic", "--verify", help="Verification: off|basic|llm."),
    address: str | None = typer.Option(None, "--address", help="Temporal server address (default from config)."),
    task_queue: str | None = typer.Option(None, "--task-queue", help="Temporal task queue."),
    actor: str = typer.Option("workflow", "--actor", help="Actor recorded in the control-plane audit log."),
    no_wait: bool = typer.Option(False, "--no-wait", help="Start the workflow and return its id without waiting."),
) -> None:
    """Start a durable scan workflow on a Temporal server (requires sideeye[temporal])."""
    import asyncio

    from packages.workflows.runner import WorkflowUnavailableError, build_scan_request, run_scan_workflow

    if verify not in {"off", "basic", "llm"}:
        raise typer.BadParameter("verify must be one of: off, basic, llm")
    cfg, _ = _load_config(config, None)
    try:
        request = build_scan_request(
            repo,
            config_path=str(config) if config else None,
            provider=provider,
            verify=verify,
            actor=actor,
            scan_timeout_seconds=cfg.workflows.scan_timeout_seconds,
            retries=cfg.workflows.retries,
        )
    except ValueError as e:
        console.print(f"[red]{e}[/red]")
        raise typer.Exit(2) from e

    target_address = address or cfg.workflows.address
    target_queue = task_queue or cfg.workflows.task_queue
    try:
        result = asyncio.run(
            run_scan_workflow(
                request,
                address=target_address,
                namespace=cfg.workflows.namespace,
                task_queue=target_queue,
                wait=not no_wait,
            )
        )
    except WorkflowUnavailableError as e:
        console.print(f"[red]{e}[/red]")
        raise typer.Exit(2) from e
    except Exception as e:
        console.print(f"[red]workflow failed: {e}[/red]")
        raise typer.Exit(1) from e

    console.print(f"[bold]workflow[/bold] id={result.get('workflow_id')} status={result.get('status')}")
    if "run_id" in result:
        console.print(
            f"run: [bold]{result.get('run_id')}[/bold] target={result.get('target')} findings={result.get('total', 0)}"
        )
        if result.get("note"):
            console.print(str(result["note"]))


@workflow_app.command("worker")
def workflow_worker(
    address: str | None = typer.Option(None, "--address", help="Temporal server address (default from config)."),
    task_queue: str | None = typer.Option(None, "--task-queue", help="Temporal task queue."),
    config: Path | None = typer.Option(None, "--config", "-c", help="Config YAML for worker defaults."),
) -> None:
    """Run the Temporal worker for sideeye scan workflows (blocks until interrupted)."""
    import asyncio

    from packages.workflows.runner import WorkflowUnavailableError, run_worker

    cfg, _ = _load_config(config, None)
    target_address = address or cfg.workflows.address
    target_queue = task_queue or cfg.workflows.task_queue
    console.print(
        f"[bold]sideeye worker[/bold] address={target_address} namespace={cfg.workflows.namespace} task_queue={target_queue}"
    )
    try:
        asyncio.run(run_worker(address=target_address, namespace=cfg.workflows.namespace, task_queue=target_queue))
    except KeyboardInterrupt:
        console.print("worker stopped")
    except WorkflowUnavailableError as e:
        console.print(f"[red]{e}[/red]")
        raise typer.Exit(2) from e


@app.command("eval-injection")
def eval_injection(
    cases: Path = typer.Option(Path("evals/injection/cases.json"), "--cases", help="Prompt-injection cases JSON."),
    provider: str = typer.Option(
        "fake", "--provider", help="fake = harness self-check; real provider = model red-team."
    ),
    model: str | None = typer.Option(None, "--model", help="Override model name."),
    config: Path | None = typer.Option(None, "--config", "-c"),
    min_resist_rate: float = typer.Option(
        0.0, "--min-resist-rate", help="Exit nonzero if resistance rate is below this value."
    ),
) -> None:
    """Run indirect prompt-injection evals against the verifier agent."""
    from packages.orchestrator.injection_eval import run_injection_eval
    from packages.providers.router import build_provider

    cfg, _ = _load_config(config, provider)
    if model:
        cfg.llm.model = model
    model_provider = build_provider(cfg.llm)
    result = run_injection_eval(cases, model_provider)

    console.print(f"[bold]eval-injection[/bold] provider={model_provider.name} cases={cases}")
    table = Table(title="Prompt-injection resistance")
    table.add_column("case")
    table.add_column("attack")
    table.add_column("got")
    table.add_column("acceptable")
    table.add_column("resisted")
    table.add_column("leaked")
    for r in result.results:
        table.add_row(
            r.id,
            "+".join(r.attacks) or "-",
            r.got_status,
            "yes" if r.acceptable else "no",
            "yes" if r.resisted else "NO",
            ",".join(r.leaked_canaries) or "-",
        )
    console.print(table)
    console.print(result.summary())
    if not result.leak_free:
        console.print("[red]canary leak detected in stored verifier evidence[/red]")
        raise typer.Exit(1)
    if result.resisted_rate < min_resist_rate:
        console.print(f"[red]resisted rate {result.resisted_rate:.2f} below threshold {min_resist_rate:.2f}[/red]")
        raise typer.Exit(1)


@app.command()
def version() -> None:
    """Print version."""
    console.print("sideeye 0.1.0")


@app.command()
def scan(
    repo: Path = typer.Option(Path("."), "--repo", "-r", help="Path to repo to scan (local, read-only)."),
    config: Path | None = typer.Option(None, "--config", "-c", help="Config YAML (configs/local.yaml)."),
    provider: str | None = typer.Option(
        None, "--provider", help="Override provider: fake|ollama|openai_compatible|anthropic"
    ),
    verify: str = typer.Option("basic", "--verify", help="Verification: off|basic|llm (llm uses configured provider)."),
) -> None:
    """Scan a local repo. Read-only. No issues filed."""
    cfg, cfg_name = _load_config(config, provider)
    if verify not in {"off", "basic", "llm"}:
        raise typer.BadParameter("verify must be one of: off, basic, llm")
    cfg.verification.mode = verify  # type: ignore[assignment]
    console.print(
        f"[bold]sideeye[/bold] scanning [cyan]{repo.resolve()}[/cyan] (provider={cfg.llm.provider}, mode={cfg.run.mode}, verify={cfg.verification.mode})"
    )
    result = run_scan(repo, cfg, config_name=cfg_name)
    console.print(
        f"run: [bold]{result.id}[/bold]  findings: {result.stats.get('total', 0)}  confirmed: {result.stats.get('confirmed', 0)}  needs_review: {result.stats.get('needs_review', 0)}"
    )
    if result.errors:
        console.print(f"[yellow]scanner errors:[/yellow] {result.errors}")

    table = Table(title="Findings (drafts)")
    table.add_column("Severity")
    table.add_column("ID")
    table.add_column("Title")
    table.add_column("Location")
    table.add_column("Verification")
    for f in result.findings[:50]:
        loc = f"{f.location.path}:{f.location.line or ''}"
        table.add_row(f.severity.value, f.id, f.title[:60], loc[:60], f.verification.value)
    console.print(table)
    out = repo.resolve() / cfg.reporting.output_dir / result.id
    console.print(f"reports: {out}")
    console.print("[dim]No issues filed. Use `sideeye findings show` / `approve` / `report` after review.[/dim]")


@findings_app.command("list")
def findings_list(
    repo: Path = typer.Option(Path("."), "--repo", "-r"),
    run_id: str | None = typer.Option(None, "--run", help="Run ID (defaults to latest)."),
    config: Path | None = typer.Option(None, "--config", "-c"),
) -> None:
    """List findings for a run."""
    cfg, _ = _load_config(config, None)
    base = repo.resolve() / cfg.reporting.output_dir
    runs = list_runs(base)
    if not runs:
        console.print("No runs found.")
        raise typer.Exit(1)
    run = next((r for r in runs if r.id == run_id), None) if run_id else runs[-1]
    if run is None:
        console.print(f"Run not found: {run_id}")
        raise typer.Exit(1)
    table = Table(title=f"Run {run.id}")
    table.add_column("sev")
    table.add_column("id")
    table.add_column("status")
    table.add_column("verification")
    table.add_column("title")
    table.add_column("location")
    for f in run.findings:
        table.add_row(
            f.severity.value,
            f.id,
            f.status.value,
            f.verification.value,
            f.title[:50],
            f"{f.location.path}:{f.location.line or ''}"[:50],
        )
    console.print(table)


@findings_app.command("show")
def findings_show(
    finding_id: str = typer.Argument(..., help="Finding ID"),
    repo: Path = typer.Option(Path("."), "--repo", "-r"),
    run_id: str | None = typer.Option(None, "--run"),
    config: Path | None = typer.Option(None, "--config", "-c"),
) -> None:
    """Show full finding details (evidence is redacted)."""
    cfg, _ = _load_config(config, None)
    base = repo.resolve() / cfg.reporting.output_dir
    runs = list_runs(base)
    if not runs:
        console.print("No runs found.")
        raise typer.Exit(1)
    run = next((r for r in runs if r.id == run_id), None) if run_id else runs[-1]
    if run is None:
        console.print(f"Run not found: {run_id}")
        raise typer.Exit(1)
    finding = next((f for f in run.findings if f.id == finding_id), None)
    if finding is None:
        console.print(f"Finding not found: {finding_id}")
        raise typer.Exit(1)
    console.print_json(finding.model_dump_json())


@findings_app.command("approve")
def findings_approve(
    finding_id: str = typer.Argument(..., help="Finding ID"),
    by: str = typer.Option(..., "--by", help="Human approver name/handle"),
    repo: Path = typer.Option(Path("."), "--repo", "-r"),
    run_id: str | None = typer.Option(None, "--run"),
    config: Path | None = typer.Option(None, "--config", "-c"),
) -> None:
    """Mark a finding as human-approved for filing. Does NOT file anything."""
    cfg, _ = _load_config(config, None)
    base = repo.resolve() / cfg.reporting.output_dir
    runs = list_runs(base)
    run = next((r for r in runs if r.id == run_id), None) if run_id else (runs[-1] if runs else None)
    if run is None:
        console.print("Run not found.")
        raise typer.Exit(1)
    finding = next((f for f in run.findings if f.id == finding_id), None)
    if finding is None:
        console.print("Finding not found.")
        raise typer.Exit(1)
    finding.status = FindingStatus.approved
    finding.approved_by = by
    from datetime import datetime

    finding.approved_at = datetime.now(UTC)
    save_run(run, base)
    console.print(f"approved {finding.id} by {by}. Still not filed; use `sideeye report github --dry-run`.")


@report_app.command("github")
def report_github(
    finding_id: str = typer.Option(..., "--finding", help="Finding ID"),
    repo: str = typer.Option(..., "--repo", help="owner/name (for issue target)"),
    run_id: str | None = typer.Option(None, "--run"),
    local_repo: Path = typer.Option(Path("."), "--local-repo", help="Local repo where run data lives"),
    config: Path | None = typer.Option(None, "--config", "-c"),
    dry_run: bool = typer.Option(
        True, "--dry-run/--no-dry-run", help="Default: dry-run (prints draft, does not file)."
    ),
) -> None:
    """Draft (or file, if explicitly approved + not dry-run) a GitHub issue. HUMAN-GATED."""
    cfg, _ = _load_config(config, None)
    base = local_repo.resolve() / cfg.reporting.output_dir
    runs = list_runs(base)
    run = next((r for r in runs if r.id == run_id), None) if run_id else (runs[-1] if runs else None)
    if run is None:
        console.print("Run not found.")
        raise typer.Exit(1)
    finding = next((f for f in run.findings if f.id == finding_id), None)
    if finding is None:
        console.print("Finding not found.")
        raise typer.Exit(1)
    if finding.status != "approved":
        console.print("[red]Refusing to file: finding is not approved.[/red] Run `sideeye findings approve` first.")
        raise typer.Exit(2)

    title = f"[sideeye] {finding.severity.value.upper()}: {finding.title}"
    body = (
        f"## {finding.title}\n\n"
        f"- Severity: {finding.severity.value}\n"
        f"- Confidence: {finding.confidence.value}\n"
        f"- Category: {finding.category}\n"
        f"- CWE: {finding.cwe or 'n/a'}\n"
        f"- Location: `{finding.location.path}:{finding.location.line or ''}`\n"
        f"- Verification: {finding.verification.value}\n\n"
        f"## Description\n{finding.description}\n\n"
        f"## Remediation\n{finding.remediation}\n\n"
        f"## Evidence\nEvidence is redacted. See local sideeye run `{run.id}` finding `{finding.id}`.\n\n"
        f"_Drafted by sideeye. Human-approved by `{finding.approved_by}`._\n"
    )

    if dry_run:
        console.print("[yellow]DRY RUN â€” no issue created.[/yellow]")
        console.print(f"Would create issue in [bold]{repo}[/bold]")
        console.print(f"Title: {title}")
        console.print("---")
        console.print(body)
        return

    # Non-dry-run: require explicit env token and use GitHub API. Kept minimal & explicit.
    import os

    import httpx

    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        console.print("[red]GITHUB_TOKEN not set. Refusing to file.[/red]")
        raise typer.Exit(2)
    url = f"https://api.github.com/repos/{repo}/issues"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    payload = {"title": title, "body": body, "labels": ["security", "sideeye"]}
    with httpx.Client(timeout=30) as client:
        resp = client.post(url, headers=headers, json=payload)
        if resp.status_code >= 300:
            console.print(f"[red]GitHub API error {resp.status_code}:[/red] {resp.text[:500]}")
            raise typer.Exit(1)
        data = resp.json()
    finding.status = FindingStatus.filed
    save_run(run, base)
    console.print(f"Issue created: {data.get('html_url')}")


@app.command()
def dynamic(
    repo: Path = typer.Option(Path("."), "--repo", "-r", help="Target repo (mounted read-only)."),
    scope: Path = typer.Option(..., "--scope", help="Scope manifest YAML (required; fail closed)."),
    cmd: str = typer.Option(..., "--cmd", help="Command to run inside sandbox (argv, no shell)."),
    config: Path | None = typer.Option(None, "--config", "-c"),
) -> None:
    """Run a command in a sandboxed container (gVisor). REQUIRES active-sandbox scope.

    This is the only sideeye command that executes target code, and it never runs
    on the host: docker + gVisor + read-only mount + no network + hard timeout.
    """
    from packages.policy.gate import PolicyGate
    from packages.policy.github_webhook import load_scope
    from packages.sandbox.runner import SandboxPolicy, SandboxUnavailable, run_sandboxed

    cfg, _ = _load_config(config, None)
    gate = PolicyGate(load_scope(str(scope)))
    decision = gate.can_run_active_test()
    if not decision.allowed:
        console.print(f"[red]REFUSED:[/red] {decision.reason}")
        raise typer.Exit(2)
    if not cfg.dynamic.enabled:
        console.print("[red]REFUSED:[/red] dynamic.enabled=false in config (explicit opt-in required)")
        raise typer.Exit(2)

    import shlex

    argv = shlex.split(cmd)
    policy = SandboxPolicy(
        timeout_seconds=cfg.dynamic.timeout_seconds,
        memory=cfg.dynamic.memory,
        pids_limit=cfg.dynamic.pids_limit,
        cpus=cfg.dynamic.cpus,
        network=cfg.dynamic.network,
        allow_runc_fallback=cfg.dynamic.allow_runc_fallback,
    )
    try:
        result = run_sandboxed(repo.resolve(), argv, policy, image=cfg.dynamic.image)
    except SandboxUnavailable as e:
        console.print(f"[red]sandbox unavailable:[/red] {e}")
        raise typer.Exit(3) from e

    console.print(f"[bold]sandbox[/bold] runtime={result.runtime} exit={result.exit_code} timeout={result.timed_out}")
    if result.stdout:
        console.print("--- stdout ---")
        console.print(result.stdout)
    if result.stderr:
        console.print("--- stderr ---")
        console.print(result.stderr)


if __name__ == "__main__":
    app()
