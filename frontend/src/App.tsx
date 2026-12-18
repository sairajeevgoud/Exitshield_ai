import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  Brain,
  CheckCircle2,
  Cpu,
  Database,
  GitBranch,
  Layers,
  Loader2,
  Menu,
  Network,
  RefreshCw,
  Server,
  ShieldCheck,
  UserMinus,
  X,
} from 'lucide-react';
import { fetchBackendHealth, getHealthEndpointUrl } from './api/health';
import { MemoryLab } from './components/MemoryLab';
import { OffboardingWorkspace } from './components/OffboardingWorkspace';
import type { HealthCheckResult } from './types/health';

type ConnectivityState =
  | { status: 'loading' }
  | { status: 'connected'; result: HealthCheckResult }
  | { status: 'unavailable'; errorMessage: string; failedAt: string };

type ActiveSection = 'offboarding' | 'memory' | 'foundation';

interface RoadmapModule {
  milestone: string;
  label: string;
  summary: string;
  implemented: boolean;
  section: ActiveSection;
  icon: typeof Activity;
}

const ROADMAP_MODULES: readonly RoadmapModule[] = [
  {
    milestone: 'M00',
    label: 'System Foundation',
    summary: 'FastAPI, SQLite, React shell & live health verification',
    implemented: true,
    section: 'foundation',
    icon: Activity,
  },
  {
    milestone: 'M01',
    label: 'Hindsight Memory Lab',
    summary: 'Retain, Recall & Reflect persistent memory bank integration',
    implemented: true,
    section: 'memory',
    icon: Brain,
  },
  {
    milestone: 'M02',
    label: 'Employees & Exit Cases',
    summary: 'Synthetic profile registry and exit case lifecycle',
    implemented: true,
    section: 'offboarding',
    icon: UserMinus,
  },
  {
    milestone: 'M03',
    label: 'Risk & Access Graph',
    summary: 'Contextual dependency analysis with React Flow',
    implemented: true,
    section: 'offboarding',
    icon: Network,
  },
  {
    milestone: 'M04',
    label: 'Assurance Agent',
    summary: 'Adaptive checklist generation & memory-on/off compare',
    implemented: true,
    section: 'offboarding',
    icon: ShieldCheck,
  },
  {
    milestone: 'M05',
    label: 'Continuous Learning',
    summary: 'Human verification, Hindsight retention & assurance report',
    implemented: true,
    section: 'offboarding',
    icon: GitBranch,
  },
];

function formatStageLabel(stage: string): string {
  switch (stage) {
    case 'connected_m01':
      return 'Connected (Live)';
    case 'configured_m01':
      return 'Configured (M01)';
    case 'unconfigured_m01':
      return 'API Key Required';
    case 'configured_m04':
      return 'Configured (M04)';
    case 'unconfigured_m04':
      return 'Optional (Fallback Active)';
    case 'planned_m01':
      return 'Planned for M01';
    case 'planned_m03':
      return 'Planned for M03';
    default:
      return stage.replace(/_/g, ' ');
  }
}

export function App() {
  const [connectivity, setConnectivity] = useState<ConnectivityState>({ status: 'loading' });
  const [activeSection, setActiveSection] = useState<ActiveSection>('offboarding');
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const abortControllerRef = useRef<AbortController | null>(null);

  const runHealthCheck = useCallback(async () => {
    abortControllerRef.current?.abort();
    const controller = new AbortController();
    abortControllerRef.current = controller;

    setConnectivity({ status: 'loading' });

    try {
      const result = await fetchBackendHealth(controller.signal);
      if (!controller.signal.aborted) {
        setConnectivity({ status: 'connected', result });
      }
    } catch (err) {
      if (controller.signal.aborted) {
        return;
      }
      const message =
        err instanceof Error && err.message
          ? err.message
          : 'Unable to reach backend health endpoint.';
      setConnectivity({
        status: 'unavailable',
        errorMessage: message,
        failedAt: new Date().toISOString(),
      });
    }
  }, []);

  useEffect(() => {
    void runHealthCheck();
    return () => {
      abortControllerRef.current?.abort();
    };
  }, [runHealthCheck]);

  const healthUrl = getHealthEndpointUrl();

  return (
    <div className="min-h-screen bg-navy-950 text-slate-100 flex flex-col lg:flex-row">
      {/* Mobile Header */}
      <header className="lg:hidden flex items-center justify-between px-4 py-3 bg-navy-900 border-b border-slate-800/80">
        <div className="flex items-center gap-2.5">
          <div className="h-9 w-9 rounded-lg bg-teal-500/15 border border-teal-400/30 flex items-center justify-center text-teal-300">
            <ShieldCheck className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <span className="font-semibold tracking-tight text-white block leading-tight">
              ExitShield AI
            </span>
            <span className="text-xs text-teal-300/90 font-medium">Offboarding Assurance</span>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setMobileNavOpen((prev) => !prev)}
          aria-expanded={mobileNavOpen}
          aria-controls="primary-navigation"
          aria-label="Toggle navigation menu"
          className="p-2 rounded-lg border border-slate-700/80 bg-navy-800 text-slate-200 hover:border-teal-400/50 hover:text-white transition-colors"
        >
          {mobileNavOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </header>

      {/* Primary Sidebar Navigation */}
      <aside
        id="primary-navigation"
        aria-label="Workspace navigation"
        className={`${
          mobileNavOpen ? 'block' : 'hidden'
        } lg:flex lg:flex-col lg:w-72 lg:shrink-0 bg-navy-900 border-b lg:border-b-0 lg:border-r border-slate-800/80`}
      >
        <div className="hidden lg:flex items-center gap-3 px-6 py-5 border-b border-slate-800/80">
          <div className="h-10 w-10 rounded-xl bg-teal-500/15 border border-teal-400/35 flex items-center justify-center text-teal-300 shadow-sm">
            <ShieldCheck className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <div className="font-semibold text-base tracking-tight text-white">ExitShield AI</div>
            <div className="text-xs text-teal-300/90 font-medium">
              Memory-Powered Assurance
            </div>
          </div>
        </div>

        <nav className="p-4 flex-1 space-y-5" aria-label="Milestone modules">
          <div>
            <div className="px-2.5 pb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Active Workspace
            </div>
            <ul className="space-y-1.5">
              {ROADMAP_MODULES.map((item) => {
                const Icon = item.icon;
                const isSelectedSection = activeSection === item.section;
                return (
                  <li key={item.milestone}>
                    <button
                      type="button"
                      onClick={() => {
                        setActiveSection(item.section);
                        setMobileNavOpen(false);
                      }}
                      className={`w-full text-left rounded-lg px-3 py-2.5 border transition-colors cursor-pointer ${
                        isSelectedSection
                          ? 'bg-teal-500/12 border-teal-400/45 text-white'
                          : 'bg-navy-950/40 border-transparent text-slate-300 hover:border-slate-700'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="flex items-center gap-2.5 text-sm font-medium">
                          <Icon
                            className={`h-4 w-4 shrink-0 ${
                              isSelectedSection ? 'text-teal-300' : 'text-slate-400'
                            }`}
                            aria-hidden="true"
                          />
                          <span>{item.label}</span>
                        </span>
                        <span
                          className={`text-[11px] font-mono px-1.5 py-0.5 rounded ${
                            item.implemented
                              ? 'bg-teal-400/20 text-teal-200 border border-teal-400/30'
                              : 'bg-slate-800/90 text-slate-400'
                          }`}
                        >
                          {item.milestone}
                        </span>
                      </div>
                      <p className="mt-1 pl-6.5 text-xs text-slate-400 leading-relaxed">
                        {item.summary}
                      </p>
                    </button>
                  </li>
                );
              })}
            </ul>
          </div>
        </nav>

        <div className="p-4 border-t border-slate-800/80 bg-navy-950/50">
          <div className="text-xs text-slate-400 space-y-1">
            <div className="flex items-center justify-between">
              <span>Compliance Track</span>
              <span className="text-slate-200 font-medium">Operations &amp; Audit</span>
            </div>
            <div className="flex items-center justify-between">
              <span>Active Scope</span>
              <span className="font-mono text-teal-300">M00–M05 Assurance</span>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 min-w-0">
        {/* Top Utility Bar */}
        <div className="border-b border-slate-800/80 bg-navy-900/60 px-6 py-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 className="text-lg sm:text-xl font-semibold text-white tracking-tight">
                ExitShield AI — Offboarding Assurance &amp; Persistent Memory
              </h1>
              <span className="inline-flex items-center rounded-md bg-teal-500/15 px-2 py-0.5 text-xs font-mono font-medium text-teal-300 border border-teal-400/30">
                M05
              </span>
            </div>
            <p className="text-xs sm:text-sm text-slate-400 mt-0.5">
              Live telemetry queried directly from{' '}
              <code className="font-mono text-slate-300 bg-navy-800/90 px-1.5 py-0.5 rounded">
                {healthUrl}
              </code>
            </p>
          </div>

          <div className="flex items-center gap-3">
            <StatusBadge connectivity={connectivity} />
            <button
              type="button"
              onClick={() => void runHealthCheck()}
              disabled={connectivity.status === 'loading'}
              className="inline-flex items-center gap-2 rounded-lg bg-teal-600 hover:bg-teal-500 disabled:bg-slate-800 disabled:text-slate-400 px-3.5 py-2 text-xs sm:text-sm font-medium text-white shadow-sm transition-colors cursor-pointer disabled:cursor-not-allowed"
            >
              <RefreshCw
                className={`h-4 w-4 ${connectivity.status === 'loading' ? 'animate-spin' : ''}`}
                aria-hidden="true"
              />
              <span>Refresh Status</span>
            </button>
          </div>
        </div>

        {/* Workspace View Switcher */}
        <div className="px-6 pt-4 flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setActiveSection('offboarding')}
            className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors cursor-pointer ${
              activeSection === 'offboarding'
                ? 'bg-teal-600 text-white'
                : 'bg-navy-900 border border-slate-800 text-slate-300 hover:border-slate-700'
            }`}
          >
            <ShieldCheck className="h-4 w-4" aria-hidden="true" />
            <span>Offboarding Assurance (M02–M05)</span>
          </button>
          <button
            type="button"
            onClick={() => setActiveSection('memory')}
            className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors cursor-pointer ${
              activeSection === 'memory'
                ? 'bg-teal-600 text-white'
                : 'bg-navy-900 border border-slate-800 text-slate-300 hover:border-slate-700'
            }`}
          >
            <Brain className="h-4 w-4" aria-hidden="true" />
            <span>Hindsight Memory Lab (M01)</span>
          </button>
          <button
            type="button"
            onClick={() => setActiveSection('foundation')}
            className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors cursor-pointer ${
              activeSection === 'foundation'
                ? 'bg-teal-600 text-white'
                : 'bg-navy-900 border border-slate-800 text-slate-300 hover:border-slate-700'
            }`}
          >
            <Layers className="h-4 w-4" aria-hidden="true" />
            <span>Runtime &amp; Architecture (M00)</span>
          </button>
        </div>

        <div className="p-6 max-w-7xl space-y-6">
          {/* Dynamic Connectivity State Section */}
          {connectivity.status === 'loading' && (
            <section
              role="status"
              aria-live="polite"
              className="rounded-xl border border-slate-800 bg-navy-900/80 p-6 flex items-center gap-4"
            >
              <div className="h-11 w-11 rounded-xl bg-teal-500/10 border border-teal-400/30 flex items-center justify-center text-teal-300 shrink-0">
                <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
              </div>
              <div>
                <h2 className="text-base font-semibold text-white">
                  Checking Backend Health Endpoint
                </h2>
                <p className="text-sm text-slate-300 mt-0.5">
                  Verifying live FastAPI service and SQLite connectivity at{' '}
                  <code className="font-mono text-teal-300">{healthUrl}</code>...
                </p>
              </div>
            </section>
          )}

          {connectivity.status === 'unavailable' && (
            <section
              role="alert"
              className="rounded-xl border border-amber-500/40 bg-amber-950/25 p-6 space-y-4"
            >
              <div className="flex items-start gap-3.5">
                <div className="h-10 w-10 rounded-xl bg-amber-500/15 border border-amber-400/30 flex items-center justify-center text-amber-300 shrink-0">
                  <AlertTriangle className="h-5 w-5" aria-hidden="true" />
                </div>
                <div className="space-y-1">
                  <h2 className="text-base font-semibold text-white">
                    Backend Service Unavailable
                  </h2>
                  <p className="text-sm text-slate-300">
                    ExitShield AI could not establish a connection to{' '}
                    <code className="font-mono text-amber-200">{healthUrl}</code>.
                  </p>
                  <p className="text-xs font-mono text-amber-300/90 pt-1">
                    Diagnostic: {connectivity.errorMessage}
                  </p>
                </div>
              </div>

              <div className="rounded-lg bg-navy-950/80 border border-slate-800 p-4 text-xs text-slate-300 space-y-1.5">
                <div className="font-semibold text-slate-200">
                  Start the local FastAPI backend in PowerShell:
                </div>
                <code className="block font-mono text-teal-300 overflow-x-auto">
                  cd C:\ExitShieldAI\backend; ..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
                </code>
              </div>

              <div>
                <button
                  type="button"
                  onClick={() => void runHealthCheck()}
                  className="inline-flex items-center gap-2 rounded-lg border border-amber-400/40 bg-amber-500/15 hover:bg-amber-500/25 px-3.5 py-2 text-sm font-medium text-amber-100 transition-colors cursor-pointer"
                >
                  <RefreshCw className="h-4 w-4" aria-hidden="true" />
                  <span>Retry Connection</span>
                </button>
              </div>
            </section>
          )}

          {connectivity.status === 'connected' && activeSection === 'foundation' && (
            <section aria-label="Live backend telemetry" className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="rounded-xl border border-slate-800 bg-navy-900/80 p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      API Service
                    </span>
                    <Server className="h-4 w-4 text-teal-300" aria-hidden="true" />
                  </div>
                  <div className="flex items-baseline justify-between gap-2">
                    <div className="text-lg font-semibold text-white">
                      {connectivity.result.data.service}
                    </div>
                    <span className="font-mono text-xs text-teal-300 bg-teal-500/15 border border-teal-400/30 px-2 py-0.5 rounded">
                      v{connectivity.result.data.version}
                    </span>
                  </div>
                  <dl className="text-xs text-slate-300 space-y-1.5 pt-2 border-t border-slate-800/80">
                    <div className="flex justify-between">
                      <dt className="text-slate-400">Health Status</dt>
                      <dd className="font-mono text-emerald-300 uppercase">
                        {connectivity.result.data.status}
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-slate-400">Environment</dt>
                      <dd className="font-mono">{connectivity.result.data.environment}</dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-slate-400">Round-Trip Latency</dt>
                      <dd className="font-mono">{connectivity.result.latencyMs} ms</dd>
                    </div>
                  </dl>
                </div>

                <div className="rounded-xl border border-slate-800 bg-navy-900/80 p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Local Persistence
                    </span>
                    <Database className="h-4 w-4 text-teal-300" aria-hidden="true" />
                  </div>
                  <div className="flex items-baseline justify-between gap-2">
                    <div className="text-lg font-semibold text-white capitalize">
                      {connectivity.result.data.database.engine}
                    </div>
                    <span className="font-mono text-xs px-2 py-0.5 rounded border text-emerald-300 bg-emerald-500/15 border-emerald-400/30">
                      {connectivity.result.data.database.status.toUpperCase()}
                    </span>
                  </div>
                  <dl className="text-xs text-slate-300 space-y-1.5 pt-2 border-t border-slate-800/80">
                    <div className="flex justify-between">
                      <dt className="text-slate-400">ORM Foundation</dt>
                      <dd className="font-mono">SQLAlchemy 2.x</dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-slate-400">Connection Probe</dt>
                      <dd className="font-mono">SELECT 1 verified</dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-slate-400">Domain Tables</dt>
                      <dd className="text-emerald-300">Active (M02–M05)</dd>
                    </div>
                  </dl>
                </div>

                <div className="rounded-xl border border-slate-800 bg-navy-900/80 p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Memory &amp; Reasoning
                    </span>
                    <Cpu className="h-4 w-4 text-teal-300" aria-hidden="true" />
                  </div>
                  <div className="text-lg font-semibold text-white">Provider Gates</div>
                  <dl className="text-xs text-slate-300 space-y-2 pt-2 border-t border-slate-800/80">
                    <div className="flex items-center justify-between gap-2">
                      <dt className="text-slate-300 font-medium">Hindsight Cloud</dt>
                      <dd className="font-mono text-slate-200 bg-navy-800 px-2 py-0.5 rounded border border-slate-700">
                        {formatStageLabel(
                          connectivity.result.data.integrations.hindsight.status,
                        )}
                      </dd>
                    </div>
                    <div className="flex items-center justify-between gap-2">
                      <dt className="text-slate-300 font-medium">Groq Reasoning</dt>
                      <dd className="font-mono text-slate-300 bg-navy-800 px-2 py-0.5 rounded border border-slate-700">
                        {formatStageLabel(connectivity.result.data.integrations.groq.status)}
                      </dd>
                    </div>
                  </dl>
                </div>
              </div>
            </section>
          )}

          {connectivity.status === 'connected' && activeSection === 'offboarding' && (
            <OffboardingWorkspace onMemoryActivity={() => void runHealthCheck()} />
          )}

          {connectivity.status === 'connected' && activeSection === 'memory' && (
            <MemoryLab onMemoryActivity={() => void runHealthCheck()} />
          )}
        </div>
      </main>
    </div>
  );
}

function StatusBadge({ connectivity }: { connectivity: ConnectivityState }) {
  if (connectivity.status === 'loading') {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-800 border border-slate-700 px-3 py-1 text-xs font-medium text-slate-300">
        <span className="h-2 w-2 rounded-full bg-teal-400 animate-pulse" />
        Checking API
      </span>
    );
  }

  if (connectivity.status === 'connected') {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/15 border border-emerald-400/35 px-3 py-1 text-xs font-medium text-emerald-200">
        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-300" aria-hidden="true" />
        Backend Connected
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-500/15 border border-amber-400/35 px-3 py-1 text-xs font-medium text-amber-200">
      <AlertTriangle className="h-3.5 w-3.5 text-amber-300" aria-hidden="true" />
      Backend Offline
    </span>
  );
}

export default App;
