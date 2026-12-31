import React, { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'

import './index.css'

const API = import.meta.env.VITE_API_BASE || '/api'
const getToken = () => localStorage.getItem('sideeye_token') || ''

async function req(path, opts = {}) {
  const res = await fetch(API + path, {
    ...opts,
    headers: { 'Content-Type': 'application/json', 'X-Sideeye-Token': getToken(), ...(opts.headers || {}) },
  })
  if (!res.ok) {
    const txt = await res.text()
    throw new Error(`${res.status}: ${txt}`)
  }
  return res.json()
}

// --- HTTP helpers with loading/error state ---

function useHttp() {
  const [status, setStatus] = useState<'idle' | 'loading' | 'success' | 'error'>('idle')
  const [error, setError] = useState('')

  const setLoading = () => setStatus('loading')
  const setSuccess = () => setStatus('success')
  const setFailure = (err: string) => {
    setStatus('error')
    setError(err)
  }

  return { status, error, setLoading, setSuccess, setFailure }
}

// --- API services ---

async function apiListRuns() {
  const data = await req('/runs')
  return Array.isArray(data) ? data : []
}

async function apiGetRun(id: string) {
  return req(`/runs/${id}`)
}

async function apiSetFindingStatus(id: string, status: string, actor: string) {
  await req(`/findings/${id}/status`, {
    method: 'POST',
    body: JSON.stringify({ status, actor }),
  })
}

async function apiListPlugins() {
  return req('/plugins')
}

// --- App ---

function App() {
  const { status: httpStatus, error, setLoading, setSuccess, setFailure } = useHttp()
  const [runs, setRuns] = useState([])
  const [run, setRun] = useState(null)
  const [plugins, setPlugins] = useState({ builtin_providers: [], providers: [], scanners: [] })
  const [actor, setActor] = useState(localStorage.getItem('sideeye_actor') || 'reviewer')
  const [errorMsg, setErrorMsg] = useState('')
  const [notice, setNotice] = useState('')
  const [tokenInput, setTokenInput] = useState(getToken())
  const [repoPath, setRepoPath] = useState('')
  const [configPath, setConfigPath] = useState('')
  const [provider, setProvider] = useState('fake')
  const [verify, setVerify] = useState('basic')
  const [scanning, setScanning] = useState(false)

  // Load plugins on mount
  useEffect(() => {
    apiListPlugins()
      .then(setPlugins)
      .catch((e) => setErrorMsg(String(e)))
  }, [])

  // Load runs on mount + refresh
  useEffect(() => {
    apiListRuns().then(setRuns).catch((e) => setErrorMsg(String(e)))
  }, [])

  const refresh = async () => {
    try {
      const list = await apiListRuns()
      setRuns(list)
      if (list.length && !run) setRun(await apiGetRun(list[0].id))
    } catch (e) { setErrorMsg(String(e)) }
  }

  const selectRun = async (id: string) => {
    try {
      setRun(await apiGetRun(id))
    } catch (e) { setErrorMsg(String(e)) }
  }

  const severityClass = (sev: string) => {
    switch (sev.toLowerCase()) {
      case 'critical': return 'severity-critical'
      case 'high': return 'severity-high'
      case 'medium': return 'severity-medium'
      case 'low': return 'severity-low'
      case 'verified': return 'severity-verified'
      default: ''
    }
  }

  const statusClass = (status: string) => {
    switch (status.toLowerCase()) {
      case 'approved': return 'approved'
      case 'ignored': return 'ignored'
      case 'draft': return 'draft'
      case 'filed': return 'filed'
      case 'fixed': return 'fixed'
      default: ''
    }
  }

  const submitScan = async (e: React.FormEvent) => {
    e.preventDefault()
    setErrorMsg('')
    setNotice('')
    if (!repoPath.trim()) { setErrorMsg('repo path is required'); return }
    setScanning(true)
    try {
      const result: any = await req('/runs', {
        method: 'POST',
        body: JSON.stringify({
          repo_path: repoPath.trim(),
          config_path: configPath.trim() || null,
          provider: provider || null,
          verify,
        }),
      })
      setRun(result)
      setNotice(`scan complete: ${result.id} (${result.stats?.total ?? 0} findings)`)
      await refresh()
    } catch (err) {
      setErrorMsg(String(err))
    } finally {
      setScanning(false)
    }
  }

  const setStatus = async (id: string, status: string) => {
    try {
      setErrorMsg('')
      await apiSetFindingStatus(id, status, actor)
      await refresh()
      if (run) setRun(await apiGetRun(run.id))
    } catch (e) { setErrorMsg(String(e)) }
  }

  // Provider options from built-in + discovered
  const providerOptions = [
    ...plugins.builtin_providers,
    ...plugins.providers.filter(p => p.name && !p.error).map(p => p.name),
  ]

  return (
    <main className="app">
      <div className="main-content">
        <h1 className="mb-4">
          sideeye <small style={{ color: var(--text-secondary), fontWeight: 400}}>local-first, human-gated red team</small>
        </h1>
        <p className="mb-6 text-secondary">
          Every finding below is a draft until a human approves it. Nothing is filed automatically.
        </p>
        {error && <p className="mb-4 text-critical">{error}</p>}
        {errorMsg && <p className="mb-4 text-critical">{errorMsg}</p>}
        {notice && <p className="mb-4 text-success">{notice}</p>}

        {/* Top Bar */}
        <div className="mb-6 flex items-center justify-between gap-4">
          <div>
            <label className="sr-only">API token</label>
            <input
              value={tokenInput}
              onChange={e => { setTokenInput(e.target.value); localStorage.setItem('sideeye_token', e.target.value) }}
              placeholder="API token"
              className="w-full py-2 px-3 border border-base rounded-md bg-card text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-accent"
            />
          </div>
          <div>
            <label className="sr-only">Approver</label>
            <input
              value={actor}
              onChange={e => { setActor(e.target.value); localStorage.setItem('sideeye_actor', e.target.value) }}
              placeholder="Approver"
              className="w-full py-2 px-3 border border-base rounded-md bg-card text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-accent"
            />
          </div>
          <button onClick={refresh} className="btn btn-primary">Refresh</button>
        </div>

        {/* Plugins Section */}
        <section className="card mb-6">
          <h2 className="mb-3 text-lg font-semibold">Plugins</h2>
          <p className="text-sm text-text-muted mb-3">
            Third-party scanners and model providers discovered via entry points (see docs/plugin-sdk.md).
          </p>
          <div className="flex flex-wrap gap-2 mb-3">
            {plugins.builtin_providers.map(p => (
              <span
                key={p}
                className="inline-flex items-center rounded-md bg-card border border-base px-2.5 py-0.5 text-xs font-medium text-text-secondary"
              >
                provider: {p}
              </span>
            ))}
            {plugins.providers.filter(p => p.name && !p.error).map(p => (
              <span
                key={`pp-${p.entry_point}`}
                className="inline-flex items-center rounded-md bg-card border-primary px-2.5 py-0.5 text-xs font-medium text-primary-foreground"
              >
                plugin provider: {p.name}
              </span>
            ))}
            {plugins.scanners.filter(s => s.name && !s.error).map(s => (
              <span
                key={`ps-${s.entry_point}`}
                className="inline-flex items-center rounded-md bg-card border-success px-2.5 py-0.5 text-xs font-medium text-success-foreground"
              >
                plugin scanner: {s.name}
              </span>
            ))}
          </div>
          {[...plugins.providers, ...plugins.scanners].filter(p => p.error).map((p, i) => (
            <p key={`err-${i}`} className="text-sm text-critical mb-2">
              plugin error ({p.entry_point}): {p.error}
            </p>
          ))}
          {plugins.providers.length === 0 && plugins.scanners.length === 0 && (
            <p className="text-sm text-muted">No third-party plugins installed.</p>
          )}
        </section>

        {/* New Scan Form */}
        <section className="card mb-6">
          <h2 className="mb-3 text-lg font-semibold">New scan</h2>
          <p className="text-sm text-muted mb-4">
            read-only; never files issues
          </p>
          <form onSubmit={submitScan} className="space-y-3">
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1">Repo path</label>
              <input
                size={36}
                value={repoPath}
                placeholder="/path/to/repo"
                onChange={e => setRepoPath(e.target.value)}
                className="w-full py-2 px-3 border border-base rounded-md bg-card text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-accent"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1">Config (optional)</label>
              <input
                size={22}
                value={configPath}
                placeholder="configs/local.yaml"
                onChange={e => setConfigPath(e.target.value)}
                className="w-full py-2 px-3 border border-base rounded-md bg-card text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-accent"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1">Provider</label>
              <select
                value={provider}
                onChange={e => setProvider(e.target.value)}
                className="w-full py-2 px-3 border border-base rounded-md bg-card text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-accent"
              >
                <option value="off">off</option>
                <option value="basic">basic</option>
                <option value="llm">llm</option>
                {providerOptions.map(p => (
                  <option key={p} value={p}>{p}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1">Verify</label>
              <select
                value={verify}
                onChange={e => setVerify(e.target.value)}
                className="w-full py-2 px-3 border border-base rounded-md bg-card text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-accent"
              >
                <option value="off">off</option>
                <option value="basic">basic</option>
                <option value="llm">llm</option>
              </select>
            </div>
            <button
              type="submit"
              disabled={scanning}
              className="btn btn-primary w-full"
            >
              {scanning ? 'Scanning…' : 'Start scan'}
            </button>
          </form>
        </section>

        {/* Sections */}

        {/* Overview Section */}
        <section className="grid md:grid-cols-2 gap-6 mb-6">
          <div>
            <h2 className="mb-3 text-xl font-semibold">Security Overview</h2>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm text-text-secondary">Total repositories</span>
                <span className="font-medium" id="repo-count">{runs.length}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-text-secondary">Total findings</span>
                <span className="font-medium" id="total-findings">{runs.reduce((sum, r) => sum + (r.stats?.total ?? 0), 0)}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-text-secondary">Critical findings</span>
                <span className="font-medium severity-critical" id="critical-count">{runs.reduce((sum, r) => sum + (r.stats?.critical ?? 0), 0)}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-text-secondary">High findings</span>
                <span className="font-medium severity-high" id="high-count">{runs.reduce((sum, r) => sum + (r.stats?.high ?? 0), 0)}</span>
              </div>
            </div>
          </div>
          <div>
            <h2 className="mb-3 text-xl font-semibold">Active Scans</h2>
            <div className="space-y-2">
              {runs.slice(0, 3).map(r => (
                <div key={r.id} className="px-2 py-1 rounded-md bg-card border border-base">
                  <div className="text-xs text-text-secondary">{r.id}</div>
                  <div className="text-sm">{r.target?.substring(0, 30) || '…'}</div>
                </div>
              ))}
              {runs.length > 3 && (
                <div key="more" className="text-xs text-text-secondary">
                  +{runs.length - 3} more
                </div>
              )}
            </div>
          </div>
        </section>

        {/* Repository Health Section */}
        <section className="card mb-6">
          <h2 className="mb-3 text-lg font-semibold">Repository Health</h2>
          <p className="text-sm text-text-muted mb-3">
            Showing overview of connected repositories
          </p>
          <div className="space-y-2">
            {runs.length > 0 ? (
              runs.map(r => (
                <div key={r.id} className="p-3 rounded-md bg-card border border-base hover:bg-card/50 transition-colors">
                  <div className="text-sm font-medium">{r.target || 'unknown repo}</div>
                  <div className="text-xs text-text-secondary">Findings: {r.stats?.total ?? 0}</div>
                  <div className="text-xs severity-{'critical' if r.stats?.critical else 'text-secondary'}">
                    Critical: {r.stats?.critical ?? 0}
                  </div>
                </div>
              ))
            ) : (
              <div className="h-8 rounded-md bg-card border border-base">
                <span className="text-xs text-text-secondary text-center line-height-relaxed">
                  No repositories connected
                </span>
              </div>
            )}
          </div>
        </section>

        {/* Recent Activity Section */}
        <section>
          <h2 className="mb-3 text-lg font-semibold">Recent Activity</h2>
          <p className="text-sm text-text-muted mb-3">
            Showing actual events from the backend (no fabricated live activity)
          </p>
          <div className="space-y-2" id="activity-log">
            {runs.length > 0 ? (
              runs.map(r => (
                <div key={r.id} className="px-2 py-1 rounded-md bg-card border border-base">
                  <div className="text-xs text-text-secondary">{r.id}: scan {@r.target?.substring(0, 20) || '…'}</div>
                </div>
              ))
            ) : (
              <div className="h-6 rounded-md bg-card border border-base">
                <span className="text-xs text-text-secondary text-center line-height-relaxed">
                  No activity yet
                </span>
              </div>
            )}
          </div>
        </section>

        {/* Agent Activity Section */}
        <section className="card mb-6">
          <h2 className="mb-3 text-lg font-semibold">Agent Activity</h2>
          <p className="text-sm text-text-muted mb-3">
            Agent execution visibility from the backend
          </p>
          <div className="space-y-2" id="agent-activity">
            {runs.length > 0 ? (
              runs.map(r => (
                <div key={r.id} className="px-2 py-1 rounded-md bg-card border border-base">
                  <div className="text-xs text-text-secondary">Scan {r.id}</div>
                  <div className="text-xs text-text-secondary">Findings: {r.stats?.total ?? 0}</div>
                </div>
              ))
            ) : (
              <div className="h-6 rounded-md bg-card border border-base">
                <span className="text-xs text-text-secondary text-center line-height-relaxed">
                  No agents active
                </span>
              </div>
            )}
          </div>
        </section>

        {/* Runs List */}
        <h2 className="mb-3 text-xl font-semibold">Runs</h2>
        <ul className="space-y-2">
          {runs.map(r => (
            <li key={r.id} className="p-3 rounded-md bg-card border border-base hover:bg-card/50 transition-colors">
              <div className="text-sm">
                <button
                  onClick={() => selectRun(r.id)}
                  className="underline underline-offset-2 hover:text-primary-accent"
                >
                  {r.id} — {r.target?.substring(0, 40) || '…'}
                </button>
              </div>
              <div className="text-xs text-text-secondary">
                {r.stats?.total ?? 0} findings
              </div>
            </li>
          ))}
          {runs.length === 0 && (
            <li className="text-center text-sm text-text-secondary py-4">
              No runs yet. Start a new scan above.
            </li>
          )}
        </ul>
      </main-content>
    </main>
  )
}

createRoot(document.getElementById('root')).render(<App />)