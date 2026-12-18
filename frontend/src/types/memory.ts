export type VerificationStatus = 'VERIFIED' | 'UNVERIFIED' | 'PENDING' | 'REJECTED';
export type ExecutionMode = 'live' | 'mock' | 'unconfigured';
export type MemoryBudget = 'low' | 'mid' | 'high';

export interface OffboardingExperienceInput {
  case_id: string;
  employee_role: string;
  department: string;
  affected_resource: string;
  failure_description: string;
  root_cause?: string;
  corrective_action: string;
  verification_status: VerificationStatus;
  verified_outcome: string;
  event_timestamp?: string;
}

export interface MemoryStatusResponse {
  request_id: string;
  operation: 'status';
  execution_status: 'ok' | 'unconfigured' | 'unavailable' | 'auth_failed';
  execution_mode: ExecutionMode;
  provider: 'hindsight';
  sdk_version: string;
  api_url: string;
  bank_id: string;
  configured: boolean;
  reachable: boolean;
  bank_verified: boolean;
  provider_api_version: string | null;
  message: string;
}

export interface RetainMemoryResponse {
  request_id: string;
  operation: 'retain';
  execution_status: 'retained';
  execution_mode: 'live' | 'mock';
  bank_id: string;
  case_id: string;
  document_id: string;
  items_count: number;
  redactions_applied: boolean;
  case_references: string[];
  retained_at: string;
}

export interface RecallMemoryRequest {
  query: string;
  role?: string;
  department?: string;
  max_results?: number;
  budget?: MemoryBudget;
}

export interface RecalledMemoryItem {
  id: string | null;
  text: string;
  memory_type: string | null;
  case_id: string | null;
  document_id: string | null;
  context: string | null;
  tags: string[];
}

export interface RecallMemoryResponse {
  request_id: string;
  operation: 'recall';
  execution_status: 'completed' | 'empty';
  execution_mode: 'live' | 'mock';
  bank_id: string;
  query: string;
  total_results: number;
  case_references: string[];
  results: RecalledMemoryItem[];
}

export interface ReflectMemoryRequest {
  query: string;
  role?: string;
  department?: string;
  context?: string;
  budget?: MemoryBudget;
}

export interface ReflectMemoryResponse {
  request_id: string;
  operation: 'reflect';
  execution_status: 'completed' | 'empty';
  execution_mode: 'live' | 'mock';
  bank_id: string;
  query: string;
  reflection: string;
  supporting_facts_count: number;
  case_references: string[];
}

export interface ApiErrorEnvelope {
  error?: {
    code?: string;
    message?: string;
    request_id?: string;
  };
}

