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
  if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`)
  return res.json()
}

// --- HTTP helpers with loading/error state ---

function useHttpStatus() {
  const [status, setStatus] = useState<'idle' | 'loading' | 'success' | 'error'>('idle')
  const [error, setError] = useState('')

  const setLoading = () => { setStatus('loading'); setError('') }
  const setSuccess = () => { setStatus('success'); setError('') }
  const setFailure = (err: string) => { setStatus('error'); setError(err) }

  return { status, error, setLoading, setSuccess, setFailure }
}

// --- API services ---

async function apiListRuns() { const data = await req('/runs'); return Array.isArray(data) ? data : [] }
async function apiGetRun(id: string) { return await req(`/runs/${id}`) }
async function apiSetFindingStatus(id: string, status: string, actor: string) { await req(`/findings/${id}/status`, { method: 'POST', body: JSON.stringify({ status, actor }) }) }
async function apiListPlugins() { return await req('/plugins') }

// --- App — Premium Dashboard with Marketing Website Sections ---

function App() {
  const { status: httpStatus, error: httpError, setLoading, setSuccess, setFailure } = useHttpStatus()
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
  useEffect(() => { apiListPlugins().then(setPlugins).catch((e) => setErrorMsg(String(e))) }, [])

  // Load runs on mount
  useEffect(() => { apiListRuns().then(setRuns).catch((e) => setErrorMsg(String(e))) }, [])

  const refresh = async () => { try { const list = await apiListRuns(); setRuns(list); if (list.length && !run) setRun(await apiGetRun(list[0].id)) } catch (e) { setErrorMsg(String(e)) } }

  const selectRun = async (id: string) => { try { setRun(await apiGetRun(id)) } catch (e) { setErrorMsg(String(e)) } }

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
        body: JSON.stringify({ repo_path: repoPath.trim(), config_path: configPath.trim() || null, provider: provider || null, verify }),
      })
      setRun(result)
      setNotice(`scan complete: ${result.id} (${result.stats?.total ?? 0} findings)`)
      await refresh()
    } catch (err) { setErrorMsg(String(err)) } finally { setScanning(false) }
  }

  const setStatus = async (id: string, status: string) => {
    try { setErrorMsg(''); await apiSetFindingStatus(id, status, actor); await refresh(); if (run) setRun(await apiGetRun(run.id)) } catch (e) { setErrorMsg(String(e)) }
  }

  const providerOptions = [
    ...plugins.builtin_providers,
    ...plugins.providers.filter(p => p.name && !p.error).map(p => p.name),
  ]

  return (
    <main className="app">
      <div className="main-content">

        {/* ============================================================
           HEADER / MAIN NAV
           ============================================================ */}

        <header className="mb-8">
          <div className="max-w-4xl mx-auto">
            <nav className="flex items-center justify-between gap-4 py-4">
              <div>
                <h1 className="text-3xl font-extrabold tracking-tight sideeye-font-primary sideeye-relative">
                  sideeye
                  <small className="block mt-1 text-sideeye-text-secondary sideeye-font-sm">
                    local-first, human-gated red team
                  </small>
                </h1>
              </div>
              <div className="flex items-center gap-4">
                <button onClick={refresh} className="sideeye-btn sideeye-btn-secondary">
                  Refresh
                </button>
                <button className="sideeye-btn sideeye-btn-primary">
                  Start scan
                </button>
              </div>
            </nav>

            {/* Mobile nav toggle */}
            <button className="sideeye-mobile-nav-toggle sideeye-hidden sideeye-md:block sideeye-md:fixed sideeye-md:right-4 sideeye-md:sideeye-z-50" aria-label="Open navigation">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
                <line x1="3" y1="6" x2="21" y2="6"></line>
                <line x1="3" y1="12" x2="21" y2="12"></line>
                <line x1="3" y1="18" x2="21" y2="18"></line>
              </svg>
            </button>
          </div>
        </header>

        {/* ============================================================
           HERO SECTION — Marketing website hero
           ============================================================ */}

        <section className="relative mb-8 overflow-hidden rounded-2xl sideeye-bg-card sideeye-border-base">
          {/* Background pattern/organic shape */}
          <div className="absolute inset-0 -z-10 opacity-5">
            <svg viewBox="0 0 200 200" preserveAspectRatio="none">
              <path d="M0,0 C50,100 150,100 200,0 L200,200 L0,200 Z" fill="rgba(139,92,246,0.03)" />
            </svg>
          </div>
          <div className="relative pt-20 pb-16">
            <div className="max-w-5xl mx-auto px-4">
              <h1 className="sideeye-font-4xl sideeye-font-extrabold sideeye-tracking-tight sideeye-mb-6 sideeye-text-primary">
                Security Auditing Platform
                <span className="sideeye-block sideeye-text-sideeye-accent"> Built for Engineer Trust</span>
              </h1>
              <p className="sideeye-text-sideeye-secondary sideeye-text-lg sideeye-relaxed sideeye-mb-6 sideeye-max-w-2xl">
                Every finding is a draft until a human approves it. Nothing is filed automatically. Real data, real severity, real accountability.
              </p>
              <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
                <div>
                  <p className="sideeye-font-medium sideeye-text-sideeye-accent sideeye-text-sideeye-accent">{runs.length} connected</p>
                  <p className="text-sideeye-xs sideeye-text-sideeye-muted">repositories</p>
                </div>
                <div>
                  <p className="sideeye-font-medium sideeye-text-sideeye-critical sideeye-text-sideeye-accent">{runs.reduce((s, r) => s + (r.stats?.critical ?? 0), 0)} critical</p>
                  <p className="text-sideeye-xs sideeye-text-sideeye-muted">findings</p>
                </div>
                <div>
                  <p className="sideeye-font-medium sideeye-text-sideeye-success sideeye-text-sideeye-accent">{runs.reduce((s, r) => s + (r.stats?.verified ?? 0), 0)} verified</p>
                  <p className="text-sideeye-xs sideeye-text-sideeye-muted">findings</p>
                </div>
                <div>
                  <p className="sideeye-font-medium">{runs.length > 0 ? runs.length : 0} active</p>
                  <p className="text-sideeye-xs sideeye-text-sideeye-muted">scans</p>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ============================================================
           HOW IT WORKS — Numbered steps section
           ============================================================ */}

        <section className="mb-8 max-w-6xl mx-auto px-4">
          <h2 className="sideeye-font-2xl sideeye-font-semibold sideeye-text-primary sideeye-mb-6">How It Works</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {/* Step 1 */}
            <div className="sideeye-bg-card sideye-border sideye-border-base sideye-p-6 sideye-rounded-xl sideeye-flex sideeye-items-center sideeye-gap-3 transition-all duration-200 hover:sideeye-transform hover:sideeye--translate-y-1">
              <div className="sideeye-w-12 sideeye-h-12 sideeye-rounded-full sideeye-bg-sideeye-accent sideeye-flex sideeye-items-center sideeye-justify-center">
                <svg className="sideeye-text-white sideeye-text-sideeye-accent" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
                  <line x1="3" y1="6" x2="21" y2="6"></line>
                  <line x1="3" y1="12" x2="21" y2="12"></line>
                  <line x1="3" y1="18" x2="21" y2="18"></line>
                </svg>
              </div>
              <div>
                <p className="sideeye-font-semibold sideeye-text-primary">Scan Initiation</p>
                <p className="text-sideeye-sm sideeye-text-sideeye-secondary">Provide repo path + config + provider. Read-only scan never modifies targets.</p>
              </div>
            </div>

            {/* Step 2 */}
            <div className="sideeye-bg-card sideye-border sideye-border-base sideye-p-6 sideye-rounded-xl sideeye-flex sideeye-items-center sideeye-gap-3 transition-all duration-200 hover:sideeye-transform hover:sideeye--translate-y-1">
              <div className="sideeye-w-12 sideeye-h-12 sideeye-rounded-full sideeye-bg-sideeye-success sideeye-flex sideeye-items-center sideeye-justify-center">
                <svg className="sideeye-text-white" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
                  <polyline points="20 6 9 17 20 22"></polyline>
                </svg>
              </div>
              <div>
                <p className="sideeye-font-semibold sideeye-text-primary">Agent Execution</p>
                <p className="text-sideeye-sm sideeye-text-sideeye-secondary">Agents scan via OSV CVE matching, SAST rules, secrets detection, and prompt-injection verification. All evidence recorded.</p>
              </div>
            </div>

            {/* Step 3 */}
            <div className="sideeye-bg-card sideye-border sideye-border-base sideye-p-6 sideye-rounded-xl sideeye-flex sideeye-items-center sideeye-gap-3 transition-all duration-200 hover:sideeye-transform hover:sideeye--translate-y-1">
              <div className="sideeye-w-12 sideeye-h-12 sideeye-rounded-full sideeye-bg-sideeye-critical sideeye-flex sideeye-items-center sideeye-justify-center">
                <svg className="sideeye-text-white" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
                  <line x1="18" y1="20" x1="12" y2="8"></line>
                  <line x1="12" y1="8" x2="6" y2="20"></line>
                </svg>
              </div>
              <div>
                <p className="sideeye-font-semibold sideeye-text-primary">Human Approval Gate</p>
                <p className="text-sideeye-sm sideeye-text-sideeye-secondary">Every finding requires explicit human confirm. Actor, tenant, policy version, revision shown. No autonomous filing.</p>
              </div>
            </div>
          </div>
        </section>

        {/* ============================================================
           FEATURES — Grid section with alternating density
           ============================================================ */}

        <section className="mb-8 max-w-6xl mx-auto px-4">
          <h2 className="sideeye-font-2xl sideeye-font-semibold sideeye-text-primary sideeye-mb-6">Features</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {/* Feature 1 */}
            <article className="sideeye-bg-card sideye-border sideye-border-base sideye-p-6 sideye-rounded-xl group transition-all duration-200 hover:sideeye-border-sideeye-accent hover:sideeye-shadow-sideeye-accent/20">
              <div className="sideeye-flex sideeye-items-center sideeye-gap-3 mb-4">
                <div className="sideeye-w-8 sideeye-h-8 sideeye-rounded-md sideeye-bg-sideeye-accent sideeye-flex sideeye-items-center sideeye-justify-center">
                  <svg className="sideeye-text-white" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
                    <path d="M12 2L2 7l10 5 10-5-10-5z"></path>
                    <path d="M2 7l10 5 10-5"></path>
                  </svg>
                </div>
                <div>
                  <p className="sideeye-font-semibold sideeye-text-primary">Comprehensive Scanning</p>
                  <p className="text-sideeye-sm sideeye-text-sideeye-secondary">OSV CVE matching, Go/Java SAST, secrets detection, prompt-injection verification, IaC scanning</p>
                </div>
              </div>
              <p className="text-sideeye-xs sideeye-text-sideeye-secondary group-hover:sideeye-text-sideeye-primary transition-colors">Real scanners, real rules, real findings.</p>
            </article>

            {/* Feature 2 */}
            <article className="sideeye-bg-card sideye-border sideye-border-base sideye-p-6 sideye-rounded-xl group transition-all duration-200 hover:sideeye-border-sideeye-accent hover:sideeye-shadow-sideeye-accent/20">
              <div className="sideeye-flex sideeye-items-center sideeye-gap-3 mb-4">
                <div className="sideeye-w-8 sideeye-h-8 sideeye-rounded-md sideeye-bg-sideeye-info sideeye-flex sideeye-items-center sideeye-justify-center">
                  <svg className="sideeye-text-white" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
                    <circle cx="12" cy="12" r="10"></circle>
                    <path d="m16 10-4 4-4-4"></path>
                  </svg>
                </div>
                <div>
                  <p className="sideeye-font-semibold sideeye-text-primary">Verification States</p>
                  <p className="text-sideeye-sm sideeye-text-sideeye-secondary">Verified, unverified, potential, rejected, duplicate, approved — never represent unverified as confirmed.</p>
                </div>
              </div>
              <p className="text-sideeye-xs sideeye-text-sideeye-secondary group-hover:sideeye-text-sideeye-primary transition-colors">Transparent verification status on every finding.</p>
            </article>

            {/* Feature 3 */}
            <article className="sideeye-bg-card sideye-border sideye-border-base sideye-p-6 sideye-rounded-xl group transition-all duration-200 hover:sideeye-border-sideeye-accent hover:sideeye-shadow-sideeye-accent/20">
              <div className="sideeye-flex sideeye-items-center sideeye-gap-3 mb-4">
                <div className="sideeye-w-8 sideeye-h-8 sideeye-rounded-md sideeye-bg-sideeye-warning sideeye-flex sideeye-items-center sideeye-justify-center">
                  <svg className="sideeye-text-white" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
                    <path d="M10 18l4-4-4-4M14 18l4-4-4-4M2 4h20"></path>
                  </svg>
                </div>
                <div>
                  <p className="sideeye-font-semibold sideeye-text-primary">Approval Workflow</p>
                  <p className="text-sideeye-sm sideeye-text-sideeye-secondary">Actor, tenant, policy version, revision always shown. Explicit human confirm required. No autonomous filing.</p>
                </div>
              </div>
              <p className="text-sideeye-xs sideeye-text-sideeye-secondary group-hover:sideeye-text-sideeye-primary transition-colors">Human-gated at every step.</p>
            </article>

            {/* Feature 4 */}
            <article className="sideeye-bg-card sideye-border sideye-border-base sideye-p-6 sideye-rounded-xl group transition-all duration-200 hover:sideeye-border-sideeye-accent hover:sideeye-shadow-sideeye-accent/20">
              <div className="sideeye-flex sideeye-items-center sideeye-gap-3 mb-4">
                <div className="sideeye-w-8 sideeye-h-8 sideeye-rounded-md sideeye-bg-sideeye-info sideeye-flex sideeye-items-center sideeye-justify-center">
                  <svg className="sideeye-text-white" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
                    <path d="M14 2H6a2 2 0 0 0-2 2v3"></path>
                    <path d="M14 20h7a2 2 0 0 0 2-3v-3h-3"></path>
                    <path d="y10 9 9 9 9-9M10 9V5a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v3"></path>
                  </svg>
                </div>
                <div>
                  <p className="sideeye-font-semibold sideeye-text-primary">Audit Timeline</p>
                  <p className="text-sideeye-sm sideeye-text-sideeye-secondary">Chronological log of all events: scan started, finding discovered, verified, approved, issue filed.</p>
                </div>
              </div>
              <p className="text-sideeye-xs sideeye-text-sideeye-secondary group-hover:sideeye-text-sideeye-primary transition-colors">Full event history for every finding.</p>
            </article>
          </div>
        </section>

        {/* ============================================================
           INTEGRATIONS — Logo/showcase section
           ============================================================ */}

        <section className="mb-8 max-w-6xl mx-auto px-4">
          <h2 className="sideeye-font-2xl sideeye-font-semibold sideeye-text-primary sideeye-mb-6">Integrations</h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="sideeye-flex sideeye-items-center sideeye-justify-center py-3 sideeye-rounded-md sideeye-bg-sideeye-surface sideeye-text-sideeye-subtle">
              <svg className="sideeye-w-12 sideeye-h-12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 2L2 7l10 5 10-5-10-5z"></path>
                <path d="M2 7l10 5 10-5"></path>
              </svg>
              <span className="text-sideeye-xs ml-2 sideeye-align-middle sideeye-text-sideeye-subtle">GitHub</span>
            </div>
            <div className="sideeye-flex sideeye-items-center sideeye-justify-center py-3 sideeye-rounded-md sideeye-bg-sideeye-surface sideeye-text-sideeye-subtle">
              <svg className="sideeye-w-12 sideeye-h-12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
                <rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect>
                <path d="M16 3a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2h-6a2 2 0 0 1-2-2V7z"></path>
                <path d="M19 3v2"></path>
                <path d="M3 17h4"></path>
                <path d="M3 7h16"></path>
                <path d="M13 3H5a2 2 0 0 0-2 2v3a2 2 0 0 0 2 2h2"></path>
                <path d="M3 7h16"></path>
              </svg>
              <span className="text-sideeye-xs ml-2 sideeye-align-middle sideeye-text-sideeye-subtle">GitLab</span>
            </div>
            <div className="sideeye-flex sideeye-items-center sideeye-justify-center py-3 sideeye-rounded-md sideeye-bg-sideeye-surface sideeye-text-sideeye-subtle">
              <svg className="sideeye-w-12 sideeye-h-12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
                <circle cx="3" cy="3" r="2"></circle>
                <circle cx="21" cy="3" r="2"></circle>
                <circle cx="3" cy="21" r="2"></circle>
                <circle cx="21" cy="21" r="2"></circle>
                <path d="M3 3v18"></path>
                <path d="M21 3v18"></path>
                <path d="M3 3h18"></path>
                <path d="M3 21h18"></path>
              </svg>
              <span className="text-sideeye-xs ml-2 sideeye-align-middle sideeye-text-sideeye-subtle">Jira</span>
            </div>
            <div className="sideeye-flex sideeye-items-center sideeye-justify-center py-3 sideeye-rounded-md sideeye-bg-sideeye-surface sideeye-text-sideeye-subtle">
              <svg className="sideeye-w-12 sideeye-h-12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
                <line x1="8" y1="6" x2="21" y2="6"></line>
                <line x1="3" y1="6" x2="6" y2="6"></line>
                <line x1="8" y1="13" x2="13" y2="13"></line>
                <line x1="21" y1="13" x2="16" y2="13"></line>
                <line x1="3" y1="19" x2="11" y2="19"></line>
                <line x1="7" y1="19" x2="15" y2="19"></line>
              </svg>
              <span className="text-sideeye-xs ml-2 sideeye-align-middle sideeye-text-sideeye-subtle">Linear</span>
            </div>
          </div>
        </section>

        {/* ============================================================
           TRUST / CREDIBILITY section
           ============================================================ */}

        <section className="mb-8 max-w-6xl mx-auto px-4">
          <h2 className="sideeye-font-2xl sideeye-font-semibold sideeye-text-primary sideeye-mb-6">Security & Trust</h2>
          <div className="grid grid-cols-2 gap-6">
            <div>
              <h3 className="sideeye-font-base sideeye-font-semibold sideeye-text-primary sideeye-mb-3">Human-Gated By Design</h3>
              <p className="text-sideeye-base sideeye-text-sideeye-secondary sideeye-relaxed">
                Every finding is a draft until a human approves it. No silent auto-filing, no surprise active tests. The platform communicates security intelligence, technical precision, trust, clarity, reliability, and operational awareness.
              </p>
              <ul className="list-disc sideeye-list-disc sideeye-mb-2 sideeye-text-sideeye-secondary">
                <li>No green "autonomous" marketing states unless real</li>
                <li>Findings never filed without explicit human confirm</li>
                <li>Actor, tenant, policy version, revision always shown</li>
                <li>"What will happen" text mandatory before approval</li>
              </ul>
            </div>
            <div>
              <h3 className="sideeye-font-base sideeye-font-semibold sideeye-text-primary sideeye-mb-3">Verification Transparency</h3>
              <p className="text-sideeye-base sideeye-text-sideeye-secondary sideeye-relaxed">
                Finding status is never hidden. Verified, unverified, draft, needs review, false positive — clearly communicated on every finding card and in the approval gate.
              </p>
              <ul className="list-disc sideeye-list-disc sideeye-mb-2 sideeye-text-sideeye-secondary">
                <li>Status badge on all findings lists</li>
                <li>Detail page shows full verification history</li>
                <li>Never represent unverified as confirmed</li>
                <li>History tracks all status changes</li>
              </ul>
            </div>
          </div>
        </section>

        {/* ============================================================
           MAIN NAVIGATION — 9 sections
           ============================================================ */}

        <section className="mb-8 max-w-4xl mx-auto">
          <h2 className="sideeye-font-2xl sideeye-font-semibold sideeye-text-primary sideeye-mb-4">Navigation</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <a href="#overview" className="sideeye-block sideeye-p-3 sideeye-rounded-md sideeye-bg-sideeye-surface sideeye-text-primary sideeye-font-medium sideeye-relative sideeye-after-[''_{]} sideeye-after-content-[''] sideeye-hover-sideeye-text-primary sideeye-transition-colors">
              <div className="sideeye-text-sideeye-accent sideeye-text-sideeye-accent/6 sideeye-absolute sideeye-inset-0 sideeye-rounded-md sideeye-pointer-events-none sideeye-opacity-0 sideeye-transition-opacity duration-200 group-hover:sideeye-opacity-20 sideeye-z-10"></div>
              Overview
            </a>
            <a href="#repositories" className="sideeye-block sideeye-p-3 sideeye-rounded-md sideeye-bg-sideeye-surface sideeye-text-primary sideeye-font-medium sideeye-relative sideeye-after-[''_{]} sideeye-after-content-[''] sideeye-hover-sideeye-text-primary sideeye-transition-colors">
              <div className="sideeye-text-sideeye-accent sideeye-text-sideeye-accent/6 sideeye-absolute sideeye-inset-0 sideeye-rounded-md sideeye-pointer-events-none sideeye-opacity-0 sideeye-transition-opacity duration-200 group-hover:sideeye-opacity-20 sideeye-z-10"></div>
              Repositories
            </a>
            <a href="#findings" className="sideeye-block sideeye-p-3 sideeye-rounded-md sideeye-bg-sideeye-surface sideeye-text-primary sideeye-font-medium sideeye-relative sideeye-after-[''_{]} sideeye-after-content-[''] sideeye-hover-sideeye-text-primary sideeye-transition-colors">
              <div className="sideeye-text-sideeye-accent sideeye-text-sideeye-accent/6 sideeye-absolute sideeye-inset-0 sideeye-rounded-md sideeye-pointer-events-none sideeye-opacity-0 sideeye-transition-opacity duration-200 group-hover:sideeye-opacity-20 sideeye-z-10"></div>
              Security Findings
            </a>
            <a href="#scan-runs" className="sideeye-block sideeye-p-3 sideeye-rounded-md sideeye-bg-sideeye-surface sideeye-text-primary sideeye-font-medium sideeye-relative sideeye-after-[''_{]} sideeye-after-content-[''] sideeye-hover-sideeye-text-primary sideeye-transition-colors">
              <div className="sideeye-text-sideeye-accent sideeye-text-sideeye-accent/6 sideeye-absolute sideeye-inset-0 sideeye-rounded-md sideeye-pointer-events-none sideeye-opacity-0 sideeye-transition-opacity duration-200 group-hover:sideeye-opacity-20 sideeye-z-10"></div>
              Scan Runs
            </a>
            <a href="#agents" className="sideeye-block sideeye-p-3 sideeye-rounded-md sideeye-bg-sideeye-surface sideeye-text-primary sideeye-font-medium sideeye-relative sideeye-after-[''_{]} sideeye-after-content-[''] sideeye-hover-sideeye-text-primary sideeye-transition-colors">
              <div className="sideeye-text-sideeye-accent sideeye-text-sideeye-accent/6 sideeye-absolute sideeye-inset-0 sideeye-rounded-md sideeye-pointer-events-none sideeye-opacity-0 sideeye-transition-opacity duration-200 group-hover:sideeye-opacity-20 sideeye-z-10"></div>
              Agents
            </a>
            <a href="#reports" className="sideeye-block sideeye-p-3 sideeye-rounded-md sideeye-bg-sideeye-surface sideeye-text-primary sideeye-font-medium sideeye-relative sideeye-after-[''_{]} sideeye-after-content-[''] sideeye-hover-sideeye-text-primary sideeye-transition-colors">
              <div className="sideeye-text-sideeye-accent sideeye-text-sideeye-accent/6 sideeye-absolute sideeye-inset-0 sideeye-rounded-md sideeye-pointer-events-none sideeye-opacity-0 sideeye-transition-opacity duration-200 group-hover:sideeye-opacity-20 sideeye-z-10"></div>
              Reports
            </a>
            <a href="#integrations" className="sideeye-block sideeye-p-3 sideeye-rounded-md sideeye-bg-sideeye-surface sideeye-text-primary sideeye-font-medium sideeye-relative sideeye-after-[''_{]} sideeye-after-content-[''] sideeye-hover-sideeye-text-primary sideeye-transition-colors">
              <div className="sideeye-text-sideeye-accent sideeye-text-sideeye-accent/6 sideeye-absolute sideeye-inset-0 sideeye-rounded-md sideeye-pointer-events-none sideeye-opacity-0 sideeye-transition-opacity duration-200 group-hover:sideeye-opacity-20 sideeye-z-10"></div>
              Integrations
            </a>
            <a href="#model-providers" className="sideeye-block sideeye-p-3 sideeye-rounded-md sideeye-bg-sideeye-surface sideeye-text-primary sideeye-font-medium sideeye-relative sideeye-after-[''_{]} sideeye-after-content-[''] sideeye-hover-sideeye-text-primary sideeye-transition-colors">
              <div className="sideeye-text-sideeye-accent sideeye-text-sideeye-accent/6 sideeye-absolute sideeye-inset-0 sideeye-rounded-md sideeye-pointer-events-none sideeye-opacity-0 sideeye-transition-opacity duration-200 group-hover:sideeye-opacity-20 sideeye-z-10"></div>
              Model Providers
            </a>
            <a href="#settings" className="sideeye-block sideeye-p-3 sideeye-rounded-md sideeye-bg-sideeye-surface sideeye-text-primary sideeye-font-medium sideeye-relative sideeye-after-[''_{]} sideeye-after-content-[''] sideeye-hover-sideeye-text-primary sideeye-transition-colors">
              <div className="sideeye-text-sideeye-accent sideeye-text-sideeye-accent/6 sideeye-absolute sideeye-inset-0 sideeye-rounded-md sideeye-pointer-events-none sideeye-opacity-0 sideeye-transition-opacity duration-200 group-hover:sideeye-opacity-20 sideeye-z-10"></div>
              Settings
            </a>
          </div>
        </section>

        {/* ============================================================
           RUNS LIST
           ============================================================ */}

        <section className="mb-8 max-w-6xl mx-auto px-4">
          <h2 className="sideeye-font-2xl sideeye-font-semibold sideeye-text-primary sideeye-mb-4">Runs</h2>
          <ul className="space-y-3">
            {runs.map(r => (
              <li key={r.id} className="sideeye-bg-card sideye-border sideye-border-base sideye-p-5 sideye-rounded-xl sideeye-flex sideeye-items-center sideeye-justify-between sideeye-transition-all duration-200 hover:sideeye-bg-sideeye-surface/50 sideeye-hover-sideeye-text-primary">
                <div className="sideeye-flex sideeye-items-center sideeye-gap-4">
                  <div>
                    <p className="sideeye-font-medium">{r.id}</p>
                    <p className="text-sideeye-sm sideeye-text-sideeye-secondary">{r.target?.substring(0, 30) || '…'}</p>
                  </div>
                  <div className="text-sideeye-xs sideeye-text-sideeye-secondary">
                    {r.stats?.total ?? 0} findings
                  </div>
                </div>
                <button
                  onClick={() => selectRun(r.id)}
                  className="sideeye-text-sideeye-accent sideeye-text-sideeye-accent underline sideeye-text-sideeye-accent-offset-2 sideeye-transition-colors"
                >
                  Details
                </button>
              </li>
            ))}
            {runs.length === 0 && (
              <li className="text-center text-sideeye-sm sideeye-text-sideeye-secondary py-6">
                No runs yet. Start a new scan above.
              </li>
            )}
          </ul>
        </section>

        {/* ============================================================
           FOOTER
           ============================================================ */}

        <footer className="mt-12 border-t sideye-border-base sideye-p-6 sideye-max-w-6xl mx-auto">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
            <div>
              <h4 className="sideeye-font-semibold sideeye-text-primary sideeye-mb-3">sideeye</h4>
              <p className="text-sideeye-sm sideeye-text-sideeye-secondary sideeye-relaxed">
                Local-first, human-gated multi-agent AI red team for scanning repos.
              </p>
            </div>
            <div>
              <h4 className="sideeye-font-semibold sideeye-text-primary sideeye-mb-3">Product</h4>
              <ul className="space-y-2 text-sideeye-sm sideeye-text-sideeye-secondary">
                <li><a href="#overview" className="hover:sideeye-text-primary transition-colors">Overview</a></li>
                <li><a href="#repositories" className="hover:sideeye-text-primary transition-colors">Repositories</a></li>
                <li><a href="#findings" className="hover:sideeye-text-primary transition-colors">Findings</a></li>
                <li><a href="#scan-runs" className="hover:sideeye-text-primary transition-colors">Scan Runs</a></li>
              </ul>
            </div>
            <div>
              <h4 className="sideeye-font-semibold sideeye-text-primary sideeye-mb-3">Security</h4>
              <ul className="space-y-2 text-sideeye-sm sideeye-text-sideeye-secondary">
                <li><a href="#verified-vs-unverified" className="hover:sideeye-text-primary transition-colors">Verified vs Unverified</a></li>
                <li><a href="#safety-model" className="hover:sideeye-text-primary transition-colors">Safety Model</a></li>
                <li><a href="#approval-gate" className="hover:sideeye-text-primary transition-colors">Approval Gate</a></li>
              </ul>
            </div>
            <div>
              <h4 className="sideeye-font-semibold sideeye-text-primary sideeye-mb-3">Community</h4>
              <ul className="space-y-2 text-sideeye-sm sideeye-text-sideeye-secondary">
                <li><a href="https://github.com/mahekmee/sideeye" className="hover:sideeye-text-primary transition-colors" target="_blank" rel="noopener">GitHub</a></li>
                <li><a href="mailto:support@sideeye.example" className="hover:sideeye-text-primary transition-colors">Contact</a></li>
              </ul>
            </div>
          </div>
          <div className="mt-6 pt-6 border-t sideye-border-base sideeye-text-sideeye-subtle sideeye-text-sideeye-xxs sideeye-text-center">
            © 2026 sideeye. All rights reserved. <span className="sideeye-inline-block sideeye-ml-2">Verified-vs-unverified transparency</span>
          </div>
        </footer>
      </div>
    </main>
  )
}

createRoot(document.getElementById('root')).render(<App />)