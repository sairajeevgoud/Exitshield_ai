import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  BarChart3,
  BookOpenCheck,
  Brain,
  CheckCircle2,
  ClipboardCheck,
  Copy,
  Download,
  FileText,
  GitCompare,
  Loader2,
  Network,
  Plus,
  RefreshCw,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  UserPlus,
  Users,
} from 'lucide-react';
import {
  addEmployeeAsset,
  assessExitCase,
  closeExitCase,
  createEmployee,
  createExitCase,
  getControlledEvaluation,
  getExitAssuranceReport,
  getExitCaseDetail,
  getTwoCaseSummary,
  listEmployees,
  listExitCases,
  resetTwoCaseDemo,
  submitCaseFeedback,
  verifyChecklistItem,
} from '../api/offboarding';
import { MemoryApiError } from '../api/memory';
import type {
  ChecklistItem,
  ControlledEvaluationReport,
  CriticalityLevel,
  Employee,
  ExitAssuranceReport,
  ExitCaseDetail,
  ExitCaseSummary,
  ExitType,
  ItemVerificationStatus,
  ReviewerFeedbackCreateInput,
  SystemAssetCreateInput,
  TwoCaseLearningComparison,
} from '../types/offboarding';
import { DependencyGraphView } from './DependencyGraphView';

type WorkbenchTab =
  | 'checklist'
  | 'graph'
  | 'employees'
  | 'feedback'
  | 'report'
  | 'evaluation';

function formatError(err: unknown): string {
  if (err instanceof MemoryApiError) {
    return `[${err.code}] ${err.message}`;
  }
  if (err instanceof Error && err.message) {
    return err.message;
  }
  return 'Request failed.';
}

function riskBadgeClass(level: string): string {
  switch (level) {
    case 'CRITICAL':
      return 'bg-rose-500/15 text-rose-200 border-rose-400/40';
    case 'HIGH':
      return 'bg-amber-500/15 text-amber-200 border-amber-400/40';
    case 'MEDIUM':
      return 'bg-sky-500/15 text-sky-200 border-sky-400/40';
    case 'LOW':
      return 'bg-emerald-500/15 text-emerald-200 border-emerald-400/40';
    default:
      return 'bg-slate-800 text-slate-300 border-slate-700';
  }
}

function triggerFileDownload(filename: string, content: string, mimeType: string) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  URL.revokeObjectURL(url);
}

const DEFAULT_CASE1_FEEDBACK: ReviewerFeedbackCreateInput = {
  lesson_case_id: 'EXIT-002',
  affected_resource: 'Staging Alerting Webhook',
  failure_description:
    'Staging Alerting Webhook incoming token and personal developer tunnel config stayed active outside central SSO after Engineering offboarding.',
  root_cause: 'Workspace incoming webhooks were not tracked in central SSO deprovisioning.',
  corrective_action:
    'Security reviewer audited workspace integrations and rotated the staging webhook secret.',
  verified_outcome: 'Staging Alerting Webhook access confirmed rotated and disabled.',
  verification_status: 'VERIFIED',
  reviewer_name: 'Rohan Verma (Synthetic)',
  retain_to_memory: true,
};

function makeFreshUniqueLesson(): ReviewerFeedbackCreateInput {
  const stamp = new Date().toISOString().replace(/[-:TZ.]/g, '').slice(2, 12);
  return {
    lesson_case_id: `EXIT-LIVE-${stamp}`,
    affected_resource: 'External Vendor Procurement Portal',
    failure_description:
      'Direct local admin login on External Vendor Procurement Portal persisted after SSO deactivation because the portal was not federated.',
    root_cause: 'Non-federated vendor SaaS portals lacked offboarding checklist linkage.',
    corrective_action:
      'Compliance reviewer suspended direct admin login and transferred procurement approval role.',
    verified_outcome: 'External Vendor Procurement Portal direct admin credential verified revoked.',
    verification_status: 'VERIFIED',
    reviewer_name: 'Rohan Verma (Synthetic)',
    retain_to_memory: true,
  };
}

export function OffboardingWorkspace({
  onMemoryActivity,
}: {
  onMemoryActivity?: () => void;
}) {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [cases, setCases] = useState<ExitCaseSummary[]>([]);
  const [selectedCaseId, setSelectedCaseId] = useState<number | null>(null);
  const [activeCase, setActiveCase] = useState<ExitCaseDetail | null>(null);
  const [report, setReport] = useState<ExitAssuranceReport | null>(null);
  const [twoCaseDelta, setTwoCaseDelta] = useState<TwoCaseLearningComparison | null>(null);
  const [evalReport, setEvalReport] = useState<ControlledEvaluationReport | null>(null);

  const [activeTab, setActiveTab] = useState<WorkbenchTab>('checklist');
  const [loadingWorkspace, setLoadingWorkspace] = useState(true);
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [successBanner, setSuccessBanner] = useState<string | null>(null);

  // Forms & Reviewer State
  const [showNewEmployee, setShowNewEmployee] = useState(false);
  const [showNewCase, setShowNewCase] = useState(false);
  const [reviewerName, setReviewerName] = useState('Rohan Verma (Synthetic)');
  const [reviewerNoteDraft, setReviewerNoteDraft] = useState('');
  const [feedbackForm, setFeedbackForm] = useState<ReviewerFeedbackCreateInput>(DEFAULT_CASE1_FEEDBACK);

  const [newEmpCode, setNewEmpCode] = useState('EMP-SYN-04');
  const [newEmpName, setNewEmpName] = useState('');
  const [newEmpEmail, setNewEmpEmail] = useState('');
  const [newEmpRole, setNewEmpRole] = useState('Software Engineer');
  const [newEmpDept, setNewEmpDept] = useState('Engineering');
  const [newEmpManager, setNewEmpManager] = useState('Vikram Kulkarni (Synthetic)');
  const [newEmpAssetName, setNewEmpAssetName] = useState('Source code repository');

  // Add Asset Form inside Employee Workspace
  const [assetTargetEmpId, setAssetTargetEmpId] = useState<number | null>(null);
  const [assetForm, setAssetForm] = useState<SystemAssetCreateInput>({
    system_name: '',
    category: 'CLOUD_INFRA',
    auth_type: 'NON_SSO_CREDENTIAL',
    access_level: 'ADMIN',
    is_sole_owner: false,
    continuity_criticality: 'HIGH',
    downstream_dependency: '',
  });

  const [newCaseCode, setNewCaseCode] = useState('CASE-003');
  const [newCaseEmpId, setNewCaseEmpId] = useState<number>(0);
  const [newCaseType, setNewCaseType] = useState<ExitType>('VOLUNTARY_RESIGNATION');
  const [newCaseDate, setNewCaseDate] = useState('2026-12-24');

  const refreshAll = useCallback(
    async (preferredCaseId?: number) => {
      setErrorBanner(null);
      try {
        const [empList, caseList] = await Promise.all([listEmployees(), listExitCases()]);
        setEmployees(empList);
        setCases(caseList);
        if (empList.length > 0 && newCaseEmpId === 0) {
          setNewCaseEmpId(empList[0].id);
        }

        const targetId =
          preferredCaseId ??
          (selectedCaseId && caseList.some((c) => c.id === selectedCaseId)
            ? selectedCaseId
            : caseList[0]?.id ?? null);

        setSelectedCaseId(targetId);

        if (targetId !== null) {
          const detail = await getExitCaseDetail(targetId);
          setActiveCase(detail);
        } else {
          setActiveCase(null);
        }

        try {
          const delta = await getTwoCaseSummary();
          setTwoCaseDelta(delta);
        } catch {
          setTwoCaseDelta(null);
        }
      } catch (err) {
        setErrorBanner(formatError(err));
      } finally {
        setLoadingWorkspace(false);
      }
    },
    [newCaseEmpId, selectedCaseId],
  );

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  // Derived application-level executive metrics (zero fabricated stats)
  const executiveMetrics = useMemo(() => {
    const totalCases = cases.length;
    const closedCases = cases.filter((c) => c.status === 'CLOSED').length;
    const totalControls = cases.reduce((acc, c) => acc + c.checklist_total, 0);
    const verifiedControls = cases.reduce((acc, c) => acc + c.checklist_verified, 0);
    const unresolvedControls = Math.max(0, totalControls - verifiedControls);
    const uniqueRecalled = new Set<string>();
    for (const c of cases) {
      for (const ref of c.recalled_case_refs) {
        uniqueRecalled.add(ref);
      }
    }
    const retainedLessonsCount = cases.reduce((acc, c) => acc + c.feedback_count, 0);
    const criticalUnresolvedOnActive = activeCase
      ? activeCase.checklist_items.filter(
          (i) =>
            (i.priority === 'CRITICAL' || i.priority === 'HIGH') &&
            (i.verification_status === 'PENDING' || i.verification_status === 'FLAGGED_GAP'),
        ).length
      : 0;

    return {
      totalCases,
      closedCases,
      openOrActiveCases: totalCases - closedCases,
      totalControls,
      verifiedControls,
      unresolvedControls,
      criticalUnresolvedOnActive,
      uniqueRecalledList: Array.from(uniqueRecalled),
      retainedLessonsCount,
    };
  }, [activeCase, cases]);

  async function selectCase(caseId: number) {
    setSelectedCaseId(caseId);
    setReport(null);
    setErrorBanner(null);
    setSuccessBanner(null);
    try {
      const detail = await getExitCaseDetail(caseId);
      setActiveCase(detail);
    } catch (err) {
      setErrorBanner(formatError(err));
    }
  }

  async function handleAssess(memoryEnabled: boolean) {
    if (!activeCase) return;
    setActionLoading(memoryEnabled ? 'assess_on' : 'assess_off');
    setErrorBanner(null);
    setSuccessBanner(null);
    try {
      const updated = await assessExitCase(activeCase.id, memoryEnabled, 'mid');
      setActiveCase(updated);
      setReport(null);
      await refreshAll(updated.id);
      if (memoryEnabled) {
        onMemoryActivity?.();
      }
      setSuccessBanner(
        memoryEnabled
          ? `Assessed ${updated.case_code} with Hindsight memory (${updated.comparison_summary?.hindsight_execution_mode ?? 'live'}): recalled ${updated.recalled_case_refs.join(', ') || '0 relevant cases'}.`
          : `Assessed ${updated.case_code} in Memory-Disabled Baseline mode for controlled comparison.`,
      );
    } catch (err) {
      setErrorBanner(formatError(err));
    } finally {
      setActionLoading(null);
    }
  }

  async function handleVerifyItem(itemId: number, status: ItemVerificationStatus) {
    if (!activeCase) return;
    setActionLoading(`verify-${itemId}`);
    setErrorBanner(null);
    try {
      const updated = await verifyChecklistItem(
        activeCase.id,
        itemId,
        status,
        reviewerName,
        reviewerNoteDraft || undefined,
      );
      setActiveCase(updated);
      await refreshAll(updated.id);
    } catch (err) {
      setErrorBanner(formatError(err));
    } finally {
      setActionLoading(null);
    }
  }

  async function handleVerifyAll() {
    if (!activeCase) return;
    setActionLoading('verify-all');
    setErrorBanner(null);
    try {
      let latest = activeCase;
      for (const item of activeCase.checklist_items) {
        if (item.verification_status === 'PENDING') {
          latest = await verifyChecklistItem(
            activeCase.id,
            item.id,
            'VERIFIED',
            reviewerName,
            reviewerNoteDraft || 'Verified during offboarding assurance review.',
          );
        }
      }
      setActiveCase(latest);
      await refreshAll(latest.id);
      setSuccessBanner(`All pending checklist controls verified on ${latest.case_code}.`);
    } catch (err) {
      setErrorBanner(formatError(err));
    } finally {
      setActionLoading(null);
    }
  }

  async function handleSubmitFeedback(e: FormEvent) {
    e.preventDefault();
    if (!activeCase) return;
    setActionLoading('feedback');
    setErrorBanner(null);
    setSuccessBanner(null);
    try {
      const res = await submitCaseFeedback(activeCase.id, feedbackForm);
      setActiveCase(res.exit_case);
      await refreshAll(res.exit_case.id);
      onMemoryActivity?.();
      setSuccessBanner(
        res.feedback.retained_in_hindsight
          ? `Verified lesson ${res.feedback.lesson_case_id} retained into Hindsight (${res.feedback.hindsight_execution_mode}). Assess the next relevant exit case to observe live recall!`
          : `Feedback ${res.feedback.lesson_case_id} recorded locally (not retained into Hindsight).`,
      );
    } catch (err) {
      setErrorBanner(formatError(err));
    } finally {
      setActionLoading(null);
    }
  }

  async function handleCloseCase() {
    if (!activeCase) return;
    setActionLoading('close');
    setErrorBanner(null);
    setSuccessBanner(null);
    try {
      const updated = await closeExitCase(
        activeCase.id,
        reviewerName,
        'Verified controls and signed off case.',
      );
      setActiveCase(updated);
      await refreshAll(updated.id);
      setSuccessBanner(`Exit case ${updated.case_code} signed off and CLOSED.`);
    } catch (err) {
      setErrorBanner(formatError(err));
    } finally {
      setActionLoading(null);
    }
  }

  async function handleLoadReport() {
    if (!activeCase) return;
    setActiveTab('report');
    setActionLoading('report');
    setErrorBanner(null);
    try {
      const rep = await getExitAssuranceReport(activeCase.id);
      setReport(rep);
    } catch (err) {
      setErrorBanner(formatError(err));
    } finally {
      setActionLoading(null);
    }
  }

  async function handleLoadEvaluation() {
    setActiveTab('evaluation');
    setActionLoading('evaluation');
    setErrorBanner(null);
    try {
      const res = await getControlledEvaluation();
      setEvalReport(res);
    } catch (err) {
      setErrorBanner(formatError(err));
    } finally {
      setActionLoading(null);
    }
  }

  async function handleResetDemo() {
    setActionLoading('reset');
    setErrorBanner(null);
    setSuccessBanner(null);
    try {
      await resetTwoCaseDemo();
      setReport(null);
      await refreshAll();
      setSuccessBanner(
        'Reset CASE-001 and CASE-002 local SQLite assessment state back to OPEN (Hindsight memory preserved).',
      );
    } catch (err) {
      setErrorBanner(formatError(err));
    } finally {
      setActionLoading(null);
    }
  }

  async function handleCreateEmployee(e: FormEvent) {
    e.preventDefault();
    setActionLoading('create-emp');
    setErrorBanner(null);
    try {
      const created = await createEmployee({
        employee_code: newEmpCode,
        full_name: newEmpName,
        email: newEmpEmail,
        role: newEmpRole,
        department: newEmpDept,
        clearance_tier: 'ELEVATED',
        employment_type: 'FULL_TIME',
        manager_name: newEmpManager,
        assets: [
          {
            system_name: newEmpAssetName,
            category: 'SOURCE_CODE',
            auth_type: 'NON_SSO_CREDENTIAL',
            access_level: 'ADMIN',
            is_sole_owner: false,
            continuity_criticality: 'HIGH',
            downstream_dependency: 'Engineering Delivery',
          },
        ],
      });
      setShowNewEmployee(false);
      setNewEmpName('');
      setNewEmpEmail('');
      setNewCaseEmpId(created.id);
      await refreshAll();
      setSuccessBanner(`Created synthetic employee ${created.full_name} (${created.employee_code}).`);
    } catch (err) {
      setErrorBanner(formatError(err));
    } finally {
      setActionLoading(null);
    }
  }

  async function handleAddAssetSubmit(e: FormEvent, empId: number) {
    e.preventDefault();
    setActionLoading(`asset-${empId}`);
    setErrorBanner(null);
    try {
      await addEmployeeAsset(empId, assetForm);
      setAssetTargetEmpId(null);
      setAssetForm({
        system_name: '',
        category: 'CLOUD_INFRA',
        auth_type: 'NON_SSO_CREDENTIAL',
        access_level: 'ADMIN',
        is_sole_owner: false,
        continuity_criticality: 'HIGH',
        downstream_dependency: '',
      });
      await refreshAll();
      setSuccessBanner('Attached new application entitlement to synthetic employee.');
    } catch (err) {
      setErrorBanner(formatError(err));
    } finally {
      setActionLoading(null);
    }
  }

  async function handleCreateExitCase(e: FormEvent) {
    e.preventDefault();
    setActionLoading('create-case');
    setErrorBanner(null);
    try {
      const created = await createExitCase({
        case_code: newCaseCode,
        employee_id: newCaseEmpId,
        exit_type: newCaseType,
        target_exit_date: newCaseDate,
        initiated_by: reviewerName,
      });
      setShowNewCase(false);
      await refreshAll(created.id);
      setActiveTab('checklist');
      setSuccessBanner(`Opened exit case ${created.case_code} for ${created.employee.full_name}.`);
    } catch (err) {
      setErrorBanner(formatError(err));
    } finally {
      setActionLoading(null);
    }
  }

  function handleInitiateExitForEmployee(emp: Employee) {
    const nextNum = cases.length + 1;
    setNewCaseCode(`CASE-${String(nextNum).padStart(3, '0')}`);
    setNewCaseEmpId(emp.id);
    setShowNewCase(true);
    setActiveTab('checklist');
  }

  if (loadingWorkspace) {
    return (
      <div className="rounded-xl border border-slate-800 bg-navy-900/75 p-6 flex items-center gap-3 text-sm text-slate-300">
        <Loader2 className="h-5 w-5 text-teal-300 animate-spin" aria-hidden="true" />
        <span>Loading ExitShield AI offboarding workspace...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Application-Derived Executive Telemetry Cards (Zero Fake Stats) */}
      <section
        aria-label="Live application assurance metrics"
        className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4"
      >
        <div className="rounded-xl border border-slate-800 bg-navy-900/80 p-4 space-y-1">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Employee Exit Cases
          </div>
          <div className="text-2xl font-bold text-white font-mono">
            {executiveMetrics.totalCases}
          </div>
          <div className="text-xs text-slate-400">
            {executiveMetrics.openOrActiveCases} active • {executiveMetrics.closedCases} closed
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-navy-900/80 p-4 space-y-1">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Unresolved Controls
          </div>
          <div
            className={`text-2xl font-bold font-mono ${
              executiveMetrics.unresolvedControls > 0 ? 'text-amber-300' : 'text-emerald-300'
            }`}
          >
            {executiveMetrics.unresolvedControls}
          </div>
          <div className="text-xs text-slate-400">
            {activeCase
              ? `${executiveMetrics.criticalUnresolvedOnActive} critical/high open on ${activeCase.case_code}`
              : 'Across assessed exit cases'}
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-navy-900/80 p-4 space-y-1">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Verified Controls
          </div>
          <div className="text-2xl font-bold text-emerald-300 font-mono">
            {executiveMetrics.verifiedControls}/{executiveMetrics.totalControls}
          </div>
          <div className="text-xs text-slate-400">Human-verified offboarding checks</div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-navy-900/80 p-4 space-y-1">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Hindsight Historical Evidence
          </div>
          <div className="text-2xl font-bold text-teal-300 font-mono">
            {executiveMetrics.uniqueRecalledList.length} recalled / {executiveMetrics.retainedLessonsCount} retained
          </div>
          <div className="text-xs text-slate-400 truncate">
            {executiveMetrics.uniqueRecalledList.length > 0
              ? `Cases: ${executiveMetrics.uniqueRecalledList.join(', ')}`
              : 'Run case assessment to recall memory'}
          </div>
        </div>
      </section>

      {/* Two-Case Persistent Learning Tracker */}
      {twoCaseDelta && (
        <section
          aria-label="Two-case persistent learning tracker"
          className={`rounded-xl border p-5 space-y-3 ${twoCaseDelta.learning_verified
            ? 'border-emerald-500/40 bg-emerald-950/20'
            : 'border-teal-500/35 bg-navy-900/80'
            }`}
        >
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2.5">
              <Brain className="h-5 w-5 text-teal-300" aria-hidden="true" />
              <h2 className="text-base font-semibold text-white">
                Two-Case Offboarding Learning Demonstration (Real Hindsight Memory)
              </h2>
              <span
                className={`text-[11px] font-mono px-2 py-0.5 rounded border ${twoCaseDelta.learning_verified
                  ? 'bg-emerald-500/20 text-emerald-200 border-emerald-400/40'
                  : 'bg-teal-500/15 text-teal-200 border-teal-400/30'
                  }`}
              >
                {twoCaseDelta.learning_verified ? 'LEARNING VERIFIED' : 'READY FOR DEMO'}
              </span>
            </div>

            <button
              type="button"
              onClick={() => void handleResetDemo()}
              disabled={actionLoading === 'reset'}
              className="inline-flex items-center gap-1.5 self-start md:self-auto rounded-lg border border-slate-700 bg-navy-800 hover:border-teal-400/50 px-3 py-1.5 text-xs font-medium text-slate-200 cursor-pointer"
            >
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Reset Two-Case Demo</span>
            </button>
          </div>

          <p className="text-xs text-slate-300">{twoCaseDelta.summary}</p>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
            <div className="rounded-lg bg-navy-950/80 border border-slate-800 p-3 space-y-1">
              <div className="text-slate-400 font-mono uppercase text-[10px]">
                1. {twoCaseDelta.case_one_code} ({twoCaseDelta.case_one_status})
              </div>
              <div className="text-slate-200">
                Recalled Cases:{' '}
                <span className="font-mono text-teal-300">
                  {twoCaseDelta.case_one_recalled_refs.join(', ') || 'None yet'}
                </span>
              </div>
              <div className="text-slate-400">
                Memory-Derived Items: {twoCaseDelta.case_one_memory_items}
              </div>
            </div>

            <div className="rounded-lg bg-navy-950/80 border border-slate-800 p-3 space-y-1">
              <div className="text-slate-400 font-mono uppercase text-[10px]">
                2. Case 1 Verified Feedback → Retain
              </div>
              <div className="text-slate-200">
                Retained Lessons:{' '}
                <span className="font-mono text-amber-300">
                  {twoCaseDelta.feedback_lessons_retained.join(', ') || 'Pending submission'}
                </span>
              </div>
              <div className="text-slate-400">Persists directly into Hindsight Cloud</div>
            </div>

            <div className="rounded-lg bg-navy-950/80 border border-slate-800 p-3 space-y-1">
              <div className="text-slate-400 font-mono uppercase text-[10px]">
                3. {twoCaseDelta.case_two_code} ({twoCaseDelta.case_two_status})
              </div>
              <div className="text-slate-200">
                Recalled Cases:{' '}
                <span className="font-mono text-emerald-300">
                  {twoCaseDelta.case_two_recalled_refs.join(', ') || 'None yet'}
                </span>
              </div>
              <div className="text-slate-400">
                Newly Learned Refs:{' '}
                <span className="font-mono text-emerald-300">
                  {twoCaseDelta.newly_learned_refs_in_case_two.join(', ') || '—'}
                </span>
              </div>
            </div>
          </div>
        </section>
      )}

      {/* Alerts */}
      {errorBanner && (
        <div
          role="alert"
          className="rounded-xl border border-amber-500/45 bg-amber-950/30 p-4 text-xs text-amber-100 flex items-center gap-2.5"
        >
          <AlertTriangle className="h-4 w-4 text-amber-300 shrink-0" aria-hidden="true" />
          <span>{errorBanner}</span>
        </div>
      )}

      {successBanner && (
        <div
          role="status"
          className="rounded-xl border border-emerald-500/40 bg-emerald-950/25 p-4 text-xs text-emerald-100 flex items-center gap-2.5"
        >
          <CheckCircle2 className="h-4 w-4 text-emerald-300 shrink-0" aria-hidden="true" />
          <span>{successBanner}</span>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* LEFT RAIL: Exit Cases & Quick Employee Directory */}
        <div className="xl:col-span-4 space-y-5">
          <section className="rounded-xl border border-slate-800 bg-navy-900/80 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <ClipboardCheck className="h-4 w-4 text-teal-300" aria-hidden="true" />
                <span>Exit Cases ({cases.length})</span>
              </h3>
              <button
                type="button"
                onClick={() => setShowNewCase((prev) => !prev)}
                className="inline-flex items-center gap-1 rounded-md border border-teal-400/35 bg-teal-500/15 px-2.5 py-1 text-xs font-medium text-teal-200 hover:bg-teal-500/25 cursor-pointer"
              >
                <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                <span>New Case</span>
              </button>
            </div>

            {showNewCase && (
              <form
                onSubmit={(e) => void handleCreateExitCase(e)}
                className="rounded-lg border border-slate-700 bg-navy-950 p-3 space-y-2.5 text-xs"
              >
                <div className="font-semibold text-teal-200">Initiate Synthetic Exit Case</div>
                <input
                  type="text"
                  required
                  placeholder="Case Code (e.g. CASE-003)"
                  value={newCaseCode}
                  onChange={(e) => setNewCaseCode(e.target.value)}
                  className="w-full rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white font-mono"
                />
                <select
                  value={newCaseEmpId}
                  onChange={(e) => setNewCaseEmpId(Number(e.target.value))}
                  className="w-full rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white"
                >
                  {employees.map((emp) => (
                    <option key={emp.id} value={emp.id}>
                      {emp.employee_code} — {emp.full_name}
                    </option>
                  ))}
                </select>
                <select
                  value={newCaseType}
                  onChange={(e) => setNewCaseType(e.target.value as ExitType)}
                  className="w-full rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white"
                >
                  <option value="VOLUNTARY_RESIGNATION">VOLUNTARY_RESIGNATION</option>
                  <option value="URGENT_TERMINATION">URGENT_TERMINATION</option>
                  <option value="CONTRACTOR_COMPLETION">CONTRACTOR_COMPLETION</option>
                  <option value="ROLE_TRANSFER">ROLE_TRANSFER</option>
                </select>
                <input
                  type="date"
                  required
                  value={newCaseDate}
                  onChange={(e) => setNewCaseDate(e.target.value)}
                  className="w-full rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white"
                />
                <button
                  type="submit"
                  disabled={actionLoading === 'create-case'}
                  className="w-full rounded bg-teal-600 hover:bg-teal-500 py-1.5 font-semibold text-white cursor-pointer"
                >
                  Create Exit Case
                </button>
              </form>
            )}

            <ul className="space-y-2">
              {cases.map((c) => {
                const isSelected = c.id === selectedCaseId;
                return (
                  <li key={c.id}>
                    <button
                      type="button"
                      onClick={() => void selectCase(c.id)}
                      className={`w-full text-left rounded-lg border p-3 transition-colors cursor-pointer space-y-1.5 ${isSelected
                        ? 'border-teal-400/55 bg-teal-500/12'
                        : 'border-slate-800 bg-navy-950/75 hover:border-slate-700'
                        }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-xs font-semibold text-white">
                          {c.case_code}
                        </span>
                        <span
                          className={`text-[10px] font-mono px-1.5 py-0.5 rounded border ${riskBadgeClass(
                            c.risk_level,
                          )}`}
                        >
                          {c.risk_level} ({c.risk_score})
                        </span>
                      </div>
                      <div className="text-xs font-medium text-slate-200">{c.employee_name}</div>
                      <div className="text-[11px] text-slate-400">
                        {c.employee_role} • {c.status}
                      </div>
                      <div className="flex items-center justify-between text-[11px] text-slate-400 pt-1">
                        <span>
                          Verified: {c.checklist_verified}/{c.checklist_total}
                        </span>
                        {c.recalled_case_refs.length > 0 && (
                          <span className="font-mono text-teal-300">
                            Memory: {c.recalled_case_refs.join(', ')}
                          </span>
                        )}
                      </div>
                    </button>
                  </li>
                );
              })}
            </ul>
          </section>

          {/* Compact Employee Summary Rail */}
          <section className="rounded-xl border border-slate-800 bg-navy-900/80 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <Users className="h-4 w-4 text-teal-300" aria-hidden="true" />
                <span>Synthetic Employees ({employees.length})</span>
              </h3>
              <button
                type="button"
                onClick={() => setActiveTab('employees')}
                className="text-xs font-mono text-teal-300 underline cursor-pointer"
              >
                Open Workspace
              </button>
            </div>

            <ul className="space-y-2 text-xs">
              {employees.map((emp) => (
                <li
                  key={emp.id}
                  className="rounded-lg border border-slate-800 bg-navy-950/70 p-2.5 space-y-0.5"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-medium text-slate-200">{emp.full_name}</span>
                    <span className="font-mono text-[10px] text-slate-400">{emp.employee_code}</span>
                  </div>
                  <div className="text-[11px] text-slate-400">
                    {emp.role} • {emp.assets.length} app(s) • {emp.status}
                  </div>
                </li>
              ))}
            </ul>
          </section>
        </div>

        {/* RIGHT PANEL: Active Case & Enterprise Workbench */}
        <div className="xl:col-span-8">
          {!activeCase ? (
            <div className="rounded-xl border border-slate-800 bg-navy-900/70 p-8 text-center text-sm text-slate-400">
              Select or create an exit case to begin risk analysis and adaptive offboarding.
            </div>
          ) : (
            <section className="rounded-xl border border-slate-800 bg-navy-900/80 p-6 space-y-5">
              {/* Case Header & Assessment Controls */}
              <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 border-b border-slate-800 pb-5">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs px-2 py-0.5 rounded bg-teal-500/15 border border-teal-400/35 text-teal-200">
                      {activeCase.case_code}
                    </span>
                    <h2 className="text-lg font-semibold text-white">
                      {activeCase.employee.full_name}
                    </h2>
                    <span
                      title={activeCase.risk_score_methodology ?? 'Heuristic Risk Index (non-probabilistic)'}
                      className={`text-xs font-mono px-2 py-0.5 rounded border ${riskBadgeClass(
                        activeCase.risk_level,
                      )}`}
                    >
                      {activeCase.risk_level} ({activeCase.risk_score}/100 Heuristic)
                    </span>
                    <span className="text-xs font-mono px-2 py-0.5 rounded bg-navy-950 border border-slate-700 text-slate-300">
                      {activeCase.status}
                    </span>
                  </div>
                  <p className="text-xs text-slate-300">
                    {activeCase.employee.role} • {activeCase.employee.department} •{' '}
                    {activeCase.exit_type.replace(/_/g, ' ')} • Target Exit:{' '}
                    {activeCase.target_exit_date}
                  </p>
                  {activeCase.reasoning_mode && (
                    <div className="text-[11px] font-mono text-teal-300">
                      Execution Mode: {activeCase.reasoning_mode}
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => void handleAssess(true)}
                    disabled={actionLoading !== null}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 hover:bg-teal-500 disabled:bg-slate-800 px-3.5 py-2 text-xs font-semibold text-white cursor-pointer"
                  >
                    {actionLoading === 'assess_on' ? (
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                    ) : (
                      <Sparkles className="h-4 w-4" aria-hidden="true" />
                    )}
                    <span>Assess with Hindsight Memory</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => void handleAssess(false)}
                    disabled={actionLoading !== null}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-navy-800 hover:border-amber-400/50 px-3 py-2 text-xs font-medium text-slate-200 cursor-pointer"
                  >
                    {actionLoading === 'assess_off' ? (
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                    ) : (
                      <GitCompare className="h-4 w-4 text-amber-300" aria-hidden="true" />
                    )}
                    <span>Run Memory-Disabled Baseline</span>
                  </button>
                </div>
              </div>

              {/* Workbench Tabs */}
              <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3" role="tablist">
                <TabButton
                  active={activeTab === 'checklist'}
                  onClick={() => setActiveTab('checklist')}
                  icon={ShieldCheck}
                  label={`Checklist & Compare (${activeCase.checklist_items.length})`}
                />
                <TabButton
                  active={activeTab === 'graph'}
                  onClick={() => setActiveTab('graph')}
                  icon={Network}
                  label={`Access Graph & Risks (${activeCase.risk_findings.length})`}
                />
                <TabButton
                  active={activeTab === 'employees'}
                  onClick={() => setActiveTab('employees')}
                  icon={Users}
                  label={`Employees & Apps (${employees.length})`}
                />
                <TabButton
                  active={activeTab === 'feedback'}
                  onClick={() => setActiveTab('feedback')}
                  icon={BookOpenCheck}
                  label={`Learning Feedback (${activeCase.feedback_entries.length})`}
                />
                <TabButton
                  active={activeTab === 'report'}
                  onClick={() => void handleLoadReport()}
                  icon={FileText}
                  label="Assurance Report"
                />
                <TabButton
                  active={activeTab === 'evaluation'}
                  onClick={() => void handleLoadEvaluation()}
                  icon={BarChart3}
                  label="M07 Evaluation"
                />
              </div>

              {/* TAB 1: ADAPTIVE CHECKLIST, 3-WAY COMPARISON & HUMAN VERIFICATION */}
              {activeTab === 'checklist' && (
                <div className="space-y-5">
                  {activeCase.checklist_items.length === 0 ? (
                    <div className="rounded-xl border border-slate-800 bg-navy-950/75 p-6 text-center space-y-2">
                      <p className="text-sm text-slate-200 font-medium">
                        {activeCase.case_code} has not been assessed yet.
                      </p>
                      <p className="text-xs text-slate-400">
                        Click <strong>Assess with Hindsight Memory</strong> to run real Recall &amp;
                        Reflect, generate the adaptive checklist, and inspect the 3-way comparison.
                      </p>
                    </div>
                  ) : (
                    <>
                      {/* FR-08 Explicit 3-Way Attribution Panel */}
                      {activeCase.comparison_summary && (
                        <div className="space-y-3">
                          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                            <div className="rounded-xl border border-slate-800 bg-navy-950/80 p-3.5 space-y-1">
                              <div className="text-slate-400 font-semibold">
                                1. Baseline Policy Controls
                              </div>
                              <div className="text-lg font-bold font-mono text-slate-200">
                                {activeCase.comparison_summary.baseline_item_count}
                              </div>
                              <div className="text-[11px] text-slate-400">
                                Standard SSO, VPN, device &amp; HR sign-off
                              </div>
                            </div>

                            <div className="rounded-xl border border-amber-500/35 bg-amber-950/15 p-3.5 space-y-1">
                              <div className="text-amber-200 font-semibold">
                                2. Current Resource Analysis
                              </div>
                              <div className="text-lg font-bold font-mono text-amber-300">
                                +{activeCase.comparison_summary.resource_analysis_item_count ?? activeCase.comparison_summary.continuity_item_count}
                              </div>
                              <div className="text-[11px] text-slate-300">
                                Derived from employee assets &amp; sole-owner continuity (not Hindsight)
                              </div>
                            </div>

                            <div className="rounded-xl border border-teal-500/40 bg-teal-950/20 p-3.5 space-y-1">
                              <div className="text-teal-200 font-semibold">
                                3. Hindsight Memory Controls
                              </div>
                              <div className="text-lg font-bold font-mono text-teal-300">
                                +{activeCase.comparison_summary.memory_derived_item_count}
                              </div>
                              <div className="text-[11px] text-slate-300">
                                Supported by real recalled cases ({activeCase.comparison_summary.recalled_case_ids.join(', ') || 'None'})
                                {typeof activeCase.comparison_summary.filtered_irrelevant_count === 'number' &&
                                  activeCase.comparison_summary.filtered_irrelevant_count > 0 && (
                                    <span className="block text-slate-400">
                                      Filtered {activeCase.comparison_summary.filtered_irrelevant_count} unrelated candidate(s)
                                    </span>
                                  )}
                              </div>
                            </div>
                          </div>

                          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div className="rounded-xl border border-slate-800 bg-navy-950/80 p-4 space-y-2">
                              <div className="flex items-center justify-between text-xs">
                                <span className="font-semibold text-slate-300">
                                  Memory-Disabled Static Baseline
                                </span>
                                <span className="font-mono text-slate-400">
                                  {activeCase.comparison_summary.baseline_item_count} controls
                                </span>
                              </div>
                              <ul className="space-y-1 text-xs text-slate-400">
                                {activeCase.baseline_checklist.map((base) => (
                                  <li key={base.step_order}>• {base.title}</li>
                                ))}
                              </ul>
                            </div>

                            <div className="rounded-xl border border-teal-500/35 bg-teal-950/15 p-4 space-y-2">
                              <div className="flex items-center justify-between text-xs">
                                <span className="font-semibold text-teal-200">
                                  Controls Caught Specifically by Hindsight Memory
                                </span>
                                <span className="font-mono text-teal-300">
                                  {activeCase.comparison_summary.latency_ms
                                    ? `${activeCase.comparison_summary.latency_ms} ms`
                                    : activeCase.comparison_summary.hindsight_execution_mode}
                                </span>
                              </div>
                              {(activeCase.comparison_summary.missed_by_baseline_memory ?? []).length === 0 ? (
                                <p className="text-xs text-amber-200">
                                  No Hindsight memory-derived controls active (either memory-disabled mode or zero relevant historical precedents).
                                </p>
                              ) : (
                                <ul className="space-y-1 text-xs text-emerald-200">
                                  {(activeCase.comparison_summary.missed_by_baseline_memory ?? []).map((item) => (
                                    <li key={item} className="flex items-start gap-1.5">
                                      <ArrowRight className="h-3.5 w-3.5 mt-0.5 shrink-0 text-teal-300" />
                                      <span>{item}</span>
                                    </li>
                                  ))}
                                </ul>
                              )}
                            </div>
                          </div>
                        </div>
                      )}

                      {/* Hindsight Reflect Grounded Guidance */}
                      {activeCase.memory_enabled_summary && (
                        <div className="rounded-xl border border-slate-800 bg-navy-950/85 p-4 space-y-2">
                          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                            <span className="font-semibold text-teal-200 flex items-center gap-1.5">
                              <Brain className="h-4 w-4 text-teal-300" aria-hidden="true" />
                              Hindsight Reflect Synthesis
                            </span>
                            {activeCase.recalled_case_refs.length > 0 && (
                              <span className="font-mono text-[11px] text-teal-300">
                                Cited Precedents: {activeCase.recalled_case_refs.join(', ')}
                              </span>
                            )}
                          </div>
                          <p className="text-xs text-slate-200 leading-relaxed whitespace-pre-line">
                            {activeCase.memory_enabled_summary}
                          </p>
                        </div>
                      )}

                      {/* Reviewer Verification Toolbar */}
                      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 bg-navy-950/60 border border-slate-800 rounded-lg p-3">
                        <div className="flex flex-wrap items-center gap-2 text-xs">
                          <label className="flex items-center gap-1.5 text-slate-300">
                            <span>Reviewer:</span>
                            <input
                              type="text"
                              value={reviewerName}
                              onChange={(e) => setReviewerName(e.target.value)}
                              className="rounded border border-slate-700 bg-navy-900 px-2.5 py-1 text-xs text-white"
                            />
                          </label>
                          <input
                            type="text"
                            placeholder="Optional audit note..."
                            value={reviewerNoteDraft}
                            onChange={(e) => setReviewerNoteDraft(e.target.value)}
                            className="rounded border border-slate-700 bg-navy-900 px-2.5 py-1 text-xs text-white"
                          />
                        </div>
                        <div className="flex flex-wrap items-center gap-2">
                          <button
                            type="button"
                            onClick={() => void handleVerifyAll()}
                            disabled={actionLoading !== null}
                            className="rounded-md border border-emerald-400/35 bg-emerald-500/15 hover:bg-emerald-500/25 px-3 py-1.5 text-xs font-medium text-emerald-200 cursor-pointer"
                          >
                            Verify All Pending
                          </button>
                          <button
                            type="button"
                            onClick={() => void handleCloseCase()}
                            disabled={actionLoading !== null || activeCase.status === 'CLOSED'}
                            className="rounded-md bg-teal-600 hover:bg-teal-500 disabled:bg-slate-800 disabled:text-slate-400 px-3 py-1.5 text-xs font-semibold text-white cursor-pointer"
                          >
                            {activeCase.status === 'CLOSED' ? 'Case Closed' : 'Close & Sign Off Case'}
                          </button>
                        </div>
                      </div>

                      {/* Grouped Checklist Sections */}
                      <ChecklistSection
                        title="Hindsight Memory-Derived Controls"
                        subtitle="Controls supported directly by retrieved historical precedents"
                        items={activeCase.checklist_items.filter((i) => i.source === 'hindsight_memory')}
                        onVerify={handleVerifyItem}
                      />
                      <ChecklistSection
                        title="Resource & Business Continuity Controls"
                        subtitle="Derived deterministically from current non-SSO assets & sole-owner dependencies"
                        items={activeCase.checklist_items.filter((i) => i.source === 'dependency_continuity')}
                        onVerify={handleVerifyItem}
                      />
                      <ChecklistSection
                        title="Mandatory Baseline Policy Controls"
                        subtitle="Standard directory, VPN, device & HR exit controls"
                        items={activeCase.checklist_items.filter((i) => i.source === 'baseline')}
                        onVerify={handleVerifyItem}
                      />
                    </>
                  )}
                </div>
              )}

              {/* TAB 2: INTERACTIVE REACT FLOW DEPENDENCY GRAPH & RISK FINDINGS */}
              {activeTab === 'graph' && (
                <div className="space-y-5">
                  <div className="space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h3 className="text-sm font-semibold text-white">
                        Interactive Employee Access, Continuity &amp; Hindsight Precedent Graph
                      </h3>
                      <span className="text-[11px] font-mono text-slate-400">
                        {activeCase.risk_score_methodology ?? 'Heuristic Risk Index (non-probabilistic)'}
                      </span>
                    </div>
                    <DependencyGraphView graph={activeCase.dependency_graph} />
                  </div>

                  <div className="space-y-3">
                    <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                      <ShieldAlert className="h-4 w-4 text-amber-300" aria-hidden="true" />
                      <span>
                        Contextual Risk Findings ({activeCase.risk_findings.length})
                      </span>
                    </h3>
                    {activeCase.risk_findings.length === 0 ? (
                      <p className="text-xs text-slate-400">
                        Run assessment to generate deterministic resource/continuity and Hindsight
                        memory risk findings.
                      </p>
                    ) : (
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                        {activeCase.risk_findings.map((finding) => (
                          <div
                            key={finding.finding_id}
                            className="rounded-lg border border-slate-800 bg-navy-950/80 p-3.5 text-xs space-y-1.5"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-mono text-[10px] text-teal-300">
                                {finding.category}
                              </span>
                              <span
                                className={`font-mono text-[10px] px-1.5 py-0.5 rounded border ${riskBadgeClass(
                                  finding.severity,
                                )}`}
                              >
                                {finding.severity}
                              </span>
                            </div>
                            <div className="font-semibold text-white">{finding.title}</div>
                            <p className="text-slate-300 leading-relaxed">{finding.rationale}</p>
                            <p className="text-teal-200/90 font-medium">
                              Action: {finding.recommended_action}
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* TAB 3: EMPLOYEE WORKSPACE (M02 / M06) */}
              {activeTab === 'employees' && (
                <div className="space-y-5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h3 className="text-sm font-semibold text-white">
                        Synthetic Employee &amp; Resource Ownership Workspace
                      </h3>
                      <p className="text-xs text-slate-400">
                        Simulated enterprise IAM/SaaS inventory (`*.example` only; zero real account revocation).
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => setShowNewEmployee((prev) => !prev)}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 hover:bg-teal-500 px-3 py-1.5 text-xs font-semibold text-white cursor-pointer"
                    >
                      <UserPlus className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>New Synthetic Employee</span>
                    </button>
                  </div>

                  {showNewEmployee && (
                    <form
                      onSubmit={(e) => void handleCreateEmployee(e)}
                      className="rounded-xl border border-slate-700 bg-navy-950 p-4 space-y-3 text-xs"
                    >
                      <div className="font-semibold text-teal-200">
                        Create Synthetic Employee Profile (.example domain enforced)
                      </div>
                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                        <input
                          type="text"
                          required
                          placeholder="Code (e.g. EMP-SYN-04)"
                          value={newEmpCode}
                          onChange={(e) => setNewEmpCode(e.target.value)}
                          className="rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white font-mono"
                        />
                        <input
                          type="text"
                          required
                          placeholder="Full Name (Synthetic)"
                          value={newEmpName}
                          onChange={(e) => setNewEmpName(e.target.value)}
                          className="rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white"
                        />
                        <input
                          type="email"
                          required
                          placeholder="name@nexagrid.example"
                          value={newEmpEmail}
                          onChange={(e) => setNewEmpEmail(e.target.value)}
                          className="rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white"
                        />
                        <input
                          type="text"
                          required
                          placeholder="Role"
                          value={newEmpRole}
                          onChange={(e) => setNewEmpRole(e.target.value)}
                          className="rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white"
                        />
                        <input
                          type="text"
                          required
                          placeholder="Department"
                          value={newEmpDept}
                          onChange={(e) => setNewEmpDept(e.target.value)}
                          className="rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white"
                        />
                        <input
                          type="text"
                          required
                          placeholder="Primary Non-SSO System"
                          value={newEmpAssetName}
                          onChange={(e) => setNewEmpAssetName(e.target.value)}
                          className="rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white"
                        />
                        <input
                          type="text"
                          required
                          placeholder="Manager Name (Synthetic)"
                          value={newEmpManager}
                          onChange={(e) => setNewEmpManager(e.target.value)}
                          className="rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white"
                        />
                      </div>
                      <button
                        type="submit"
                        disabled={actionLoading === 'create-emp'}
                        className="rounded-lg bg-teal-600 hover:bg-teal-500 px-4 py-1.5 font-semibold text-white cursor-pointer"
                      >
                        Save Synthetic Employee
                      </button>
                    </form>
                  )}

                  <div className="space-y-4">
                    {employees.map((emp) => {
                      const empCases = cases.filter((c) => c.employee_id === emp.id);
                      return (
                        <div
                          key={emp.id}
                          className="rounded-xl border border-slate-800 bg-navy-950/80 p-4 space-y-3 text-xs"
                        >
                          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                            <div>
                              <div className="flex items-center gap-2">
                                <span className="font-mono text-teal-300 font-semibold">
                                  {emp.employee_code}
                                </span>
                                <span className="text-sm font-semibold text-white">
                                  {emp.full_name}
                                </span>
                                <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-navy-900 border border-slate-700 text-slate-300">
                                  {emp.status}
                                </span>
                              </div>
                              <div className="text-slate-400 mt-0.5">
                                {emp.role} • {emp.department} • Clearance: {emp.clearance_tier} •
                                Manager: {emp.manager_name} • {emp.email}
                              </div>
                            </div>

                            <div className="flex items-center gap-2">
                              <button
                                type="button"
                                onClick={() =>
                                  setAssetTargetEmpId((prev) => (prev === emp.id ? null : emp.id))
                                }
                                className="rounded border border-slate-700 bg-navy-900 hover:border-teal-400/50 px-2.5 py-1 text-[11px] text-slate-200 cursor-pointer"
                              >
                                + Add Application
                              </button>
                              <button
                                type="button"
                                onClick={() => handleInitiateExitForEmployee(emp)}
                                className="rounded bg-teal-600/90 hover:bg-teal-500 px-2.5 py-1 text-[11px] font-semibold text-white cursor-pointer"
                              >
                                Initiate Exit Case
                              </button>
                            </div>
                          </div>

                          {assetTargetEmpId === emp.id && (
                            <form
                              onSubmit={(e) => void handleAddAssetSubmit(e, emp.id)}
                              className="rounded-lg border border-slate-700 bg-navy-900 p-3 grid grid-cols-1 sm:grid-cols-3 gap-2"
                            >
                              <input
                                type="text"
                                required
                                placeholder="Application Name"
                                value={assetForm.system_name}
                                onChange={(e) =>
                                  setAssetForm({ ...assetForm, system_name: e.target.value })
                                }
                                className="rounded border border-slate-700 bg-navy-950 px-2 py-1 text-white"
                              />
                              <select
                                value={assetForm.auth_type}
                                onChange={(e) =>
                                  setAssetForm({
                                    ...assetForm,
                                    auth_type: e.target.value as SystemAssetCreateInput['auth_type'],
                                  })
                                }
                                className="rounded border border-slate-700 bg-navy-950 px-2 py-1 text-white"
                              >
                                <option value="NON_SSO_CREDENTIAL">NON_SSO_CREDENTIAL</option>
                                <option value="SSH_DEPLOY_KEY">SSH_DEPLOY_KEY</option>
                                <option value="SERVICE_PRINCIPAL">SERVICE_PRINCIPAL</option>
                                <option value="DIRECT_ADMIN">DIRECT_ADMIN</option>
                                <option value="SSO">SSO</option>
                              </select>
                              <select
                                value={assetForm.continuity_criticality}
                                onChange={(e) =>
                                  setAssetForm({
                                    ...assetForm,
                                    continuity_criticality: e.target.value as CriticalityLevel,
                                  })
                                }
                                className="rounded border border-slate-700 bg-navy-950 px-2 py-1 text-white"
                              >
                                <option value="CRITICAL">CRITICAL</option>
                                <option value="HIGH">HIGH</option>
                                <option value="MEDIUM">MEDIUM</option>
                                <option value="LOW">LOW</option>
                              </select>
                              <input
                                type="text"
                                placeholder="Downstream Dependency"
                                value={assetForm.downstream_dependency ?? ''}
                                onChange={(e) =>
                                  setAssetForm({
                                    ...assetForm,
                                    downstream_dependency: e.target.value,
                                  })
                                }
                                className="rounded border border-slate-700 bg-navy-950 px-2 py-1 text-white"
                              />
                              <label className="flex items-center gap-1.5 text-slate-300">
                                <input
                                  type="checkbox"
                                  checked={assetForm.is_sole_owner}
                                  onChange={(e) =>
                                    setAssetForm({ ...assetForm, is_sole_owner: e.target.checked })
                                  }
                                />
                                <span>Sole Owner</span>
                              </label>
                              <button
                                type="submit"
                                className="rounded bg-teal-600 hover:bg-teal-500 py-1 font-semibold text-white cursor-pointer"
                              >
                                Save Application
                              </button>
                            </form>
                          )}

                          {/* Assigned Applications Table */}
                          <div className="overflow-x-auto">
                            <table className="w-full text-left border-collapse text-[11px]">
                              <thead>
                                <tr className="border-b border-slate-800 text-slate-400">
                                  <th className="py-1.5 pr-3">Application / Resource</th>
                                  <th className="py-1.5 pr-3">Auth Path</th>
                                  <th className="py-1.5 pr-3">Entitlement</th>
                                  <th className="py-1.5 pr-3">Ownership</th>
                                  <th className="py-1.5">Downstream Impact</th>
                                </tr>
                              </thead>
                              <tbody className="divide-y divide-slate-800/60">
                                {emp.assets.map((asset) => (
                                  <tr key={asset.id} className="text-slate-200">
                                    <td className="py-1.5 pr-3 font-medium">{asset.system_name}</td>
                                    <td className="py-1.5 pr-3 font-mono text-amber-200">
                                      {asset.auth_type}
                                    </td>
                                    <td className="py-1.5 pr-3 font-mono">{asset.access_level}</td>
                                    <td className="py-1.5 pr-3">
                                      {asset.is_sole_owner ? (
                                        <span className="text-rose-300 font-semibold">
                                          Sole Owner ({asset.continuity_criticality})
                                        </span>
                                      ) : (
                                        <span className="text-slate-400">
                                          Shared ({asset.continuity_criticality})
                                        </span>
                                      )}
                                    </td>
                                    <td className="py-1.5 text-slate-400">
                                      {asset.downstream_dependency ?? '—'}
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>

                          {empCases.length > 0 && (
                            <div className="flex flex-wrap items-center gap-2 pt-1 text-[11px]">
                              <span className="text-slate-400">Linked Exit Cases:</span>
                              {empCases.map((ec) => (
                                <button
                                  key={ec.id}
                                  type="button"
                                  onClick={() => {
                                    void selectCase(ec.id);
                                    setActiveTab('checklist');
                                  }}
                                  className="font-mono text-teal-300 underline cursor-pointer"
                                >
                                  {ec.case_code} ({ec.status})
                                </button>
                              ))}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* TAB 4: HUMAN VERIFICATION DISCOVERY -> HINDSIGHT LEARNING LOOP */}
              {activeTab === 'feedback' && (
                <div className="space-y-5">
                  <form
                    onSubmit={(e) => void handleSubmitFeedback(e)}
                    className="rounded-xl border border-slate-800 bg-navy-950/80 p-5 space-y-3 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <h3 className="text-sm font-semibold text-white">
                          Submit Verified Post-Audit Discovery (Retain into Hindsight)
                        </h3>
                        <p className="text-slate-400 mt-0.5">
                          Enforces verified-only retention &amp; duplicate protection on{' '}
                          <code className="font-mono text-teal-300">exitshield-ai-demo-bank</code>.
                        </p>
                      </div>
                      <div className="flex flex-wrap gap-3">
                        <button
                          type="button"
                          onClick={() => setFeedbackForm(DEFAULT_CASE1_FEEDBACK)}
                          className="font-mono text-teal-300 underline cursor-pointer"
                        >
                          EXIT-002 Preset
                        </button>
                        <button
                          type="button"
                          onClick={() => setFeedbackForm(makeFreshUniqueLesson())}
                          className="font-mono text-amber-300 underline cursor-pointer"
                        >
                          Generate Fresh Unique Lesson
                        </button>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                      <label className="space-y-1">
                        <span className="text-slate-300">Lesson Case ID</span>
                        <input
                          type="text"
                          required
                          value={feedbackForm.lesson_case_id}
                          onChange={(e) =>
                            setFeedbackForm({ ...feedbackForm, lesson_case_id: e.target.value })
                          }
                          className="w-full rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white font-mono"
                        />
                      </label>
                      <label className="space-y-1">
                        <span className="text-slate-300">Affected Resource</span>
                        <input
                          type="text"
                          required
                          value={feedbackForm.affected_resource}
                          onChange={(e) =>
                            setFeedbackForm({ ...feedbackForm, affected_resource: e.target.value })
                          }
                          className="w-full rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white"
                        />
                      </label>
                      <label className="space-y-1">
                        <span className="text-slate-300">Verification Status</span>
                        <select
                          value={feedbackForm.verification_status}
                          onChange={(e) =>
                            setFeedbackForm({
                              ...feedbackForm,
                              verification_status: e.target.value as
                                | 'VERIFIED'
                                | 'UNVERIFIED'
                                | 'PENDING',
                            })
                          }
                          className="w-full rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white font-mono"
                        >
                          <option value="VERIFIED">VERIFIED</option>
                          <option value="UNVERIFIED">UNVERIFIED</option>
                          <option value="PENDING">PENDING</option>
                        </select>
                      </label>
                    </div>

                    <label className="block space-y-1">
                      <span className="text-slate-300">Discovered Offboarding Failure</span>
                      <textarea
                        rows={2}
                        required
                        value={feedbackForm.failure_description}
                        onChange={(e) =>
                          setFeedbackForm({
                            ...feedbackForm,
                            failure_description: e.target.value,
                          })
                        }
                        className="w-full rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white"
                      />
                    </label>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <label className="space-y-1">
                        <span className="text-slate-300">Corrective Action</span>
                        <input
                          type="text"
                          required
                          value={feedbackForm.corrective_action}
                          onChange={(e) =>
                            setFeedbackForm({ ...feedbackForm, corrective_action: e.target.value })
                          }
                          className="w-full rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white"
                        />
                      </label>
                      <label className="space-y-1">
                        <span className="text-slate-300">Verified Outcome</span>
                        <input
                          type="text"
                          required
                          value={feedbackForm.verified_outcome}
                          onChange={(e) =>
                            setFeedbackForm({ ...feedbackForm, verified_outcome: e.target.value })
                          }
                          className="w-full rounded border border-slate-700 bg-navy-900 px-2.5 py-1.5 text-white"
                        />
                      </label>
                    </div>

                    <button
                      type="submit"
                      disabled={actionLoading === 'feedback'}
                      className="inline-flex items-center gap-2 rounded-lg bg-teal-600 hover:bg-teal-500 px-4 py-2 text-xs font-semibold text-white cursor-pointer"
                    >
                      {actionLoading === 'feedback' ? (
                        <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                      ) : (
                        <BookOpenCheck className="h-4 w-4" aria-hidden="true" />
                      )}
                      <span>Retain Verified Discovery in Hindsight</span>
                    </button>
                  </form>

                  {activeCase.feedback_entries.length > 0 && (
                    <div className="space-y-2">
                      <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                        Retained Lessons from {activeCase.case_code}
                      </h4>
                      {activeCase.feedback_entries.map((fb) => (
                        <div
                          key={fb.id}
                          className="rounded-lg border border-emerald-500/35 bg-emerald-950/20 p-3.5 text-xs space-y-1"
                        >
                          <div className="flex items-center justify-between font-semibold text-emerald-200">
                            <span>
                              {fb.lesson_case_id} — {fb.affected_resource}
                            </span>
                            <span className="font-mono text-[10px]">
                              Hindsight: {fb.retained_in_hindsight ? fb.hindsight_execution_mode : 'not retained'}
                            </span>
                          </div>
                          <p className="text-slate-200">{fb.failure_description}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* TAB 5: EVIDENCE-BASED EXIT ASSURANCE REPORT + EXPORTS (FR-10) */}
              {activeTab === 'report' && (
                <div className="space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-sm font-semibold text-white">
                      Evidence-Based Exit Assurance Report
                    </h3>
                    <div className="flex flex-wrap items-center gap-2">
                      {report && (
                        <>
                          <button
                            type="button"
                            onClick={() =>
                              triggerFileDownload(
                                `exit-assurance-${report.case_code}.md`,
                                report.markdown_report,
                                'text/markdown;charset=utf-8',
                              )
                            }
                            className="inline-flex items-center gap-1 rounded border border-teal-400/40 bg-teal-500/15 px-2.5 py-1 text-xs text-teal-200 cursor-pointer"
                          >
                            <Download className="h-3.5 w-3.5" aria-hidden="true" />
                            <span>Export Markdown</span>
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              triggerFileDownload(
                                `exit-assurance-${report.case_code}.json`,
                                JSON.stringify(report, null, 2),
                                'application/json;charset=utf-8',
                              )
                            }
                            className="inline-flex items-center gap-1 rounded border border-slate-700 bg-navy-800 px-2.5 py-1 text-xs text-slate-200 cursor-pointer"
                          >
                            <Download className="h-3.5 w-3.5" aria-hidden="true" />
                            <span>Export JSON</span>
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              void navigator.clipboard?.writeText(report.markdown_report);
                              setSuccessBanner('Copied Markdown report to clipboard.');
                            }}
                            className="inline-flex items-center gap-1 rounded border border-slate-700 bg-navy-800 px-2.5 py-1 text-xs text-slate-200 cursor-pointer"
                          >
                            <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                            <span>Copy</span>
                          </button>
                        </>
                      )}
                      <button
                        type="button"
                        onClick={() => void handleLoadReport()}
                        className="inline-flex items-center gap-1.5 rounded border border-slate-700 bg-navy-800 px-2.5 py-1 text-xs text-slate-200 cursor-pointer"
                      >
                        <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>Refresh</span>
                      </button>
                    </div>
                  </div>

                  {!report ? (
                    <div className="text-xs text-slate-400">Loading assurance report...</div>
                  ) : (
                    <div className="space-y-4">
                      <div
                        className={`rounded-xl border p-4 text-xs flex items-center justify-between ${
                          report.assurance_status === 'ASSURED'
                            ? 'border-emerald-500/40 bg-emerald-950/25 text-emerald-100'
                            : 'border-amber-500/40 bg-amber-950/25 text-amber-100'
                        }`}
                      >
                        <div>
                          <div className="font-semibold text-sm">
                            {report.assurance_status === 'ASSURED'
                              ? 'ALL CONTROLS ASSURED FOR SIGN-OFF'
                              : 'ACTION REQUIRED — UNRESOLVED CONTROLS REMAIN'}
                          </div>
                          <div className="text-slate-300 mt-0.5">
                            Verified: {report.checklist_summary.verified}/{report.checklist_summary.total} •
                            Outstanding: {report.checklist_summary.outstanding} •
                            Waived: {report.checklist_summary.waived}
                          </div>
                        </div>
                        <span className="font-mono text-xs px-2 py-1 rounded bg-navy-950 border border-slate-700">
                          {report.assurance_status}
                        </span>
                      </div>

                      <pre className="rounded-xl border border-slate-800 bg-navy-950 p-4 text-xs font-mono text-slate-200 whitespace-pre-wrap overflow-x-auto">
                        {report.markdown_report}
                      </pre>
                    </div>
                  )}
                </div>
              )}

              {/* TAB 6: CONTROLLED EVALUATION BENCHMARK (M07) */}
              {activeTab === 'evaluation' && (
                <div className="space-y-4 text-xs">
                  <div className="flex items-center justify-between">
                    <div>
                      <h3 className="text-sm font-semibold text-white">
                        M07 Controlled Memory Evaluation Benchmark
                      </h3>
                      <p className="text-slate-400 mt-0.5">
                        Identical employee inputs &amp; policies evaluated with memory disabled vs. enabled, including irrelevant noise injection.
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => void handleLoadEvaluation()}
                      className="rounded border border-slate-700 bg-navy-800 px-3 py-1 text-slate-200 cursor-pointer"
                    >
                      Rerun Benchmark
                    </button>
                  </div>

                  {!evalReport ? (
                    <div className="text-slate-400">Running controlled evaluation...</div>
                  ) : (
                    <div className="space-y-4">
                      {evalReport.scenarios.map((sc) => (
                        <div
                          key={sc.scenario_id}
                          className="rounded-xl border border-slate-800 bg-navy-950/80 p-4 space-y-3"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div className="font-semibold text-white">
                              {sc.scenario_id}: {sc.scenario_title}
                            </div>
                            <span className="font-mono text-[11px] text-amber-300">
                              Irrelevant Noise Injected: {sc.irrelevant_case_ids_injected.join(', ')}
                            </span>
                          </div>

                          <div className="overflow-x-auto">
                            <table className="w-full text-left border-collapse text-[11px]">
                              <thead>
                                <tr className="border-b border-slate-800 text-slate-400">
                                  <th className="py-1.5 pr-3">Metric</th>
                                  <th className="py-1.5 pr-3">Memory Disabled</th>
                                  <th className="py-1.5">Memory Enabled</th>
                                </tr>
                              </thead>
                              <tbody className="divide-y divide-slate-800/60 text-slate-200">
                                <tr>
                                  <td className="py-1.5 pr-3">Relevant Control Coverage</td>
                                  <td className="py-1.5 pr-3 font-mono">
                                    {sc.memory_disabled.expected_controls_matched}/{sc.memory_disabled.expected_controls_total} (
                                    {(sc.memory_disabled.relevant_control_coverage * 100).toFixed(0)}%)
                                  </td>
                                  <td className="py-1.5 font-mono text-emerald-300">
                                    {sc.memory_enabled.expected_controls_matched}/{sc.memory_enabled.expected_controls_total} (
                                    {(sc.memory_enabled.relevant_control_coverage * 100).toFixed(0)}%)
                                  </td>
                                </tr>
                                <tr>
                                  <td className="py-1.5 pr-3">Memory-Derived Controls</td>
                                  <td className="py-1.5 pr-3 font-mono">{sc.memory_disabled.memory_derived_controls}</td>
                                  <td className="py-1.5 font-mono text-teal-300">{sc.memory_enabled.memory_derived_controls}</td>
                                </tr>
                                <tr>
                                  <td className="py-1.5 pr-3">Resource/Continuity Controls</td>
                                  <td className="py-1.5 pr-3 font-mono">{sc.memory_disabled.resource_analysis_controls}</td>
                                  <td className="py-1.5 font-mono">{sc.memory_enabled.resource_analysis_controls}</td>
                                </tr>
                                <tr>
                                  <td className="py-1.5 pr-3">Historical Reference Accuracy</td>
                                  <td className="py-1.5 pr-3 font-mono">{sc.memory_disabled.historical_reference_accuracy}</td>
                                  <td className="py-1.5 font-mono text-emerald-300">{sc.memory_enabled.historical_reference_accuracy}</td>
                                </tr>
                                <tr>
                                  <td className="py-1.5 pr-3">Irrelevant Records Filtered / False Positives</td>
                                  <td className="py-1.5 pr-3 font-mono">0 / 0</td>
                                  <td className="py-1.5 font-mono text-teal-300">
                                    {sc.memory_enabled.filtered_irrelevant_count} filtered / {sc.memory_enabled.unnecessary_recommendations} unnecessary
                                  </td>
                                </tr>
                                <tr>
                                  <td className="py-1.5 pr-3">Missed Expected Controls</td>
                                  <td className="py-1.5 pr-3 font-mono text-amber-300">
                                    {sc.memory_disabled.missed_expected_controls.join(', ') || 'None'}
                                  </td>
                                  <td className="py-1.5 font-mono text-emerald-300">
                                    {sc.memory_enabled.missed_expected_controls.join(', ') || 'None'}
                                  </td>
                                </tr>
                                <tr>
                                  <td className="py-1.5 pr-3">Execution Latency</td>
                                  <td className="py-1.5 pr-3 font-mono">{sc.memory_disabled.latency_ms} ms</td>
                                  <td className="py-1.5 font-mono">{sc.memory_enabled.latency_ms} ms</td>
                                </tr>
                              </tbody>
                            </table>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </section>
          )}
        </div>
      </div>
    </div>
  );
}

function ChecklistSection({
  title,
  subtitle,
  items,
  onVerify,
}: {
  title: string;
  subtitle: string;
  items: ChecklistItem[];
  onVerify: (itemId: number, status: ItemVerificationStatus) => Promise<void>;
}) {
  if (items.length === 0) {
    return null;
  }
  return (
    <div className="space-y-2.5">
      <div>
        <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-200">{title}</h4>
        <p className="text-[11px] text-slate-400">{subtitle}</p>
      </div>
      <ul className="space-y-2.5">
        {items.map((item) => (
          <li
            key={item.id}
            className="rounded-xl border border-slate-800 bg-navy-950/80 p-4 space-y-2"
          >
            <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-navy-900 border border-slate-700 text-slate-300">
                    {item.phase}
                  </span>
                  <span
                    className={`font-mono text-[10px] px-1.5 py-0.5 rounded border ${riskBadgeClass(
                      item.priority,
                    )}`}
                  >
                    {item.priority}
                  </span>
                  <span
                    className={`font-mono text-[10px] px-1.5 py-0.5 rounded ${
                      item.source === 'hindsight_memory'
                        ? 'bg-teal-500/20 text-teal-200 border border-teal-400/35'
                        : item.source === 'dependency_continuity'
                          ? 'bg-amber-500/15 text-amber-200 border border-amber-400/35'
                          : 'bg-slate-800 text-slate-300'
                    }`}
                  >
                    {item.source}
                  </span>
                  {item.cited_case_ids.map((ref) => (
                    <span
                      key={ref}
                      className="font-mono text-[10px] bg-teal-500/20 text-teal-200 border border-teal-400/40 px-1.5 py-0.5 rounded"
                    >
                      {ref}
                    </span>
                  ))}
                </div>
                <div className="text-sm font-semibold text-white">{item.title}</div>
              </div>

              <span
                className={`font-mono text-[11px] px-2 py-0.5 rounded shrink-0 border ${
                  item.verification_status === 'VERIFIED'
                    ? 'bg-emerald-500/15 text-emerald-200 border-emerald-400/40'
                    : item.verification_status === 'FLAGGED_GAP'
                      ? 'bg-rose-500/15 text-rose-200 border-rose-400/40'
                      : 'bg-slate-800 text-slate-300 border-slate-700'
                }`}
              >
                {item.verification_status}
              </span>
            </div>

            <p className="text-xs text-slate-300 leading-relaxed">{item.description}</p>

            <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
              <span className="text-[11px] font-mono text-slate-400">
                {item.evidence_note ?? ''}
              </span>
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => void onVerify(item.id, 'VERIFIED')}
                  className="rounded border border-emerald-500/40 bg-emerald-500/15 hover:bg-emerald-500/25 px-2.5 py-1 text-[11px] font-medium text-emerald-200 cursor-pointer"
                >
                  Verify
                </button>
                <button
                  type="button"
                  onClick={() => void onVerify(item.id, 'FLAGGED_GAP')}
                  className="rounded border border-rose-500/40 bg-rose-500/15 hover:bg-rose-500/25 px-2.5 py-1 text-[11px] font-medium text-rose-200 cursor-pointer"
                >
                  Flag Gap
                </button>
                <button
                  type="button"
                  onClick={() => void onVerify(item.id, 'WAIVED')}
                  className="rounded border border-slate-700 bg-navy-900 hover:border-slate-500 px-2.5 py-1 text-[11px] font-medium text-slate-300 cursor-pointer"
                >
                  Waive
                </button>
              </div>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

function TabButton({
  active,
  onClick,
  icon: Icon,
  label,
}: {
  active: boolean;
  onClick: () => void;
  icon: typeof ShieldCheck;
  label: string;
}) {
  return (
    <button
      type="button"
      role="tab"
      aria-selected={active}
      onClick={onClick}
      className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors cursor-pointer ${active
        ? 'bg-teal-500/20 text-teal-200 border border-teal-400/45'
        : 'bg-navy-950/60 text-slate-300 border border-slate-800 hover:border-slate-700'
        }`}
    >
      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
      <span>{label}</span>
    </button>
  );
}
