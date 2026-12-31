# Security Policy

`sideeye` is a security tool. We treat bugs in sideeye as high priority.

## Supported versions

| Version | Supported |
|---|---|
| 0.x (main) | yes |

## Reporting a vulnerability

**Do not open a public issue for a suspected vulnerability.**

Use GitHub Private Vulnerability Reporting for this repository (Security tab → "Report a vulnerability"). If that is unavailable, email the maintainers listed in the repository profile.

Include:
- affected version/commit
- impact and attack scenario
- reproduction steps or proof of concept (minimal)
- any suggested fix

## What counts as a security issue here

- sandbox escape / command execution through scanner or agent tooling
- prompt-injection path that causes scope widening, credential exfil, or unauthorized filing
- secret/token leakage in logs, reports, evidence, or model prompts
- unauthorized issue/PR creation or scope bypass
- dependency/supply-chain compromise in shipped artifacts
- path traversal / arbitrary file read-write outside an approved workspace

## Response targets

- Acknowledge: within 3 business days
- Triage/severity: within 7 business days
- Fix/mitigation: based on severity; critical issues prioritized immediately

## Safe harbor for researchers

We support good-faith research on **your own sideeye installation and repos you own**. Do not test against other users' instances or third-party systems without authorization. Do not access, modify, or exfiltrate data you do not own.
