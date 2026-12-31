import React, { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'

const API = import.meta.env.VITE_API_BASE || '/api'
const getToken = () => localStorage.getItem('sideeye_token') || ''

async function req(path, opts = {}) {
  const res = await fetch(API + path, {
    ...opts,
    headers: { 'Content-Type': 'application/json', 'X-Sideeye-Token': getToken(), ...(opts.headers || {}) },
  })
  if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`)
  return res.json()
}

function App() {
  const [runs, setRuns] = useState([])
  const [run, setRun] = useState(null)
  const [plugins, setPlugins] = useState({ builtin_providers: [], providers: [], scanners: [] })
  const [actor, setActor] = useState(localStorage.getItem('sideeye_actor') || 'reviewer')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [tokenInput, setTokenInput] = useState(getToken())
  const [repoPath, setRepoPath] = useState('')
  const [configPath, setConfigPath] = useState('')
  const [provider, setProvider] = useState('fake')
  const [verify, setVerify] = useState('basic')
  const [scanning, setScanning] = useState(false)

  const loadPlugins = async () => {
    setPlugins(await req('/plugins'))
  }

  const refresh = async () => {
    try {
      const list = await req('/runs')
      setRuns(list)
      if (list.length && !run) setRun(await req(`/runs/${list[0].id}`))
    } catch (e) { setError(String(e)) }
  }

  useEffect(() => {
    refresh()
    loadPlugins().catch(e => setError(String(e)))
  }, [])

  const selectRun = async (id) => {
    try {
      setRun(await req(`/runs/${id}`))
    } catch (e) { setError(String(e)) }
  }

  const submitScan = async (e) => {
    e.preventDefault()
    setError('')
    setNotice('')
    if (!repoPath.trim()) { setError('repo path is required'); return }
    setScanning(true)
    try {
      const result = await req('/runs', {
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
      setError(String(err))
    } finally {
      setScanning(false)
    }
  }

  const setStatus = async (id, status) => {
    try {
      setError('')
      await req(`/findings/${id}/status`, {
        method: 'POST',
        body: JSON.stringify({ status, actor }),
      })
      await refresh()
      if (run) setRun(await req(`/runs/${run.id}`))
    } catch (e) { setError(String(e)) }
  }

  const providerOptions = [
    ...plugins.builtin_providers,
    ...plugins.providers.filter(p => p.name && !p.error).map(p => p.name),
  ]

  return (
    <main style={{ fontFamily: 'system-ui, sans-serif', maxWidth: 1100, margin: '2rem auto', padding: '0 1rem' }}>
      <h1>sideeye <small style={{ fontWeight: 400, color: '#666' }}>local-first, human-gated red team</small></h1>
      <p style={{ color: '#666' }}>Every finding below is a draft until a human approves it. Nothing is filed automatically.</p>
      {error && <p style={{ color: '#b00' }}>{error}</p>}
      {notice && <p style={{ color: '#060' }}>{notice}</p>}
      <div style={{ display: 'flex', gap: '1rem', marginBottom: '1rem', flexWrap: 'wrap' }}>
        <label>API token <input value={tokenInput} onChange={e => { setTokenInput(e.target.value); localStorage.setItem('sideeye_token', e.target.value) }} /></label>
        <label>Approver <input value={actor} onChange={e => { setActor(e.target.value); localStorage.setItem('sideeye_actor', e.target.value) }} /></label>
        <button onClick={refresh}>Refresh</button>
      </div>

      <section style={{ border: '1px solid #ddd', padding: '1rem', marginBottom: '1.5rem' }}>
        <h2 style={{ marginTop: 0 }}>New scan <small style={{ fontWeight: 400, color: '#666' }}>read-only; never files issues</small></h2>
        <form onSubmit={submitScan} style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', alignItems: 'flex-end' }}>
          <label>Repo path<br /><input size={36} value={repoPath} placeholder="/path/to/repo" onChange={e => setRepoPath(e.target.value)} /></label>
          <label>Config (optional)<br /><input size={22} value={configPath} placeholder="configs/local.yaml" onChange={e => setConfigPath(e.target.value)} /></label>
          <label>Provider<br />
            <select value={provider} onChange={e => setProvider(e.target.value)}>
              {providerOptions.map(p => <option key={p} value={p}>{p}</option>)}
            </select>
          </label>
          <label>Verify<br />
            <select value={verify} onChange={e => setVerify(e.target.value)}>
              <option value="off">off</option>
              <option value="basic">basic</option>
              <option value="llm">llm</option>
            </select>
          </label>
          <button type="submit" disabled={scanning}>{scanning ? 'Scanning…' : 'Start scan'}</button>
        </form>
      </section>

      <section style={{ marginBottom: '1.5rem' }}>
        <h2>Plugins</h2>
        <p style={{ color: '#666', marginTop: 0 }}>Third-party scanners and model providers discovered via entry points (see docs/plugin-sdk.md).</p>
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '0.5rem' }}>
          {plugins.builtin_providers.map(p => (
            <span key={p} style={{ border: '1px solid #999', borderRadius: 4, padding: '0.1rem 0.45rem', fontSize: 13 }}>provider: {p}</span>
          ))}
          {plugins.providers.filter(p => p.name && !p.error).map(p => (
            <span key={`pp-${p.entry_point}`} style={{ border: '1px solid #2a7', color: '#185', borderRadius: 4, padding: '0.1rem 0.45rem', fontSize: 13 }}>plugin provider: {p.name}</span>
          ))}
          {plugins.scanners.filter(s => s.name && !s.error).map(s => (
            <span key={`ps-${s.entry_point}`} style={{ border: '1px solid #2a7', color: '#185', borderRadius: 4, padding: '0.1rem 0.45rem', fontSize: 13 }}>plugin scanner: {s.name}</span>
          ))}
        </div>
        {[...plugins.providers, ...plugins.scanners].filter(p => p.error).map((p, i) => (
          <p key={`err-${i}`} style={{ color: '#b00', margin: '0.25rem 0' }}>plugin error ({p.entry_point}): {p.error}</p>
        ))}
        {plugins.providers.length === 0 && plugins.scanners.length === 0 && (
          <p style={{ color: '#666' }}>No third-party plugins installed.</p>
        )}
      </section>

      <h2>Runs</h2>
      <ul>
        {runs.map(r => (
          <li key={r.id}>
            <button onClick={() => selectRun(r.id)}>
              {r.id} — {r.target} — {r.stats?.total ?? 0} findings
            </button>
          </li>
        ))}
      </ul>
      {run && <>
        <h2>Findings in {run.id}</h2>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead><tr><th>Sev</th><th>Title</th><th>Location</th><th>Verification</th><th>Status</th><th>Actions</th></tr></thead>
          <tbody>
            {run.findings.map(f => (
              <tr key={f.id} style={{ borderTop: '1px solid #ddd' }}>
                <td>{f.severity}</td>
                <td>{f.title}<br /><small>{f.id} · {f.category} · {f.cwe || '-'}</small></td>
                <td><code>{f.location.path}:{f.location.line ?? ''}</code></td>
                <td>{f.verification}</td>
                <td>{f.status}</td>
                <td>
                  <button disabled={f.status === 'approved' || f.verification === 'false_positive'} onClick={() => setStatus(f.id, 'approved')}>Approve</button>{' '}
                  <button disabled={f.status === 'ignored'} onClick={() => setStatus(f.id, 'ignored')}>Ignore</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </>}
    </main>
  )
}

createRoot(document.getElementById('root')).render(<App />)
