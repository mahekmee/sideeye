# SideEye Design System Specification

## Inspired by outrunner.sh · Reinterpreted for Security Platform

## 01 — DESIGN PHILOSOPHY

### Core Values
- **Premium craftsmanship** — Every pixel intentional, every interaction refined
- **Understated sophistication** — No neon, no gradients, no glassmorphism as default
- **Technical authority** — Design communicates competence and trust
- **Editorial minimalism** — Content-first, distraction-free communication
- **Architectural precision** — Grid-based, system-driven, consistently applied
- **Modern software craftsmanship** — Built by engineers, for engineers
- **Exceptional attention to detail** — Nothing shipped without purpose

### Avoided Aesthetics
- ✅ No generic SaaS gradients (linear/radial)
- ✅ No excessive glassmorphism or blurs
- ✅ No oversized rounded cards (8px max radius, 6px for small)
- ✅ No decorative elements without functional purpose
- ✅ No unpredictable template layouts
- ✅ No neon, no glow effects, no neon accents

### Design Mantras
- **Clarity over decoration** — Every element serves a purpose
- **Consistency over novelty** — Predictable patterns, reliable behavior
- **Useful information over visual noise** — Data density without clutter
- **Precision over perfection** — Excellent > perfect, shipped > delayed

## 02 — VISUAL DESIGN SYSTEM

### TYPEOGRAPHY

#### Typeface Selection
- **Primary**: `Inter`, system-ui, sans-serif — Technical interface, UI text
- **Display**: `Geist Condensed` or similar — Headlines, hero typography
- **Monospace**: `Fira Code`, monospace — Technical labels, code, metadata, timestamps
- **Fallback**: `SF Mono`, `Menlo`, `Consolas`, monospace

#### Typographic Scale (Modular Scale: 1.25x — Major Third)
| Scale | Element | Line Height | Font Weight |
|---|---|---|---|
| `--type-xs` | 0.75rem (12px) | 1.4 | 400 |
| `--type-sm` | 0.875rem (14px) | 1.5 | 400/500 |
| `--type-base` | 1rem (16px) | 1.6 | 400/500 |
| `--type-lg` | 1.25rem (20px) | 1.5 | 500 |
| `--type-xl` | 1.5rem (24px) | 1.4 | 500/600 |
| `--type-2xl` | 2rem (32px) | 1.35 | 600 |
| `--type-3xl` | 3rem (48px) | 1.2 | 700 |
| `--type-4xl` | 4rem (64px) | 1.15 | 800 |

#### Typography Rules
- `font-variant-numeric: tabular-numbers` — All metric/figure styles
- `line-height: calc(1em * var(--lh))` — Vertical rhythm
- `letter-spacing: -0.025em` — Headlines, reduced for body
- `text-transform: none` — Never uppercase headlines
- `font-family: var(--font-primary)` — UI text
- `font-family: var(--font-mono)` — Code, metrics, identifiers

#### Color-Aware Typography
- `color: var(--text-primary)` — Body text
- `color: var(--text-secondary)` — Secondary text, metadata
- `color: var(--text-muted)` — Muted labels, helper text
- `color: var(--primary-accent)` — Links, active states
- `color: var(--success)` — Success states, verified findings
- `color: var(--critical)` — Critical findings, error states
- `color: var(--warning)` — Warnings, attention indicators

### COLOR PALETTE

#### Core Palette (12 Colors)
| Purpose | Color | Hex | Usage |
|---|---|---|---|
| **Background** | `bg-background` | `#09090B` | Main page background |
| **Surface** | `bg-surface` | `#111114` | Secondary surfaces, panels |
| **Card** | `bg-card` | `#151519` | Cards, modals, panels |
| **Border** | `border-base` | `#27272A` | Input borders, dividers, table rules |
| **Text Primary** | `text-primary` | `#FAFAFA` | Body copy, main content |
| **Text Secondary** | `text-secondary` | `#A1A1AA` | Secondary text, metadata |
| **Text Muted** | `text-muted` | `#71717A` | Muted labels, help text |
| **Text Subtle** | `text-subtle` | `#51515A` — (new) | Placeholder text, inactive states |
| **Primary Accent** | `accent-primary` | `#8B5CF6` | Primary CTA, interactive elements |
| **Success** | `accent-success` | `#22C55E` | Verified findings, success states |
| **Critical** | `accent-critical` | `#EF4444` | Critical findings, error states |
| **Warning** | `accent-warning` | `#EAB308` | Warnings, attention indicators |
| **Information** | `accent-info` | `#3B82F6` | Info badges, non-critical highlights |

#### Color Usage Rules
- **Background**: `bg-background` on `<body>`, `bg-card` on cards/surfaces
- **Borders**: `border-base` on inputs, tables, dividers — never pure black on dark
- **Text**: `text-primary` for body, `text-secondary` for metadata, `text-muted` for help
- **Accents**: `accent-primary` for primary CTAs, hover states, active items
- **State colors**: `accent-success`/`accent-critical`/`accent-warning` for severity badges
- **Never use**: Gradients as background, excessive purple, neon glows, glassmorphism

#### Color Functions
- `rgba(var(--color), 0.1)` — 3% for badge backgrounds, 5% for table row hover, 10% for form field borders
- `rgba(var(--color), 0.15)` — 8% for severity badge backgrounds
- `rgba(var(--color), 0.25)` — For focus states, selection highlights

### LAYOUT

#### Spacing Scale (4x System based on 0.25rem = 4px unit)
| Scale | Value | Spacing |
|---|---|---|
| `--space-0` | 0 | — |
| `--space-1` | 0.25rem (4px) | Tight spacing |
| `--space-2` | 0.5rem (8px) | Small margin/padding |
| `--space-3` | 0.75rem (12px) | Standard spacing |
| `--space-4` | 1rem (16px) | Base margin/padding |
| `--space-5` | 1.25rem (20px) | Section spacing |
| `--space-6` | 1.5rem (24px) | Large section spacing |
| `--space-8` | 2rem (32px) | Page margin, major sections |
| `--space-10` | 2.5rem (40px) | Major page spacing |
| `--space-12` | 3rem (48px) | Section dividers |

#### Layout Constraints
- **Max Width**: `max-width: 64rem` (1024px) for content areas
- **Content Padding**: `padding: var(--space-4) var(--space-8)` on inner content
- **Grid Gutters**: `gap: var(--space-4)` for grid layouts
- **Container**: `margin: 0 auto; padding: var(--space-8) var(--space-8)`

#### Grid System
- **12-column grid** for complex layouts
- **Column widths**: `minmax(0, 1fr)` with fractional sizing
- **Gaps**: `var(--space-4)` between columns/gaps
- **Responsive**: `mobile-first` with breakpoints at 640px, 768px, 1024px, 1280px

#### Vertical Rhythm
- **Base line-height**: `var(--lh-base)` = 1.6
- **Subtract leading**: `line-height: calc(1em * var(--lh-base))`
- **Consistent**: All typography uses scale above

### COMPONENTS

#### Button Styles

| Variant | Background | Color | Border | Hover | Focus |
|---|---|---|---|---|---|
| **Primary** | `accent-primary` | `white` | 1px solid `accent-primary` | `rgba(139,92,246,0.15)` | `2px solid var(--primary-accent)` |
| **Secondary** | `transparent` | `text-primary` | 1px solid `border-base` | `bg-card` | `outline: 2px solid var(--primary-accent)` |
| **Success** | `accent-success` | `white` | 1px solid `accent-success` | `rgba(34,197,94,0.15)` | `2px solid var(--success)` |
| **Critical** | `accent-critical` | `white` | 1px solid `accent-critical` | `rgba(239,68,68,0.15)` | `2px solid var(--critical)` |
| **Warning** | `accent-warning` | `#1e293b` | 1px solid `accent-warning` | `rgba(234,179,8,0.15)` | `2px solid var(--warning)` |
| **Ghost** | `transparent` | `text-secondary` | none | `bg-card` | `outline: 2px solid var(--primary-accent)` |
| **Disabled** | `opacity: 0.4` | `text-muted` | — | — | — |

#### Button States
- **Hover**: `transition: all 0.2s ease;` — 150ms ease curve
- **Active**: `transition: none;` — Instant for press feel
- **Focus-visible**: `outline: 2px solid var(--primary-accent); outline-offset: 2px;`
- **Disabled**: `opacity: 0.5; cursor: not-allowed;`

#### Card Styles
- **Card**: `background: var(--bg-card); border: 1px solid var(--border-base); border-radius: 8px; padding: var(--space-5);`
- **Card Small**: `border-radius: 6px; padding: var(--space-3);`
- **Card Header**: `display: flex; align-items: center; justify-content: space-between; padding-bottom: var(--space-3); border-bottom: 1px solid var(--border-base); margin-bottom: var(--space-3);`
- **Card Footer**: `display: flex; justify-content: flex-end; padding-top: var(--space-3); border-top: 1px solid var(--border-base); margin-top: var(--space-3);`

#### Badge Styles
- **Badge**: `padding: 0.25rem 0.75rem; border-radius: 4px; font-size: 0.75rem; font-weight: 500;`
- **Badge Primary**: `background: rgba(139,92,246,0.15); color: var(--accent-primary); border: 1px solid rgba(139,92,246,0.3);`
- **Badge Success**: `background: rgba(34,197,94,0.15); color: var(--accent-success); border: 1px solid rgba(34,197,94,0.3);`
- **Badge Critical**: `background: rgba(239,68,68,0.15); color: var(--accent-critical); border: 1px solid rgba(239,68,68,0.3);`
- **Badge Warning**: `background: rgba(234,179,8,0.15); color: var(--accent-warning); border: 1px solid rgba(234,179,8,0.3);`

#### Table Styles
- **Table**: `width: 100%; border-collapse: collapse;`
- **Table Head**: `padding: var(--space-3) var(--space-4); font-size: 0.75rem; font-weight: 500; color: var(--text-secondary); border-bottom: 1px solid var(--border-base);`
- **Table Cell**: `padding: var(--space-3) var(--space-4); border-bottom: 1px solid var(--border-base);`
- **Table Hover Row**: `&:hover td { background: rgba(139,92,246,0.05); }`
- **Table Row Last**: `&:last-child td { border-bottom: none; }`
- **Table Code**: `font-family: var(--font-mono); font-variant-numeric: tabular-numbers;`

#### Form Elements
- **Input**: `width: 100%; padding: var(--space-2) var(--space-4); font-size: var(--type-sm); border: 1px solid var(--border-base); border-radius: 6px; background: var(--bg-card); color: var(--text-primary);`
- **Input Focus**: `outline: none; border-color: var(--accent-primary); box-shadow: 0 0 0 3px rgba(139,92,246,0.1);`
- **Select**: Same as input styling
- **Textarea**: Same as input, with `resize: vertical;`

#### Navigation
- **Main Nav**: `display: flex; gap: var(--space-6); padding: var(--space-4) 0;`
- **Nav Link**: `color: var(--text-secondary); text-decoration: none; padding: var(--space-2) var(--space-4); border-radius: 6px; position: relative;`
- **Nav Link Active**: `color: var(--text-primary); &::after { content: ""; position: absolute; bottom: 0; left: 50%; width: 0; height: 2px; background: var(--accent-primary); transition: width 0.2s ease; transform: translateX(-50%); }`
- **Nav Link Active**: `&::after { width: 100%; }`
- **Nav Link Hover**: `&:hover { color: var(--text-primary); }`

### INTERACTION & MOTION

#### Motion Principles
- **Intentional** — Every animation serves a purpose
- **Restrained** — Subtle, not distracting
- **Sophisticated** — ease-curve, short durations
- **Accessible** — Respect `prefers-reduced-motion`

#### Duration Curve
- **Fast**: `150ms` — Button presses, toggles
- **Normal**: `200ms` — Hover, focus, accordion open/close
- **Smooth**: `300ms` — Page transitions, modal entry

#### Easing Curve
- **Primary**: `cubic-bezier(0.4, 0, 0.2, 1)` — ease-out for most interactions
- **Button**: `cubic-bezier(0.4, 0, 0.2, 1)` — press/release
- **Accordian**: `cubic-bezier(0.4, 0, 0.2, 1)` — slide open/close

#### Focus-Visible
```css
*:focus-visible {
  outline: 2px solid var(--accent-primary);
  outline-offset: 2px;
}
```

#### Reduced Motion
```css
@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0s !important;
    transition-duration: 0s !important;
  }
}
```

#### Hover States
- **Button Hover**: `background: rgba(var(--accent-primary), 0.1); transition: background 150ms ease;`
- **Card Hover**: `&:hover { border-color: var(--text-secondary); }`
- **Table Row Hover**: `&:hover td { background: rgba(139,92,246,0.05); }`
- **Link Hover**: `color: var(--accent-primary); text-decoration: underline; text-underline-offset: 4px;`

#### Accordion Transitions
- **Height Transition**: `height: var(--content-height); transition: height 200ms ease;`
- **Arrow Rotation**: `transform: rotate(180deg); transition: transform 150ms ease;`
- **Default Open**: `height: auto;` with `overflow: hidden;` animation

#### Loading States
- **Skeleton**: `background: linear-gradient(90deg, var(--bg-card) 0%, var(--bg-surface) 50%, var(--bg-card) 100%); background-size: 200% 100%; animation: shimmer 1.5s ease-in-out infinite;`
- **Spinner**: `border: 2px solid var(--border-base); border-top-color: var(--accent-primary); border-radius: 50%; width: 20px; height: 20px; animation: spin 1s linear infinite;`

## 03 — HOMEPAGE EXPERIENCE

### Layout Strategy
- **Hero**: High impact, single CTA
- **How it Works**: Numbered steps (3 steps max)
- **Features**: Grid with alternating densities
- **Integrations**: Logos/icons in tight formation
- **Trust**: Security/compliance badges
- **Footer**: Organized nav, legal, social

### Section Alternation Pattern
| Section | Layout | Content Density | Alignment | Emphasis |
|---|---|---|---|---|
| **Hero** | Full-width | Sparse | Center | High |
| **How it Works** | 3-column stepped | Moderate | Left/center | Medium |
| **Features** | 2-column grid | Moderate | Left | Medium |
| **Integrations** | Single row logos | Dense | Center | Low |
| **Trust** | 2-column text | Sparse | Left/right | Medium |
| **FAQ** | Accordion list | Moderate | Left | Low |
| **Footer** | Multi-column | Sparse | Left | Low |

### Hero Section Spec
- **Background**: `var(--bg-card)` with subtle top-bottom gradient optional
- **Max Width**: `max-width: 72rem`
- **Margin**: `margin: 0 auto`
- **Padding**: `padding: var(--space-10) var(--space-8)`
- **Structure**:
  - `h1`: `--type-4xl` with `font-weight: 800`
  - `p.intro`: `--type-xl` with `color: var(--text-secondary)`
  - `a.cta`: Primary button `var(--type-lg)` with `accent-primary` bg
  - `p.subtle`: `--type-sm` with `color: var(--text-muted)`, secondary info

### How It Works Section
- **3 numbered steps** with visual connectors
- **Step number**: `var(--type-2xl)` in `accent-primary`
- **Step title**: `var(--type-lg)` with `font-weight: 600`
- **Step description**: `var(--type-base)` with `color: var(--text-secondary)`
- **Connector lines**: `border-left: 2px solid var(--border-base);` between steps
- **Background**: `var(--bg-surface)` with `border-radius: 8px`

### Features Section
- **Grid Layout**: 2 columns on mobile, 3 on tablet, 4 on desktop
- **Feature Item**: `padding: var(--space-5); border-radius: 8px; transition: transform 150ms ease;`
- **Feature Hover**: `&:hover { transform: translateY(-4px); }`
- **Icon**: SVG or font icon, `var(--type-xl)` size, `accent-primary` color
- **Feature Title**: `var(--type-lg)` with `font-weight: 600`
- **Feature Description**: `var(--type-sm)` with `color: var(--text-secondary)`

### Integrations Section
- **Logo Grid**: `display: grid; grid-template-columns: repeat(auto-fit, minmax(8rem, 1fr)); gap: var(--space-3);`
- **Logo Style**: `opacity: 0.7; filter: grayscale(1); transition: opacity 150ms ease;`
- **Logo Hover**: `&:hover { opacity: 1; filter: grayscale(0); }`
- **Text**: Below grid, `var(--type-sm)` with `color: var(--text-muted)`

### Trust/Security Section
- **Badges**: Horizontal row of verification/security badges
- **Badge Style**: Same as findings badges but smaller
- **Partners**: Logos of technology partners (OpenAI, Anthropic, etc.)
- **Content**: Two-column, left: text, right: badge row

### FAQ Section
- **Accordion Layout**: One question per accordion item
- **Question Style**: `var(--type-base)` with `font-weight: 500; color: var(--text-primary); cursor: pointer;`
- **Answer Style**: `var(--type-base)` with `color: var(--text-secondary); margin-top: var(--space-3);`
- **Transition**: Height animation 200ms, arrow rotation 150ms

### Premium Footer
- **Columns**: 4-column grid on desktop, 1-column on mobile
- **Column 1**: Product nav (Features, Docs, API, Security)
- **Column 2**: Company (About, Careers, Press)
- **Column 3**: Legal (Terms, Privacy, Security)
- **Column 4**: Social (GitHub, X, Discord)
- **Bottom**: `var(--type-sm)` with `color: var(--text-muted); border-top: 1px solid var(--border-base); padding-top: var(--space-6);`

## 04 — DOCUMENTATION: FIRST-CLASS PRODUCT EXPERIENCE

### Documentation Architecture

#### A. Documentation Landing Page

**Structure:**
- **Hero**: "Get started with SideEye" with quick start CTA
- **Categories Grid**: 3 columns (Beginner, Intermediate, Advanced)
- **Popular Guides**: 3-4 cards with featured content
- **Quick Access**: Recently viewed, most popular
- **Search**: Prominent search bar with magnifying glass icon

**Categories (Adapted):**
- **Getting Started** — Installation, first scan, config profiles
- **Core Concepts** — Findings, severity, verification, approval workflow
- **Scanners** — Built-in scanners, plugin SDK, third-party integrations
- **API Reference** — REST endpoints, authentication, rate limits
- **SDKs** — Python client, Node.js client, direct API usage
- **Integration** — GitHub App, GitLab, CI/CD pipelines
- **Advanced Guides** — Temporal workflows, dynamic testing, custom scanners
- **Troubleshooting** — Common errors, debugging, log analysis
- **FAQ** — Verified questions and answers

#### B. Documentation Navigation

**Sidebar Structure:**
```
📚 Documentation
├── 📖 Getting Started
│   ├── Installation
│   ├── First Scan
│   └── Configuration
├── 🔍 Core Concepts
│   ├── Findings
│   ├── Severity & Verification
│   └── Approval Workflow
├── 🛠️ Scanners
│   ├── Built-in Scanners
│   ├── Plugin SDK
│   └── Third-Party Integrations
├── 📡 API Reference
│   ├── Authentication
│   ├── Endpoints
│   ├── Error Handling
│   └── Rate Limits
├── 📦 SDKs and Examples
│   ├── Python SDK
│   ├── Node.js SDK
│   ├── Code Examples
│   └── QuickStart
├── 🔌 Integrations
│   ├── GitHub App
│   ├── GitLab
│   ├── CI/CD Pipelines
│   └── Temporal Workflows
├── 📚 Advanced Guides
│   ├── Dynamic Testing
│   ├── Custom Scanners
│   └── Workflow Automation
├── ⚠️ Troubleshooting
│   ├── Common Errors
│   ├── Log Analysis
│   └── Debugging
├── ❓ FAQ
│   ├── Safety Model
│   ├── Verification States
│   └── Configuration
└── 📜 Changelog
```

**Sidebar Features:**
- **Expandable Groups**: Click to expand/collapse sections
- **Active Page**: Highlighted current section with `accent-primary` underline
- **Nested Levels**: Sub-items under main categories
- **Smooth Transitions**: Slide open/close with 200ms duration
- **Persistent State**: Remember expanded/collapsed state via `localStorage`
- **Responsive Mobile**: Bottom sheet or full-screen overlay on screens < 768px

**Navigation Highlights:**
- **Breadcrumb Trail**: `Home > Documentation > Getting Started > Installation`
- **Search Shortcuts**: `⌘K / Ctrl+K` focus, type-ahead search
- **Version Selector**: Dropdown for version-aware docs (if multiple versions)

#### C. Individual Documentation Pages

**Page Structure:**
```
📄 Page Header
  ├── H1: Clear, descriptive title
  ├── Breadcrumb: Home > Docs > Category > Subsection
  ├── Meta Info: Last updated, version, reading time
  └── Table of Contents: Auto-generated from headings

📄 Main Content
  ├── Introductory Summary: 2-3 paragraphs
  ├── Heading Hierarchy: h2, h3, h4 properly nested
  ├── Code Blocks:
  │   ├── Syntax highlighting (Fira Code, monospace)
  │   ├── Copy button: "Copy code"
  │   ├── Line numbers: optional
  │   └── Language detection: automatic
  ├── Informational Callouts:
  │   ├── Note: bg-blue-50 border-blue-200 text-blue-800
  │   ├── Important: bg-red-50 border-red-200 text-red-800
  │   └── Tip: bg-green-50 border-green-200 text-green-800
  ├── Warnings: bg-orange-50 border-orange-200 text-orange-800
  ├── Screenshots/Diagrams: With captions, max-width: 100%
  ├── Internal Links: Related articles, See Also
  ├── Navigation: Previous / Next article links
  └── Feedback: Was this helpful? Yes / No

**Code Block Format:**
```python
# Example Python code
def scan_repo(repo_path: str, config_path: str | None = None) -> dict:
    """Run a security scan on the given repository."""
    # ... implementation
    return {"findings": [], "stats": {"total": 0, "critical": 0}}
```

**Callout Styles:**
- **Note**: `background: rgba(59, 130, 246, 0.1); border: 1px solid rgba(59, 130, 246, 0.3); color: var(--accent-info); padding: var(--space-3); border-radius: 6px; margin: var(--space-3) 0;`
- **Important**: `background: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239, 68, 68, 0.3); color: var(--accent-critical);`
- **Tip**: `background: rgba(34, 197, 94, 0.1); border: 1px solid rgba(34, 197, 94, 0.3); color: var(--accent-success);`
- **Warning**: `background: rgba(234, 179, 8, 0.1); border: 1px solid rgba(234, 179, 8, 0.3); color: var(--accent-warning);`

#### D. Advanced Documentation Capabilities

**Search Functionality:**
- **Instant Search**: As-you-type results in dropdown
- **Search Results**: Match highlighting in preview
- **Filtering**: By category, type, relevance
- **Keyboard Access**: `⌘K / Ctrl+K` to focus, arrow navigation, Enter to select

**Keyboard Navigation:**
- **Tab Order**: Logical focus order through all interactive elements
- **Skip Links**: "Skip to main content" at top
- **Arrow Keys**: Navigate sidebar, tabs, accordion items
- **Enter/Space**: Activate buttons, expand accordion items
- **Esc**: Close modals, dismiss dropdowns

**Deep Linking:**
- **Heading Anchors**: `id` attributes on all headings
- **URL Format**: `/docs/getting-started/installation#configuration-options`
- **Shareable Links**: Direct links to specific sections

**Breadcrumbs:**
- **Trail**: `Home > Documentation > Getting Started > Installation`
- **Link Structure**: Each breadcrumb item links to its section
- **Current Page**: Last item non-link, shows current position

**Version Awareness:**
- **Version Selector**: Dropdown at top of docs
- **Version Persistence**: Remembered via `localStorage` or URL param
- **Changelog Integration**: What's new in version X

**Responsive Reading:**
- **Mobile Width**: `max-width: 100%` for content area
- **Font Scaling**: `clamp(1rem, 2vw, 1.25rem)` for body text
- **Line Length**: `ch` unit for optimal line length ~45-75 characters
- **Touch Targets**: Minimum 44px height for all interactive elements

#### E. Writing Quality

**Editorial Standards:**
- **Precision**: "The verifier scans 42 lines per finding, not 'about 40 lines'"
- **Conciseness**: "Use 3 words where 5 will do. Remove fluff."
- **Technical Accuracy**: "The OSV.dev API returns JSON with `id`, `rev`, and `published_at` fields"
- **Approachable**: "Think of it like... the verifier is a second pair of eyes on your code"
- **Consistent Structure**: Every page follows: H1 → Summary → Body → Code → Callouts → Nav
- **Jargon-Free**: Define technical terms on first use
- **Practical Examples**: "To configure `local.yaml`, set `provider: ollama` and `model: qwen2.5-coder:32b`"

**Writing Guidelines:**
- **Active Voice**: "The agent scans the repo" not "The repo is scanned by the agent"
- **Positive Framing**: "Findings are drafts until approved" not "Findings cannot be filed"
- **Concrete Examples**: "To set `mode: local`, add `mode: local` to your config"
- **Contextual Explanations**: "We do this because... untrusted input could contain malicious code"
- **Never**: Generate filler, fabricate capabilities, or include unsupported features

## 05 — INTERACTION & MOTION DESIGN

### Interaction Patterns

#### Refined Hover States
- **Button**: Background color shift 15%, border color shift, subtle shadow
- **Card**: Lift 2px, border color change, mild background shift
- **Table Row**: Background color shift 5%, row select highlight
- **Link**: Color change, subtle underline animation
- **Nav Item**: Background color shift, text color change on active

#### Dropdown Navigation
- **Main Nav**: Hover reveals submenu with fade-in 150ms
- **Submenu**: `position: absolute; top: 100%; left: 0; min-width: 16rem; padding: var(--space-3); background: var(--bg-card); border: 1px solid var(--border-base); border-radius: 6px; box-shadow: 0 4px 12px rgba(0,0,0,0.15); z-index: 100;`
- **Divider**: `border-top: 1px solid var(--border-base); margin: var(--space-2) 0;`
- **Nav Item**: `padding: var(--space-2) var(--space-4); display: block; color: var(--text-primary);`
- **Nav Item Hover**: `&:hover { background: rgba(139,92,246,0.05); color: var(--accent-primary); }`

#### Accordion Transitions
- **Height Animation**: `height: 0 → var(--content-height)` over 200ms
- **Arrow Rotation**: `transform: rotate(0deg) → rotate(180deg)` over 150ms
- **Content Transition**: `opacity: 0 → 1; margin: 0 var(--space-2) 0; transition: all 150ms ease;`
- **Default State**: Closed, click to open

#### Scroll-Aware Navigation
- **Header Shadow**: `box-shadow: 0 2px 8px rgba(0,0,0,0.3)` on scroll past hero
- **Nav Background**: `backdrop-filter: blur(8px);` on scroll
- **Scroll Progress**: Optional progress indicator at top of page

#### Tab Switching
- **Tab List**: `display: flex; gap: var(--space-2); padding: var(--space-2) 0; border-bottom: 1px solid var(--border-base);`
- **Tab**: `padding: var(--space-3) var(--space-4); font-size: var(--type-sm); color: var(--text-secondary);`
- **Tab Active**: `color: var(--text-primary); border-bottom: 2px solid var(--accent-primary);`
- **Tab Panel**: `display: none;`
- **Tab Panel Active**: `display: block; transition: background 150ms ease;`

#### Subtle Entrance Animations
- **Fade In**: `opacity: 0 → 1; transform: translateY(20px) → 0; transition: all 300ms ease;`
- **Slide Up**: `opacity: 0 → 1; transform: translateY(40px) → 0; transition: all 300ms ease; stagger-delay: 50ms`
- **Scale In**: `opacity: 0 → 1; transform: scale(0.95) → 1; transition: all 300ms ease;}`
- **Stagger Children**: `transition-delay: calc(var(--index) * 50ms);`

#### Elegant Loading States
- **Page Loading**: Skeleton overlay with `var(--bg-card)` stripes, `animation: shimmer 2s infinite`
- **Component Loading**: Skeleton pattern matching component shape
- **Data Loading**: Spinner + skeleton placeholder, fade-in on data arrival

#### Interactive Product Demonstrations
- **Live Demo Button**: Opens modal with read-only demo of dashboard
- **Stepper Progress**: Visual progress through scan workflow
- **Toggle Switches**: `appearance: none; width: 4rem; height: 2rem; border-radius: 9999px; background: var(--border-base); position: relative;`
- **Toggle Handle**: `width: 1.8rem; height: 1.8rem; border-radius: 50%; background: white; position: absolute; left: 0.2rem; top: 0.2rem; transition: transform 150ms ease;`
- **Active Toggle**: `transform: translateX(2rem);` 

### Motion Accessibility
- **Respect `prefers-reduced-motion`**: All animations honor user preference
- **Reduced Motion Fallback**: Instant state changes, no transitions
- **Respect User Settings**: `system-settings` override for OS-level preferences

## 06 — RESPONSIVE ENGINEERING

### Breakpoint Strategy

| Breakpoint | Width | Context |
|---|---|---|
| **mobile** | `<= 640px` | Phone, vertical reading |
| **tablet** | `>= 641px` and `<= 1024px` | iPad, small laptops |
| **desktop** | `>= 1025px` and `<= 1440px` | Standard monitors |
| **wide** | `>= 1441px` | Large displays, multi-window |

### Mobile Optimization (Priority 1)

#### Typography
- `font-size: clamp(1rem, 2vw, 1.25rem)` for body text
- `line-height: clamp(1.4, 3vw, 1.6)` for vertical rhythm
- `max-width: none` — content fills screen width
- `padding: 0 var(--space-4)` — minimal horizontal padding

#### Navigation
- **Mobile Nav**: Hamburger menu `☰` on header
- **Mobile Sidebar**: Slide-in from left over 250ms, `z-index: 1000`
- **Bottom Sheet**: For FAQ, settings, modals
- **Tab Bar**: Bottom navigation for primary sections

#### Content Width
- **No max-width on mobile**: `width: 100%`
- **Line Length**: `ch` unit not applicable, use `max-width: 36ch` for longer screens
- **Images**: `max-width: 100%; height: auto;`

#### Spacing
- **Reduced but consistent**: `var(--space-2)` for margins, `var(--space-3)` for section gaps
- **Touch Targets**: Minimum 44px × 44px for all tappable elements
- **Form Controls**: `padding: var(--space-3) var(--space-4)` on mobile

#### Images & Media
- **Responsive Images**: `srcset` if applicable, `max-width: 100%`
- **Videos**: `width: 100%; height: auto;`
- **Figures**: `figure { max-width: 100%; margin: var(--space-5) 0; text-align: center; }`

### Tablet Optimization (Priority 2)

#### Typography
- `font-size: clamp(1.05rem, 1.5vw, 1.15rem)` for body
- Balanced line length across breakpoint

#### Layout Adjustments
- **Grid**: 2-column becomes 1-column below 768px
- **Card Columns**: Adjust from 3→2→1 based on width
- **Sidebar**: Collapsible, persistent on left

#### Spacing
- **Full spacing scale**: All `var(--space-*)` values applicable
- **Touch Targets**: Maintain 44px minimum

### Desktop Optimization (Priority 3)

#### Typography
- Full `var(--type-*)` scale applicable
- `line-height: var(--lh-base)` = 1.6

#### Layout
- **Max Width**: `max-width: 64rem` (1024px) for content
- **Sidebar**: Persistent, 240px wide on left
- **Grid**: Full 12-column grid usable
- **Multiple Columns**: Features 4-col, integrations optimal

#### Spacing
- **Full spacing scale**: All values applicable
- **Page Margins**: `var(--space-8)` on each side

### Wide Screen (Priority 4)

#### Layout
- **Content Centered**: Max 64rem with large margins
- **Sidebar**: Can expand to 280px or hide on toggle
- **Grid**: 12+ column if needed
- **White Space**: Intentional, not empty

#### Enhancements
- **Additional Grid Columns**: Features 5-6 on wide
- **Expanded Tables**: Horizontal scroll if needed
- **Media**: Larger imagery, detailed diagrams

## 07 — ENGINEERING STANDARDS

### Technology Stack
- **Frontend**: React 18 + Vite 5 + TypeScript
- **Styling**: CSS custom properties (CSS variables), PostCSS for nesting
- **Icons**: SVGR or React Icons (lucide-react)
- **Fonts**: Google Fonts (Inter, Fira Code) or self-hosted
- **Deploy**: Static hosting (Netlify/Vercel) or CDN

### Component Architecture

#### Presentation Components
- **Button** — All variants, sizes, states
- **Card** — Header/footer, title/content, actions
- **Accordion** — Toggle, content, icon/arrow
- **Table** — Head, body, hover, responsive
- **Nav** — Main, sub, dropdown, active state
- **Form** — Input, select, textarea, validation
- **Badge** — All severity/status types
- **Modal** — Header, body, footer, close button
- **Dropdown** — Items, divider, keyboard nav
- **Tooltip** — Position, delay, arrow, auto-dismiss

#### Data Fetching
- **API Service**: Centralized `api.ts` with error handling
- **Loading States**: Skeleton components, spinner + placeholder
- **Error Boundaries**: Graceful error recovery
- **Optimistic Updates**: Where appropriate with rollback

#### State Management
- **React Query** or **SWR** for server state
- **Local State**: `useState` for UI state
- **URL State**: `useSearchParams` for filter/routing
- **Persisted State**: `localStorage` for user preferences

#### Design Token Integration
- **CSS Variables**: All tokens in `:root` selector
- **TypeScript**: Type tokens for colors, spacing, typography
- **Theme**: Light/dark auto-detect, `prefers-color-scheme` media query
- **CSS Modules** or **Styled Components** with token references

### Clean Separation of Concerns

```
├── components/           # Presentation components
│   ├── atoms/            # Buttons, inputs, badges
│   ├── molecules/       # Forms, search, tags
│   ├── organisms/       # Header, sidebar, footer
│   └── dashboard/       # Dashboard-specific compositions
├── lib/                  # Utilities, API service, helpers
├── styles/               # Global styles, CSS variables, utilities
├── pages/               # Page components (each route)
├── hooks/               # Custom React hooks
└── types/               # TypeScript type definitions
```

### TypeScript Practices

```typescript
// Token types
type ColorToken = 'bg-background' | 'text-primary' | 'accent-primary' | ...
type SpacingToken = '--space-1' | '--space-2' | '--space-3' | ...
type TypographyToken = '--type-xs' | '--type-sm' | '--type-base' | ...

// Component props interfaces
interface ButtonProps {
  variant?: 'primary' | 'secondary' | 'success' | 'critical' | 'warning' | 'ghost'
  size?: 'sm' | 'md' | 'lg'
  disabled?: boolean
  onClick?: () => void
  children: React.ReactNode
}

// Type-safe CSS variable access
const tokens = useTokens() // Custom hook returns typed tokens
```

### Performance Budgets

| Metric | Budget |
|---|---|
| **First Contentful Paint** | < 1.0s on 3G |
| **Time to Interactive** | < 2.0s on 3G |
| **Total Page Weight** | < 200KB CSS + 300KB JS (gzip) |
| **Image Weight** | < 100KB each, WebP/AVIF format |
| **Font Weight** | 1-2 font families max |
| **Animation Duration** | < 300ms for all transitions |

### Asset Delivery

- **Images**: WebP/AVIF format, `loading="lazy"`, `sizes` attribute
- **Fonts**: `font-display: swap;`, subset for Latin characters only
- **CSS**: PostCSS with autoprefixer, minimal custom properties
- **JS**: Vite build, tree-shaking, code splitting per route
- **Third-Party**: Only essential libraries, no unused deps

### Avoiding Unnecessary Complexity

- **No Framework Overengineering**: Use React features directly
- **No Premature Optimization**: Profile before optimizing
- **No Magic Numbers**: All values from design tokens
- **No Hardcoding**: Everything from theme/context
- **No Duplicate Patterns**: Single source of truth for each token

## 08 — QUALITY ASSURANCE

### Visual Inspection Checklist

- [ ] **Color Consistency**: All `var(--token)` references match design spec
- [ ] **Typography**: All headings use scale, line heights consistent
- [ ] **Spacing**: No magic numbers, all from spacing scale
- [ ] **Layout**: No overflow, proper grid behavior, responsive at breakpoints
- [ ] **Navigation**: All links functional, active states correct
- [ ] **Components**: Consistent border-radius, padding, margins
- [ ] **Tables**: Hover rows, monospace for code, responsive overflow
- [ ] **Forms**: Focus states, validation styles, disabled states
- [ ] **Images**: No broken URLs, responsive, proper alt text

### Accessibility Evaluation

- [ ] **Keyboard Navigation**: Tab through all interactive elements
- [ ] **Focus Visible**: `*:focus-visible` outline present on all focusable
- [ ] **Color Contrast**: AA for normal text, AAA for large text
- [ ] **Reduced Motion**: Honor `prefers-reduced-motion` preference
- [ ] **Screen Reader**: Semantic HTML, proper heading hierarchy
- [ ] **ARIA Labels**: Form fields, buttons, interactive elements
- [ ] **Skip Links**: "Skip to main content" available

### Responsive Testing

- [ ] **Mobile (375px)**: iPhone SE, vertical flow
- [ ] **Tablet (768px)**: iPad, two-column layout
- [ ] **Desktop (1440px)**: Full grid, sidebar visible
- [ ] **Wide (1920px)**: Content centered, spacious

### Interaction Quality

- [ ] **Hover States**: All interactive elements have :hover
- [ ] **Focus States**: All focusable elements have :focus-visible
- [ ] **Loading States**: Spinners/skeletons during async requests
- [ ] **Error States**: Graceful handling of failed API calls
- [ ] **Success States**: Confirmation messages, success toasts
- [ ] **Disabled States**: Proper visual indication + cursor: not-allowed
- [ ] **Modal Dialogs**: Focus trap, ESC to close, aria-labelledby

### Performance Testing

- [ ] **No Console Errors**: Fresh load, no JS errors in DevTools
- [ ] **Network Tab**: No failed requests, proper status codes
- [ ] **Lazy Loading**: Images/components load on viewport enter
- [ ] **Code Splitting**: Routes split into separate chunks
- [ ] **Asset Optimization**: Images compressed, fonts subset

### Link & Content Audit

- [ ] **All Links Working**: No 404s, proper routing
- [ ] **No Dead Buttons**: Every interactive element has functionality
- [ ] **No Placeholder Text**: All content meaningful or removed
- [ ] **Consistent Terminology**: Same terms used throughout
- [ ] **No Missing Alt Text**: All images have descriptive alt
- [ ] **Complete Sections**: No half-finished pages or features

## 09 — EXECUTION METHODOLOGY

### PHASE 1 — RECONNAISSANCE

**Objectives:**
- Inspect existing codebase, framework, dependencies, architecture
- Understand product, audience, goals
- Identify constraints, opportunities, existing assets

**Deliverables:**
- Codebase audit report
- Framework/dependency analysis
- Product audience personas
- Competitive analysis (outrunner.sh benchmark)
- Existing asset inventory
- Technical constraints document

**Activities:**
- `ls -R apps/ packages/ docs/` — Full file tree
- `cat package.json` — Dependencies, scripts
- `cat vite.config.js` — Vite config, plugins
- Review existing CSS, JSX architecture
- Interview/stakeholder requirements if applicable

### PHASE 2 — DESIGN ARCHITECTURE

**Objectives:**
- Establish visual direction
- Design tokens, page structure, navigation model
- Documentation information architecture

**Deliverables:**
- Design system specification (this document)
- Color palette, typography, spacing scale
- Page structure diagrams
- Navigation information architecture
- Documentation category system
- Breakpoint strategy

**Activities:**
- Create `DESIGN_SYSTEM_SPEC.md`
- Define color palette from benchmark analysis
- Typography scale from modular scale calculation
- Page wireframes for each section
- Documentation category mapping
- Breakpoint definitions and rules

### PHASE 3 — DESIGN SYSTEM

**Objectives:**
- Build reusable components and shared layout primitives
- Establish component library

**Deliverables:**
- `components/` directory with all UI components
- `styles/` with global CSS, variables, utilities
- `types/` with TypeScript type definitions
- Component documentation site (Storybook or living doc)

**Activities:**
- Build Button component with all variants
- Build Card component with header/footer
- Build Accordion component with transitions
- Build Table component with sorting/filtering
- Build Nav component with dropdown
- Build Form component with validation
- Build Badge component with severity states
- Build Modal component with accessibility
- Build Tooltip component
- Establish CSS variable naming conventions
- Write component JSDoc/stories

### PHASE 4 — HOMEPAGE

**Objectives:**
- Implement complete marketing experience
- All sections from design spec

**Deliverables:**
- Complete homepage at `/` route
- Hero section with CTA
- How it Works section (3 steps)
- Features section (grid)
- Integrations section (logos)
- Trust/Security section
- FAQ accordion section
- Premium footer with organized nav

**Activities:**
- Implement hero section with headline, intro, CTA
- Build "How it Works" numbered steps component
- Create Features grid with hover interactions
- Build Integrations logo grid
- Design Trust badges and partner logos
- Implement FAQ accordion with transitions
- Style premium footer with 4-column layout
- Add smooth page transitions (300ms)

### PHASE 5 — DOCUMENTATION

**Objectives:**
- Implement first-class documentation experience

**Deliverables:**
- Documentation landing page at `/docs/`
- Documentation navigation sidebar with hierarchical structure
- Individual documentation article layouts
- Search functionality with type-ahead
- Code blocks with syntax highlighting
- Callout/warning/informational boxes
- Previous/next article navigation
- Version-aware documentation architecture

**Activities:**
- Build docs landing page with category grid
- Implement sidebar with expandable groups
- Create article page template with H1, intro, TOC
- Implement syntax-highlighted code blocks
- Build callout (note/important/tip/warning) components
- Add previous/next navigation links
- Build search functionality with filter
- Create version selector dropdown
- Style all documentation elements per spec

### PHASE 6 — REFINEMENT

**Objectives:**
- Polish typography, spacing, responsive behavior
- Micro-interactions, visual consistency

**Deliverables:**
- Final visual review across all pages
- Typographic scale verification
- Spacing consistency audit
- Responsive behavior at all breakpoints
- Micro-interaction implementation
- Visual consistency across all components

**Activities:**
- Review typography at all sizes (12px–48px+)
- Audit spacing — all values from design tokens
- Test responsive at 320px, 768px, 1440px, 1920px
- Implement micro-interactions (hovers, focus, loading)
- Verify color contrast with actual rendered text
- Check all interactive states (hover/focus/active/disabled)
- Optimize images, fonts, asset delivery

### PHASE 7 — VALIDATION

**Objectives:**
- Run application, inspect rendered pages, test functionality
- Resolve all issues, eliminate placeholders, dead buttons

**Deliverables:**
- Fully functional website
- All issues resolved
- Quality assurance sign-off
- Performance metrics reported
- Accessibility audit report
- Responsive test results across breakpoints

**Activities:**
- `npm run dev` — Start development server
- Navigate all pages, verify functionality
- Test across breakpoints (mobile→wide)
- Run `npm run lint` — Check for code issues
- Run `npm run typecheck` — TypeScript validation
- Test accessibility with axe DevTools
- Verify no console errors in browser
- Check all links resolve, no 404s
- Confirm all buttons have onClick/onSubmit handlers
- Ensure no empty/placeholder sections remain
- Generate performance report (Lighthouse)
- Document known limitations if any

## FINAL CREATIVE STANDARD

**The finished result should feel like an exceptionally crafted, premium software product website.**

**It should possess:**
- ✅ The clarity of an editorial publication
- ✅ The precision of a professional design system
- ✅ The sophistication of a high-end SaaS brand
- ✅ The usability of an outstanding developer documentation platform

**The objective is not to make something that looks like a template.**
**The objective is to create something that looks deliberately art-directed, meticulously engineered, and genuinely world-class.**

---

## Execution Plan

**Begin by inspecting the existing project and understanding the product.**
**Then execute the complete experience in 7 deliberate phases.**

**Do not sacrifice quality for speed.**
**Do not stop after producing a homepage mockup.**
**The objective is world-class quality, delivered deliberately.**

---
*Design System Specification v1.0 — SideEye Platform*
*Inspired by outrunner.sh design philosophy, reinterpreted for security auditing platform*