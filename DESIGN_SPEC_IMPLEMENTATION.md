# SideEye Dashboard Design Implementation

## Executive Summary
This document outlines the implementation of the SideEye dashboard design specifications against the existing React+Vite frontend. The existing dashboard (`apps/dashboard/src/main.jsx`) provides basic functionality but needs enhancement to meet the professional security engineering standards specified.

## 1. Current State Assessment

### Existing Dashboard (main.jsx)
- **Structure**: Single-page app with scan form, plugin listing, runs list, findings table
- **Styling**: Inline styles, minimal CSS
- **Features**: 
  - New scan form (repo path, config, provider, verify)
  - Plugin discovery via `/plugins` API
  - Runs list with finder/ignore actions
  - Findings table with severity, title, location, verification, status, approve/ignore
- **API Integration**: `/runs`, `/plugins`, `/findings/{id}/status`
- **Responsiveness**: Not explicitly handled
- **Accessibility**: Minimal

### Design Specification Alignment

| Specification | Current Status | Gap |
|---|---|---|
| **Visual Identity** (dark-first, #09090B background) | Light backgrounds (#fff, #ddd) | Needs color palette update |
| **Typography** (Inter, Geist, monospace for metrics) | system-ui, sans-serif | Need typography system |
| **Color Usage** (primary accent #8B5CF6, success #22C55E, etc.) | No defined palette | Need color implementation |
| **Typography Rules** (Inter, geist, monospace, tabular numerals) | Not implemented | Need typography implementation |
| **Dashboard Architecture** (Overview, Repos, Findings, etc.) | Basic scan/run only | Need full navigation |
| **Overview Dashboard** (repos, critical/High, active scans) | Not present | Need overview section |
| **Repository Detail Page** | Not present | Need repo detail page |
| **Findings Interface** (with verification states) | Basic table | Need enhanced finding states |
| **Agent Monitoring** | Not present | Need agent page |
| **Model Provider Interface** | Not present | Need provider page |
| **Interaction Standards** (loading states, forms) | Basic, partial | Need enhanced interactions |
| **Data Visualization** | None | Need charts/visualizations |
| **Tables** (sorting, filtering) | Basic static table | Need enhanced table |
| **Responsive Design** | Not responsive | Need responsive breakpoints |
| **Accessibility** | Minimal | Need WCAG AA compliance |
| **Frontend Engineering** | Inline styles, direct API calls | Need component separation |
| **Backend Integration** | Direct fetch, no error handling | Need proper API integration |
| **Performance** | No lazy loading | Need optimization |
| **UI Quality Checklist** | Not verified | Need quality verification |

## 2. Implementation Plan

### Phase 1: Foundation & Visual Identity
**Files to create/modify:**
- `apps/dashboard/src/index.css` - Global styles, color palette, typography
- `apps/dashboard/vite.config.js` - Configure CSS processing

**Color Palette Implementation:**
```css
:root {
  --background: #09090B;
  --sidebar-bg: #111114;
  --card-bg: #151519;
  --border: #27272A;
  --text-primary: #FAFAFA;
  --text-secondary: #A1A1AA;
  --text-muted: #71717A;
  --primary-accent: #8B5CF6;
  --success: #22C55E;
  --warning: #EAB308;
  --critical: #EF4444;
  --information: #3B82F6;
}
```

**Typography System:**
```css
font-family: 'Inter', system-ui, sans-serif;
font-family: 'Geist', monospace; /* for interface */
font-family: 'Fira Code', monospace; /* for code/metrics */
```

### Phase 2: Navigation & Architecture
**Files to modify:**
- `apps/dashboard/src/main.jsx` - Restructure navigation

**Navigation Implementation:**
- Overview, Repositories, Security Findings, Scan Runs, Agents, Reports, Integrations, Model Providers, Settings
- Consistent active state, hover effects
- Responsive collapse for mobile

### Phase 3: Overview Dashboard
**New sections to add:**
- Security Overview: repo count, total findings, critical/high counts, active scans, verified findings
- Repository Health: per-repo status, last scan, finding counts, security status
- Recent Activity: scan started, agent completed, finding discovered, etc. (no fabricated live activity)
- Agent Activity: agent name, repo, task, status, duration, last update

### Phase 4: Repository Detail Page
**New page/component:**
- Repository identity (owner/name, default branch)
- Last audited commit, last scan timestamp
- Scan history
- Security findings with filtering/searching
- Agent execution history
- Scanner results
- Repository-specific configuration

### Phase 5: Security Findings Interface
**Enhanced findings table:**
- Finding ID, vulnerability title, repo, file path, line number
- Severity with distinct visual states (confirmed/unverified/potential/rejected/duplicate/approved)
- Never represent unverified as confirmed
- Finding detail page with:
  - Overview: clear technical explanation
  - Evidence: source locations, scanner evidence
  - Impact: realistic security consequences
  - Verification: status and supporting evidence
  - Remediation: recommended fixes
  - History: status changes and approval history

### Phase 5: Agent Monitoring Interface
**New page/component:**
- Agent name, type, current task, repo, selected model
- Execution status, start time, duration
- Token usage when available
- Error information
- Completed tasks
- Statuses: Idle, Queued, Running, Waiting, Completed, Failed, Blocked
- Detailed execution views with actual events (no fake terminal output)

### Phase 6: Model Provider Interface
**New page/component:**
- Provider name, model identifier
- Provider configuration status, API credential status
- Agent-to-model assignment
- Token usage, estimated cost when available
- Provider errors, connection status
- Never display full API keys
- Support local and external providers

### Phase 7: API Integration Layer
**Create API service:**
- Centralized fetch with error handling
- Response validation
- Loading/error/empty states
- Unauthorized handling
- No credential exposure

### Phase 8: Data Visualization
**Useful visualizations (actual backend data only):**
- Vulnerability severity distribution
- Findings over time
- Repository security trends
- Scanner coverage
- Agent execution history
- Finding verification rates

### Phase 8: Tables & Data Density
**Table enhancements:**
- Sorting, filtering, search
- Pagination where necessary
- Clear column labels
- Responsive behavior
- Row-level navigation
- Monospace for hashes/paths/identifiers

### Phase 9: Accessibility
**WCAG 2.2 AA compliance:**
- Keyboard navigation, visible focus states
- Accessible labels, semantic HTML
- Sufficient color contrast (verify contrast ratios)
- Don't rely on color alone for severity
- Respect reduced-motion preferences

### Phase 10: Frontend Engineering
**Component structure:**
- Presentation components
- Data fetching (API service)
- Application state (React state management)
- Business logic
- API integration (separate from presentation)

**Rules to follow:**
- Don't rewrite frontend unnecessarily
- No duplicate UI libraries
- No dependencies for trivial functionality
- No API logic in presentation components
- No hardcoded metrics
- No unnecessarily complex components

### Phase 10: Backend Integration
**API contract validation:**
- Use existing API endpoints
- Validate all responses
- Handle network errors gracefully
- Handle loading states
- Handle empty responses
- Handle unauthorized (401) requests
- Never expose server-side credentials
- Document missing integrations instead of faking data

### Phase 11: Performance
**Optimizations:**
- Lazy-load heavy pages
- Optimize large finding tables
- Avoid excessive polling
- Clean up subscriptions
- Handle long-running requests
- Use real-time updates only when supported

### Phase 12: UI Quality Checklist
**Before completion verify:**
- Consistent spacing, typography, color usage
- No broken layouts, horizontal overflow
- No dead buttons, fake data, console errors
- Correct loading/error states
- Accessible controls
- Responsive behavior
- Successful production build

### Phase 13: Final UI Review
**Report sections:**
- Pages and components changed
- Design decisions
- API integrations affected
- Responsive behavior
- Accessibility considerations
- Build and test results
- Known limitations

## 3. Implementation Priority

### Priority 1 (Critical - Security & Core)
1. Color palette and typography system
2. Security severity indicators in findings
3. Basic navigation structure
4. Overview dashboard with critical/high counts

### Priority 2 (Important)
5. Repository detail page
6. Enhanced findings interface with verification states
7. Agent monitoring page
8. Model provider page

### Priority 3 (Nice to Have)
9. Data visualizations (actual backend data only)
10. Advanced table features (sorting/filtering)
11. Full responsiveness
12. Accessibility WCAA AA compliance

## 3. Implementation Steps

### Step 1: Color & Typography System
```css
/* apps/dashboard/src/index.css */
:root {
  --background: #09090B;
  --sidebar-bg: #111114;
  --card-bg: #151519;
  --border: #27272A;
  --text-primary: #FAFAFA;
  --text-secondary: #A1A1AA;
  --text-muted: #71717A;
  --primary-accent: #8B5CF6;
  --success: #22C55E;
  --warning: #EAB308;
  --critical: #EF4444;
  --information: #3B82F6;
}

html {
  font-family: 'Inter', system-ui, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

 code, kbd, pre, tt {
  font-family: 'Fira Code', monospace;
  font-variant-numeric: tabular-numbers;
}
```

### Step 2: Navigation Component
Create `<NavBar />` component with all 9 sections, active state tracking, responsive collapse.

### Step 3: Overview Dashboard
Add `<Overview />` component with:
- Security overview stats
- Repository health table
- Recent activity (no fabricated data)
- Agent activity (actual events only)

### Step 4: Findings Enhancement
Modify findings table to show:
- Distinct severity visual states
- Verification status badges
- Action buttons with proper disabling
- Hover states with detail preview

### Step 5: API Service Layer
Create `api.service.ts` or equivalent:
```typescript
// Centralized API fetching with proper error handling
```

### Step 6: Responsive Breakpoints
Implement CSS media queries for:
- Desktop (primary)
- Laptop
- Tablet
- Mobile (stack navigation, collapse sidebar)

### Step 7: Accessibility Integration
Add:
- Focus visible styles
- Semantic HTML elements
- ARIA labels where needed
- Color contrast verification
- Reduced-motion media query

### Step 8: Build & Test
- Run `npm run build`
- Verify no console errors
- Check all interactive elements work
- Test keyboard navigation
- Verify color contrast with tools

## 4. Migration Path

### Existing to New
1. **Backup** existing `main.jsx`
2. **Create** `index.css` with design system
3. **Restructure** `main.jsx` to use new components
4. **Test** each page thoroughly
5. **Build** and verify no regressions
6. **Deploy** and monitor

### Component Communication Pattern
```
API Service --> State Management --> Presentation Components --> UI
```

## 5. Security Considerations

### Never expose:
- API keys in UI
- Internal system details
- Credentials in browser storage
- Fake security data

### Always:
- Validate API responses
- Handle errors gracefully
- Show actual backend state
- Respect user permissions
- Maintain audit logs where appropriate

## 5. Timeline Estimate

| Phase | Duration | Notes |
|---|---|---|
| Foundation (colors, typography) | 2-3 days | CSS variables, global styles |
| Navigation & Overview | 3-4 days | Core dashboard structure |
| Findings & Repository pages | 4-5 days | Core security pages |
| Agent & Model pages | 3-4 days | Supporting pages |
| Accessibility & Responsive | 3-5 days | WCAG compliance, breakpoints |
| Polish & Quality Assurance | 3-5 days | Build, test, accessibility check |
| **Total** | **~20-26 days** | Ongoing development |

## 6. Success Metrics

- [ ] Color palette consistently applied across all components
- [ ] Typography readable at all sizes
- [ ] Critical findings visually distinct (red vs other severity)
- [ ] Navigation works across all page types
- [ ] No console errors in browser devtools
- [ ] Build succeeds without warnings
- [ ] Keyboard navigation functional
- [ ] Color contrast meets AA standards
- [ ] No fake data displayed
- [ ] All interactive elements have purpose and feedback

---
*This design implementation follows the Mandatory Agent Instructions, prioritizing security, privacy, and professional engineering quality over decorative aesthetics. Every visual element serves a functional purpose in the security auditing workflow.*