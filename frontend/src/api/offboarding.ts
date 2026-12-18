import { getApiBaseUrl } from './health';
import { MemoryApiError } from './memory';
import type { ApiErrorEnvelope } from '../types/memory';
import type {
  ControlledEvaluationReport,
  Employee,
  EmployeeCreateInput,
  ExitAssuranceReport,
  ExitCaseCreateInput,
  ExitCaseDetail,
  ExitCaseSummary,
  ItemVerificationStatus,
  ReviewerFeedback,
  ReviewerFeedbackCreateInput,
  SystemAssetCreateInput,
  TwoCaseLearningComparison,
} from '../types/offboarding';

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    ...init,
    headers: {
      Accept: 'application/json',
      ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
      ...(init?.headers ?? {}),
    },
  });

  const reqId = response.headers.get('x-request-id');
  if (!response.ok) {
    let message = `Request failed with HTTP ${response.status}`;
    let code = 'HTTP_ERROR';
    let requestId = reqId;
    try {
      const parsed = (await response.json()) as ApiErrorEnvelope;
      if (parsed?.error?.message) {
        message = parsed.error.message;
      }
      if (parsed?.error?.code) {
        code = parsed.error.code;
      }
      if (parsed?.error?.request_id) {
        requestId = parsed.error.request_id;
      }
    } catch {
      // keep default HTTP summary
    }
    throw new MemoryApiError(message, response.status, code, requestId);
  }

  return (await response.json()) as T;
}

export function listEmployees(): Promise<Employee[]> {
  return requestJson<Employee[]>('/api/employees');
}

export function createEmployee(payload: EmployeeCreateInput): Promise<Employee> {
  return requestJson<Employee>('/api/employees', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function addEmployeeAsset(
  employeeId: number,
  payload: SystemAssetCreateInput,
): Promise<Employee> {
  return requestJson<Employee>(`/api/employees/${employeeId}/assets`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function listExitCases(): Promise<ExitCaseSummary[]> {
  return requestJson<ExitCaseSummary[]>('/api/exits');
}

export function createExitCase(payload: ExitCaseCreateInput): Promise<ExitCaseDetail> {
  return requestJson<ExitCaseDetail>('/api/exits', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function getExitCaseDetail(caseId: number): Promise<ExitCaseDetail> {
  return requestJson<ExitCaseDetail>(`/api/exits/${caseId}`);
}

export function assessExitCase(
  caseId: number,
  memoryEnabled: boolean,
  recallBudget: 'low' | 'mid' | 'high' = 'mid',
): Promise<ExitCaseDetail> {
  return requestJson<ExitCaseDetail>(`/api/exits/${caseId}/assess`, {
    method: 'POST',
    body: JSON.stringify({ memory_enabled: memoryEnabled, recall_budget: recallBudget }),
  });
}

export function verifyChecklistItem(
  caseId: number,
  itemId: number,
  verificationStatus: ItemVerificationStatus,
  reviewerName: string,
  reviewerNotes?: string,
): Promise<ExitCaseDetail> {
  return requestJson<ExitCaseDetail>(`/api/exits/${caseId}/checklist/${itemId}`, {
    method: 'PATCH',
    body: JSON.stringify({
      verification_status: verificationStatus,
      reviewer_name: reviewerName,
      reviewer_notes: reviewerNotes || undefined,
    }),
  });
}

export function submitCaseFeedback(
  caseId: number,
  payload: ReviewerFeedbackCreateInput,
): Promise<{ feedback: ReviewerFeedback; exit_case: ExitCaseDetail }> {
  return requestJson<{ feedback: ReviewerFeedback; exit_case: ExitCaseDetail }>(
    `/api/exits/${caseId}/feedback`,
    {
      method: 'POST',
      body: JSON.stringify(payload),
    },
  );
}

export function closeExitCase(
  caseId: number,
  reviewerName: string,
  signOffNotes?: string,
): Promise<ExitCaseDetail> {
  return requestJson<ExitCaseDetail>(`/api/exits/${caseId}/close`, {
    method: 'POST',
    body: JSON.stringify({
      reviewer_name: reviewerName,
      sign_off_notes: signOffNotes || undefined,
    }),
  });
}

export function getExitAssuranceReport(caseId: number): Promise<ExitAssuranceReport> {
  return requestJson<ExitAssuranceReport>(`/api/exits/${caseId}/report`);
}

export function resetTwoCaseDemo(): Promise<Record<string, number>> {
  return requestJson<Record<string, number>>('/api/demo/reset', {
    method: 'POST',
  });
}

export function getTwoCaseSummary(): Promise<TwoCaseLearningComparison> {
  return requestJson<TwoCaseLearningComparison>('/api/demo/two-case-summary');
}

export function getControlledEvaluation(): Promise<ControlledEvaluationReport> {
  return requestJson<ControlledEvaluationReport>('/api/demo/evaluation');
}

