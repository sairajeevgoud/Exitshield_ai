import { useCallback, useEffect, useState, type FormEvent } from 'react';
import {
  AlertCircle,
  BookOpenCheck,
  Brain,
  CheckCircle2,
  FileCheck2,
  Loader2,
  RefreshCw,
  Search,
  Sparkles,
  Tag,
} from 'lucide-react';
import {
  fetchMemoryStatus,
  MemoryApiError,
  recallOffboardingMemories,
  reflectOffboardingMemories,
  retainOffboardingExperience,
} from '../api/memory';
import type {
  MemoryBudget,
  MemoryStatusResponse,
  OffboardingExperienceInput,
  RecallMemoryResponse,
  ReflectMemoryResponse,
  RetainMemoryResponse,
  VerificationStatus,
} from '../types/memory';

const EXIT_001_PRESET: OffboardingExperienceInput = {
  case_id: 'EXIT-001',
  employee_role: 'Software Engineer',
  department: 'Engineering',
  affected_resource: 'Source code repository',
  failure_description:
    'Corporate email and VPN access were revoked, but separately configured repository credentials were not verified.',
  root_cause: 'The standard offboarding workflow omitted repository credential verification.',
  corrective_action:
    'An authorized security reviewer verified and resolved the remaining access.',
  verification_status: 'VERIFIED',
  verified_outcome: 'Repository credential verification was confirmed complete.',
};

type AsyncOpState<T> =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'success'; data: T }
  | { status: 'error'; message: string; code?: string; requestId?: string | null };

function extractErrorDetails(err: unknown): {
  message: string;
  code?: string;
  requestId?: string | null;
} {
  if (err instanceof MemoryApiError) {
    return {
      message: err.message,
      code: err.code,
      requestId: err.requestId,
    };
  }
  if (err instanceof Error && err.message) {
    return { message: err.message };
  }
  return { message: 'Unable to complete memory request.' };
}

export function MemoryLab({ onMemoryActivity }: { onMemoryActivity?: () => void }) {
  const [statusState, setStatusState] = useState<AsyncOpState<MemoryStatusResponse>>({
    status: 'loading',
  });

  // Retain Form State
  const [experience, setExperience] = useState<OffboardingExperienceInput>(EXIT_001_PRESET);
  const [retainState, setRetainState] = useState<AsyncOpState<RetainMemoryResponse>>({
    status: 'idle',
  });

  // Recall Form State
  const [recallQuery, setRecallQuery] = useState(
    'developer offboarding failures involving repository credentials',
  );
  const [recallRole, setRecallRole] = useState('Software Engineer');
  const [recallDept, setRecallDept] = useState('Engineering');
  const [recallBudget, setRecallBudget] = useState<MemoryBudget>('mid');
  const [recallState, setRecallState] = useState<AsyncOpState<RecallMemoryResponse>>({
    status: 'idle',
  });

  // Reflect Form State
  const [reflectQuery, setReflectQuery] = useState(
    'How could future developer offboarding cases avoid the same mistake while verifying repository credentials only when applicable?',
  );
  const [reflectRole, setReflectRole] = useState('Software Engineer');
  const [reflectDept, setReflectDept] = useState('Engineering');
  const [reflectState, setReflectState] = useState<AsyncOpState<ReflectMemoryResponse>>({
    status: 'idle',
  });
  const [showReplayFallback, setShowReplayFallback] = useState(false);

  const loadMemoryStatus = useCallback(async () => {
    setStatusState({ status: 'loading' });
    try {
      const res = await fetchMemoryStatus();
      setStatusState({ status: 'success', data: res });
    } catch (err) {
      const details = extractErrorDetails(err);
      setStatusState({ status: 'error', ...details });
    }
  }, []);

  useEffect(() => {
    void loadMemoryStatus();
  }, [loadMemoryStatus]);

  async function handleRetainSubmit(event: FormEvent) {
    event.preventDefault();
    setRetainState({ status: 'loading' });
    try {
      const res = await retainOffboardingExperience(experience);
      setRetainState({ status: 'success', data: res });
      onMemoryActivity?.();
    } catch (err) {
      setRetainState({ status: 'error', ...extractErrorDetails(err) });
    }
  }

  async function handleRecallSubmit(event: FormEvent) {
    event.preventDefault();
    setRecallState({ status: 'loading' });
    try {
      const res = await recallOffboardingMemories({
        query: recallQuery,
        role: recallRole || undefined,
        department: recallDept || undefined,
        budget: recallBudget,
      });
      setRecallState({ status: 'success', data: res });
      onMemoryActivity?.();
    } catch (err) {
      setRecallState({ status: 'error', ...extractErrorDetails(err) });
    }
  }

  async function handleReflectSubmit(event: FormEvent) {
    event.preventDefault();
    setReflectState({ status: 'loading' });
    try {
      const res = await reflectOffboardingMemories({
        query: reflectQuery,
        role: reflectRole || undefined,
        department: reflectDept || undefined,
        budget: 'low',
      });
      setReflectState({ status: 'success', data: res });
      onMemoryActivity?.();
    } catch (err) {
      setReflectState({ status: 'error', ...extractErrorDetails(err) });
    }
  }

  return (
    <section
      aria-labelledby="memory-lab-heading"
      className="rounded-xl border border-slate-800 bg-navy-900/75 p-6 space-y-6"
    >
      {/* Memory Lab Header & Provider Connectivity Banner */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-slate-800 pb-5">
        <div className="space-y-1">
          <div className="flex items-center gap-2.5">
            <Brain className="h-5 w-5 text-teal-300" aria-hidden="true" />
            <h2 id="memory-lab-heading" className="text-lg font-semibold text-white">
              Hindsight Persistent Memory Lab
            </h2>
            <span className="inline-flex items-center rounded-md bg-teal-500/15 px-2 py-0.5 text-xs font-mono font-medium text-teal-300 border border-teal-400/30">
              M01
            </span>
          </div>
          <p className="text-xs sm:text-sm text-slate-300">
            Execute live <strong className="text-white font-medium">Retain</strong>,{' '}
            <strong className="text-white font-medium">Recall</strong>, and{' '}
            <strong className="text-white font-medium">Reflect</strong> operations through
            ExitShield AI&apos;s backend Hindsight adapter (synthetic data only).
          </p>
        </div>

        <button
          type="button"
          onClick={() => void loadMemoryStatus()}
          disabled={statusState.status === 'loading'}
          className="inline-flex items-center gap-2 self-start md:self-auto rounded-lg border border-slate-700 bg-navy-800 hover:border-teal-400/50 px-3 py-1.5 text-xs font-medium text-slate-200 transition-colors cursor-pointer disabled:opacity-60"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${statusState.status === 'loading' ? 'animate-spin' : ''}`}
            aria-hidden="true"
          />
          <span>Verify Memory Bank</span>
        </button>
      </div>

      {/* Hindsight Connectivity Status Strip */}
      <MemoryConnectivityBanner statusState={statusState} />

      {/* Clearly Labeled Verified Replay Fallback (when offline or toggled for inspection) */}
      <div className="rounded-lg border border-slate-800 bg-navy-950/70 p-3.5 text-xs space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-slate-300 font-medium">
            Verified Historical Reference Snapshot (2026-12-18 Live Run Replay — Not a New Live Call)
          </span>
          <button
            type="button"
            onClick={() => setShowReplayFallback((prev) => !prev)}
            className="font-mono text-[11px] text-teal-300 underline cursor-pointer"
          >
            {showReplayFallback ? 'Hide Verified Replay' : 'View Verified Replay'}
          </button>
        </div>

        {(showReplayFallback ||
          statusState.status === 'error' ||
          (statusState.status === 'success' && !statusState.data.reachable)) && (
          <div className="rounded-lg border border-amber-500/30 bg-amber-950/15 p-3 space-y-1.5 text-slate-200">
            <div className="font-mono text-[11px] text-amber-200 uppercase">
              REPLAY ONLY • Captured 2026-12-18 on bank exitshield-ai-demo-bank (API v1.3.0)
            </div>
            <ul className="space-y-1 text-slate-300">
              <li>
                • <strong>Retained Reference Cases:</strong> <code>EXIT-001</code> (Software Engineer repository credentials), <code>EXIT-002</code> (Staging Alerting Webhook token)
              </li>
              <li>
                • <strong>Verified Failure &amp; Action:</strong> Post-exit SSH deploy keys and staging incoming webhooks bypassed SSO deactivation; security reviewer audited and rotated credentials.
              </li>
              <li>
                • <strong>Observed Cross-Case Impact:</strong> <code>CASE-001</code> recalled <code>EXIT-001</code> (9 controls) → retained <code>EXIT-002</code> → <code>CASE-002</code> recalled <code>EXIT-001, EXIT-002</code> (11 controls, conditional verification added).
              </li>
            </ul>
          </div>
        )}
      </div>

      {/* Three-Operation Grid: Retain + Recall + Reflect */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* 1. RETAIN FORM */}
        <form
          onSubmit={(e) => void handleRetainSubmit(e)}
          aria-label="Retain synthetic offboarding experience"
          className="xl:col-span-5 rounded-xl border border-slate-800 bg-navy-950/75 p-5 space-y-4"
        >
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <FileCheck2 className="h-4 w-4 text-teal-300" aria-hidden="true" />
              <h3 className="text-sm font-semibold text-white uppercase tracking-wide">
                1. Retain Verified Experience
              </h3>
            </div>
            <button
              type="button"
              onClick={() => {
                setExperience(EXIT_001_PRESET);
                setRetainState({ status: 'idle' });
              }}
              className="text-xs font-mono text-teal-300 hover:text-teal-200 underline cursor-pointer"
            >
              Load EXIT-001 Preset
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <label className="block space-y-1">
              <span className="text-xs font-medium text-slate-300">Case ID</span>
              <input
                type="text"
                required
                value={experience.case_id}
                onChange={(e) => setExperience({ ...experience, case_id: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs font-mono text-white focus:border-teal-400 focus:outline-none"
              />
            </label>

            <label className="block space-y-1">
              <span className="text-xs font-medium text-slate-300">Verification Status</span>
              <select
                value={experience.verification_status}
                onChange={(e) =>
                  setExperience({
                    ...experience,
                    verification_status: e.target.value as VerificationStatus,
                  })
                }
                className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs font-mono text-white focus:border-teal-400 focus:outline-none"
              >
                <option value="VERIFIED">VERIFIED</option>
                <option value="UNVERIFIED">UNVERIFIED</option>
                <option value="PENDING">PENDING</option>
              </select>
            </label>

            <label className="block space-y-1">
              <span className="text-xs font-medium text-slate-300">Employee Role</span>
              <input
                type="text"
                required
                value={experience.employee_role}
                onChange={(e) => setExperience({ ...experience, employee_role: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-white focus:border-teal-400 focus:outline-none"
              />
            </label>

            <label className="block space-y-1">
              <span className="text-xs font-medium text-slate-300">Department</span>
              <input
                type="text"
                required
                value={experience.department}
                onChange={(e) => setExperience({ ...experience, department: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-white focus:border-teal-400 focus:outline-none"
              />
            </label>
          </div>

          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-300">Affected Resource</span>
            <input
              type="text"
              required
              value={experience.affected_resource}
              onChange={(e) => setExperience({ ...experience, affected_resource: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-white focus:border-teal-400 focus:outline-none"
            />
          </label>

          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-300">Failure Description</span>
            <textarea
              rows={2}
              required
              value={experience.failure_description}
              onChange={(e) =>
                setExperience({ ...experience, failure_description: e.target.value })
              }
              className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-white focus:border-teal-400 focus:outline-none"
            />
          </label>

          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-300">Verified Root Cause</span>
            <input
              type="text"
              value={experience.root_cause ?? ''}
              onChange={(e) => setExperience({ ...experience, root_cause: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-white focus:border-teal-400 focus:outline-none"
            />
          </label>

          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-300">Corrective Action</span>
            <input
              type="text"
              required
              value={experience.corrective_action}
              onChange={(e) => setExperience({ ...experience, corrective_action: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-white focus:border-teal-400 focus:outline-none"
            />
          </label>

          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-300">Verified Outcome</span>
            <input
              type="text"
              required
              value={experience.verified_outcome}
              onChange={(e) => setExperience({ ...experience, verified_outcome: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-white focus:border-teal-400 focus:outline-none"
            />
          </label>

          <button
            type="submit"
            disabled={retainState.status === 'loading'}
            className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-teal-600 hover:bg-teal-500 disabled:bg-slate-800 disabled:text-slate-400 px-4 py-2 text-xs font-semibold text-white transition-colors cursor-pointer"
          >
            {retainState.status === 'loading' ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                <span>Retaining Experience...</span>
              </>
            ) : (
              <>
                <BookOpenCheck className="h-4 w-4" aria-hidden="true" />
                <span>Retain Experience</span>
              </>
            )}
          </button>

          {retainState.status === 'error' && (
            <OperationErrorAlert
              title="Retain Failed"
              message={retainState.message}
              code={retainState.code}
              requestId={retainState.requestId}
            />
          )}

          {retainState.status === 'success' && (
            <div
              role="status"
              className="rounded-lg border border-emerald-500/35 bg-emerald-950/25 p-3.5 text-xs space-y-1.5"
            >
              <div className="flex items-center justify-between text-emerald-200 font-semibold">
                <span className="flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-300" aria-hidden="true" />
                  Experience Retained ({retainState.data.case_id})
                </span>
                <span className="font-mono text-[11px] uppercase px-1.5 py-0.5 rounded bg-emerald-500/15 border border-emerald-400/30">
                  {retainState.data.execution_mode}
                </span>
              </div>
              <div className="text-slate-300 font-mono text-[11px] space-y-0.5">
                <div>Bank: {retainState.data.bank_id}</div>
                <div>Items Stored: {retainState.data.items_count}</div>
                {retainState.data.redactions_applied && (
                  <div className="text-amber-300">Sensitive fields were automatically redacted.</div>
                )}
              </div>
            </div>
          )}
        </form>

        {/* 2. RECALL & 3. REFLECT COLUMN */}
        <div className="xl:col-span-7 space-y-6">
          {/* 2. RECALL PANEL */}
          <form
            onSubmit={(e) => void handleRecallSubmit(e)}
            aria-label="Recall historical offboarding experiences"
            className="rounded-xl border border-slate-800 bg-navy-950/75 p-5 space-y-4"
          >
            <div className="flex items-center gap-2">
              <Search className="h-4 w-4 text-teal-300" aria-hidden="true" />
              <h3 className="text-sm font-semibold text-white uppercase tracking-wide">
                2. Recall Relevant Precedents
              </h3>
            </div>

            <label className="block space-y-1">
              <span className="text-xs font-medium text-slate-300">Recall Search Query</span>
              <input
                type="text"
                required
                value={recallQuery}
                onChange={(e) => setRecallQuery(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-white focus:border-teal-400 focus:outline-none"
              />
            </label>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <label className="block space-y-1">
                <span className="text-xs font-medium text-slate-300">Role Filter</span>
                <input
                  type="text"
                  value={recallRole}
                  onChange={(e) => setRecallRole(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-white focus:border-teal-400 focus:outline-none"
                />
              </label>

              <label className="block space-y-1">
                <span className="text-xs font-medium text-slate-300">Department Filter</span>
                <input
                  type="text"
                  value={recallDept}
                  onChange={(e) => setRecallDept(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-white focus:border-teal-400 focus:outline-none"
                />
              </label>

              <label className="block space-y-1">
                <span className="text-xs font-medium text-slate-300">Search Budget</span>
                <select
                  value={recallBudget}
                  onChange={(e) => setRecallBudget(e.target.value as MemoryBudget)}
                  className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs font-mono text-white focus:border-teal-400 focus:outline-none"
                >
                  <option value="low">low</option>
                  <option value="mid">mid</option>
                  <option value="high">high</option>
                </select>
              </label>
            </div>

            <button
              type="submit"
              disabled={recallState.status === 'loading'}
              className="inline-flex items-center gap-2 rounded-lg bg-teal-600 hover:bg-teal-500 disabled:bg-slate-800 disabled:text-slate-400 px-4 py-2 text-xs font-semibold text-white transition-colors cursor-pointer"
            >
              {recallState.status === 'loading' ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                  <span>Recalling Memories...</span>
                </>
              ) : (
                <>
                  <Search className="h-4 w-4" aria-hidden="true" />
                  <span>Recall Precedents</span>
                </>
              )}
            </button>

            {recallState.status === 'error' && (
              <OperationErrorAlert
                title="Recall Failed"
                message={recallState.message}
                code={recallState.code}
                requestId={recallState.requestId}
              />
            )}

            {recallState.status === 'success' && (
              <div className="rounded-lg border border-slate-800 bg-navy-900/90 p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="font-semibold text-white">
                    Recall Results ({recallState.data.total_results})
                  </span>
                  <span className="font-mono text-[11px] text-teal-300 uppercase">
                    Mode: {recallState.data.execution_mode}
                  </span>
                </div>

                <CaseReferencesList references={recallState.data.case_references} />

                {recallState.data.results.length === 0 ? (
                  <p className="text-xs text-slate-400">
                    No matching historical experiences were found in bank{' '}
                    <code className="font-mono text-slate-300">{recallState.data.bank_id}</code>.
                  </p>
                ) : (
                  <ul className="space-y-2.5">
                    {recallState.data.results.map((item, idx) => (
                      <li
                        key={item.id ?? `${item.case_id ?? 'mem'}-${idx}`}
                        className="rounded-lg border border-slate-800 bg-navy-950/90 p-3 text-xs space-y-1.5"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono text-[11px] text-teal-300">
                            {item.memory_type ?? 'memory'}
                          </span>
                          {item.case_id && (
                            <span className="font-mono text-[11px] bg-teal-500/15 text-teal-200 border border-teal-400/30 px-1.5 py-0.5 rounded">
                              {item.case_id}
                            </span>
                          )}
                        </div>
                        <p className="text-slate-200 leading-relaxed whitespace-pre-line">
                          {item.text}
                        </p>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </form>

          {/* 3. REFLECT PANEL */}
          <form
            onSubmit={(e) => void handleReflectSubmit(e)}
            aria-label="Reflect on historical offboarding outcomes"
            className="rounded-xl border border-slate-800 bg-navy-950/75 p-5 space-y-4"
          >
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-teal-300" aria-hidden="true" />
              <h3 className="text-sm font-semibold text-white uppercase tracking-wide">
                3. Reflect &amp; Synthesize Recommendation
              </h3>
            </div>

            <label className="block space-y-1">
              <span className="text-xs font-medium text-slate-300">Reflection Question</span>
              <textarea
                rows={2}
                required
                value={reflectQuery}
                onChange={(e) => setReflectQuery(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-white focus:border-teal-400 focus:outline-none"
              />
            </label>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <label className="block space-y-1">
                <span className="text-xs font-medium text-slate-300">Target Role Context</span>
                <input
                  type="text"
                  value={reflectRole}
                  onChange={(e) => setReflectRole(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-white focus:border-teal-400 focus:outline-none"
                />
              </label>

              <label className="block space-y-1">
                <span className="text-xs font-medium text-slate-300">Target Department Context</span>
                <input
                  type="text"
                  value={reflectDept}
                  onChange={(e) => setReflectDept(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-white focus:border-teal-400 focus:outline-none"
                />
              </label>
            </div>

            <button
              type="submit"
              disabled={reflectState.status === 'loading'}
              className="inline-flex items-center gap-2 rounded-lg bg-teal-600 hover:bg-teal-500 disabled:bg-slate-800 disabled:text-slate-400 px-4 py-2 text-xs font-semibold text-white transition-colors cursor-pointer"
            >
              {reflectState.status === 'loading' ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                  <span>Reflecting on Memory Bank...</span>
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" aria-hidden="true" />
                  <span>Reflect on Lessons</span>
                </>
              )}
            </button>

            {reflectState.status === 'error' && (
              <OperationErrorAlert
                title="Reflect Failed"
                message={reflectState.message}
                code={reflectState.code}
                requestId={reflectState.requestId}
              />
            )}

            {reflectState.status === 'success' && (
              <div className="rounded-lg border border-slate-800 bg-navy-900/90 p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="font-semibold text-white">
                    Grounded Reflection ({reflectState.data.supporting_facts_count} supporting
                    fact(s))
                  </span>
                  <span className="font-mono text-[11px] text-teal-300 uppercase">
                    Mode: {reflectState.data.execution_mode}
                  </span>
                </div>

                <CaseReferencesList references={reflectState.data.case_references} />

                <div className="rounded-lg border border-slate-800 bg-navy-950/90 p-3.5 text-xs text-slate-200 leading-relaxed whitespace-pre-line">
                  {reflectState.data.reflection || 'No reflection narrative returned.'}
                </div>
              </div>
            )}
          </form>
        </div>
      </div>
    </section>
  );
}

function MemoryConnectivityBanner({
  statusState,
}: {
  statusState: AsyncOpState<MemoryStatusResponse>;
}) {
  if (statusState.status === 'loading') {
    return (
      <div
        role="status"
        className="rounded-lg border border-slate-800 bg-navy-950/70 px-4 py-3 flex items-center gap-3 text-xs text-slate-300"
      >
        <Loader2 className="h-4 w-4 text-teal-300 animate-spin shrink-0" aria-hidden="true" />
        <span>Probing Hindsight memory bank configuration and connectivity...</span>
      </div>
    );
  }

  if (statusState.status === 'error') {
    return (
      <OperationErrorAlert
        title="Memory Status Endpoint Unreachable"
        message={statusState.message}
        code={statusState.code}
        requestId={statusState.requestId}
      />
    );
  }

  if (statusState.status !== 'success') {
    return null;
  }

  const info = statusState.data;
  const isHealthy = info.execution_status === 'ok' && info.reachable && info.bank_verified;

  return (
    <div
      className={`rounded-lg border px-4 py-3.5 text-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 ${
        isHealthy
          ? 'border-emerald-500/35 bg-emerald-950/20 text-slate-200'
          : 'border-amber-500/35 bg-amber-950/20 text-slate-200'
      }`}
    >
      <div className="space-y-1">
        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`font-semibold ${
              isHealthy ? 'text-emerald-200' : 'text-amber-200'
            }`}
          >
            {isHealthy
              ? 'Hindsight Memory Connected'
              : info.execution_status === 'unconfigured'
                ? 'Hindsight Credentials Not Configured'
                : 'Hindsight Provider Issue'}
          </span>
          <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-navy-900 border border-slate-700 text-teal-300">
            SDK v{info.sdk_version}
          </span>
          <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-navy-900 border border-slate-700 text-slate-300 uppercase">
            mode: {info.execution_mode}
          </span>
        </div>
        <p className="text-slate-300">{info.message}</p>
      </div>

      <div className="font-mono text-[11px] text-slate-400 sm:text-right shrink-0 space-y-0.5">
        <div>Bank: {info.bank_id}</div>
        <div>Host: {info.api_url}</div>
      </div>
    </div>
  );
}

function CaseReferencesList({ references }: { references: string[] }) {
  if (!references || references.length === 0) {
    return null;
  }
  return (
    <div className="flex flex-wrap items-center gap-1.5 text-xs">
      <span className="text-slate-400 inline-flex items-center gap-1">
        <Tag className="h-3.5 w-3.5 text-teal-300" aria-hidden="true" />
        Case References:
      </span>
      {references.map((ref) => (
        <span
          key={ref}
          className="font-mono text-[11px] bg-teal-500/15 text-teal-200 border border-teal-400/30 px-2 py-0.5 rounded"
        >
          {ref}
        </span>
      ))}
    </div>
  );
}

function OperationErrorAlert({
  title,
  message,
  code,
  requestId,
}: {
  title: string;
  message: string;
  code?: string;
  requestId?: string | null;
}) {
  return (
    <div
      role="alert"
      className="rounded-lg border border-amber-500/40 bg-amber-950/30 p-3.5 text-xs space-y-1"
    >
      <div className="flex items-center justify-between gap-2 font-semibold text-amber-200">
        <span className="flex items-center gap-1.5">
          <AlertCircle className="h-4 w-4 text-amber-300 shrink-0" aria-hidden="true" />
          {title}
        </span>
        {code && (
          <span className="font-mono text-[11px] bg-amber-500/15 px-1.5 py-0.5 rounded border border-amber-400/30">
            {code}
          </span>
        )}
      </div>
      <p className="text-slate-200">{message}</p>
      {requestId && (
        <div className="font-mono text-[11px] text-slate-400">Request ID: {requestId}</div>
      )}
    </div>
  );
}

