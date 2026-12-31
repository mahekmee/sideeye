# GitHub Upload Instructions

## 1. Create Repository on GitHub.com
Go to: https://github.com/new

- **Repository name:** `sideeye`
- **Description:** `Local-first, human-gated multi-agent AI red-team platform for scanning repos (own and scoped external orgs), filing GitHub issues only after human approval, and maximizing security/agent-security/code-security quality.`
- **License:** `Apache-2.0`
- **Initialize with README:** `Unchecked` (we already have our own comprehensive README)
- **Skip creation** for now

## 2. Add Remote & Push

Run these commands in PowerShell (as Administrator if needed):

```powershell
# From D:\sideeye
git remote add origin https://github.com/YOUR-USERNAME/sideeye.git
git branch -M main
git push -u origin main
```

## 3. On GitHub.com (after push)

### Upload Additional Folders
1. Go to your new repo's `Account` tab
2. Upload these folders/files:
   - `docs/` (plugin-sdk.md, security-invariants.md, threat-model.md)
   - `evals/injection/` (cases.json, README.md)
   - `infra/` (docker-compose.yml, Dockerfile)
   - `.github/workflows/ci.yml`
   - `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `GOVERNANCE.md`
   - `README.md` (already there from our initial commit)

### Add GitHub Features

#### Enable Actions Workflows
1. Settings > Actions > General
2. **Workflow permissions:** Select `Read and write permissions`
3. Click **Save**

### Add Release
1. Click **Releases** on the left sidebar
2. Click **Draft a new release**
3. **Tag version:** `v0.1.0`
4. **Release title:** `sideeye v0.1.0 - MVP Release`
5. **Description:** 
   ```
   # sideeye v0.1.0
   
   Local-first, human-gated multi-agent AI red-team platform.
   
   ## Features
   - OSV CVE matching (PyPI/npm/Go)
   - Trivy/Checkov IaC scanning
   - GitHub App installation-token intake (no PATs)
   - Go/Java SAST rules
   - Prompt-injection verifier evals
   - Temporal durable scan workflows (optional)
   - Plugin SDK for third-party extensions
   - Dashboard approval UI
   
   ## Quickstart
   ```bash
   git clone https://github.com/<you>/sideeye.git && cd sideeye
   python -m venv .venv && source .venv/bin/activate
   pip install -e ".[dev,github]"
   
   cp configs/local.yaml configs/my.yaml
   # Configure your Ollama model
   sideeye scan --repo /path/to/repo --config configs/my.yaml
   ```
   
6. Click **Publish release**

### Recommended Additions
- **CODEOWNERS** file - assign maintainers
- **ISSUE_TEMPLATE/** directory for bug reports and feature requests
- **PULL_REQUEST_TEMPLATE.md** for contributions
- **Page Settings** to enable GitHub Pages (optional, using the docs folder)

## 4. Repository Structure on GitHub

Your repo will have this structure:
```
sideeye/
├── .github/
│   └── workflows/
│       └── ci.yml
├── .gitignore
├── .venv/                    # (gitignored)
├── apps/
│   ├── api/
│   ├── cli/
│   └── dashboard/
├── configs/
│   ├── local.yaml
│   ├── hybrid.yaml
│   └── cloud.yaml
├── docs/
│   ├── plugin-sdk.md
│   ├── security-invariants.md
│   └── threat-model.md
├── evals/
│   ├── expected.json
│   └── injection/
│       ├── cases.json
│       └── README.md
├── infra/
│   ├── docker-compose.yml
│   └── Dockerfile
├── packages/
│   ├── agents/
│   ├── core/
│   ├── orchestrator/
│   ├── policy/
│   ├── providers/
│   ├── reporters/
│   ├── scanners/
│   └── workflows/
├── pyproject.toml
├── README.md
├── SECURITY.md
├── CONTRIBUTING.md
├── GOVERNANCE.md
├── CODE_OF_CONDUCT.md
├── LICENSE
├── tests/
│   └── unit/
│       └── 20+ test files
└── sideeye/                  # CLI entry point
```

## 5. Next Steps After Upload

1. **Add collaborators** (if working with a team)
2. **Enable Dependabot** for security updates
3. **Set up branch protection** rules
4. **Add project boards** for issue tracking
5. **Configure the dashboard** (Vite React app pointing at your API)
6. **Document the** `sideeye eval-injection` and `sideeye workflow` commands

---
*This repository was built through 5 sequential roadmap implementation phases:
1. OSV CVE matching + Trivy/Checkov adapters
2. GitHub App installation-token intake (no PATs)
3. Go/Java SAST rules + plugin SDK
4. Docs + README + invariants + prompt-injection evals
5. Git init + first commit*

All roadmap items are complete with full test coverage, linting, and type checking.*