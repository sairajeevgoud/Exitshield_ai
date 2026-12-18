export type CriticalityLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
export type RiskLevel = 'UNASSESSED' | CriticalityLevel;
export type ExitType =
  | 'VOLUNTARY_RESIGNATION'
  | 'URGENT_TERMINATION'
  | 'CONTRACTOR_COMPLETION'
  | 'ROLE_TRANSFER';
export type ItemVerificationStatus = 'PENDING' | 'VERIFIED' | 'FLAGGED_GAP' | 'WAIVED';

export interface SystemAsset {
  id: number;
  employee_id: number;
  system_name: string;
  category: string;
  auth_type: string;
  access_level: string;
  is_sole_owner: boolean;
  continuity_criticality: string;
  downstream_dependency: string | null;
  notes: string | null;
}

export interface SystemAssetCreateInput {
  system_name: string;
  category:
    | 'IDENTITY_SSO'
    | 'SOURCE_CODE'
    | 'CLOUD_INFRA'
    | 'DATA_PIPELINE'
    | 'SAAS_WEBHOOK'
    | 'VENDOR_PORTAL';
  auth_type: 'SSO' | 'NON_SSO_CREDENTIAL' | 'SERVICE_PRINCIPAL' | 'SSH_DEPLOY_KEY' | 'DIRECT_ADMIN';
  access_level: 'READ' | 'WRITE' | 'ADMIN' | 'OWNER';
  is_sole_owner: boolean;
  continuity_criticality: CriticalityLevel;
  downstream_dependency?: string;
  notes?: string;
}

export interface Employee {
  id: number;
  employee_code: string;
  full_name: string;
  email: string;
  role: string;
  department: string;
  clearance_tier: string;
  employment_type: string;
  manager_name: string;
  status: string;
  created_at: string;
  assets: SystemAsset[];
}

export interface EmployeeCreateInput {
  employee_code: string;
  full_name: string;
  email: string;
  role: string;
  department: string;
  clearance_tier: 'STANDARD' | 'ELEVATED' | 'PRIVILEGED';
  employment_type: 'FULL_TIME' | 'CONTRACTOR';
  manager_name: string;
  assets: SystemAssetCreateInput[];
}

export interface RiskFinding {
  finding_id: string;
  title: string;
  category: 'SECURITY_ACCESS' | 'BUSINESS_CONTINUITY' | 'HISTORICAL_MEMORY';
  severity: CriticalityLevel;
  affected_resource: string | null;
  rationale: string;
  recommended_action: string;
  cited_case_ids: string[];
}

export interface GraphNodeData {
  id: string;
  node_type: 'employee' | 'system' | 'impact' | 'memory_precedent';
  label: string;
  subtitle: string | null;
  risk_level: CriticalityLevel;
  position: { x: number; y: number };
  metadata: Record<string, unknown>;
}

export interface GraphEdgeData {
  id: string;
  source: string;
  target: string;
  label: string;
  edge_type: 'owns_access' | 'continuity_dependency' | 'memory_precedent';
  animated: boolean;
}

export interface DependencyGraphResponse {
  exit_case_id: number;
  case_code: string;
  nodes: GraphNodeData[];
  edges: GraphEdgeData[];
}

export interface BaselineChecklistItem {
  step_order: number;
  phase: string;
  title: string;
  description: string;
  priority: CriticalityLevel;
  source: 'baseline';
  affected_resource: string | null;
}

export interface ChecklistItem {
  id: number;
  exit_case_id: number;
  step_order: number;
  phase: string;
  title: string;
  description: string;
  priority: string;
  source: string;
  affected_resource: string | null;
  cited_case_ids: string[];
  evidence_note: string | null;
  verification_status: ItemVerificationStatus;
  reviewer_name: string | null;
  reviewer_notes: string | null;
  verified_at: string | null;
}

export interface ComparisonSummary {
  baseline_item_count: number;
  adaptive_item_count: number;
  resource_analysis_item_count?: number;
  memory_derived_item_count: number;
  continuity_item_count: number;
  filtered_irrelevant_count?: number;
  filtered_irrelevant_refs?: string[];
  recalled_case_ids: string[];
  missed_by_baseline: string[];
  missed_by_baseline_resource?: string[];
  missed_by_baseline_memory?: string[];
  hindsight_execution_mode: string;
  latency_ms?: number;
}

export interface RecalledPrecedentSummary {
  id: string | null;
  case_id: string | null;
  text: string;
  memory_type: string | null;
}

export interface ReviewerFeedback {
  id: number;
  exit_case_id: number;
  lesson_case_id: string;
  affected_resource: string;
  failure_description: string;
  root_cause: string | null;
  corrective_action: string;
  verified_outcome: string;
  verification_status: string;
  reviewer_name: string;
  retained_in_hindsight: boolean;
  hindsight_document_id: string | null;
  hindsight_execution_mode: string | null;
  created_at: string;
}

export interface ExitCaseSummary {
  id: number;
  case_code: string;
  employee_id: number;
  employee_code: string;
  employee_name: string;
  employee_role: string;
  department: string;
  exit_type: string;
  target_exit_date: string;
  status: string;
  risk_score: number;
  risk_score_methodology?: string;
  risk_level: RiskLevel;
  recalled_case_refs: string[];
  checklist_total: number;
  checklist_verified: number;
  feedback_count: number;
  assessed_at: string | null;
  created_at: string;
}

export interface ExitCaseDetail {
  id: number;
  case_code: string;
  employee: Employee;
  exit_type: string;
  target_exit_date: string;
  status: string;
  initiated_by: string;
  notes: string | null;
  risk_score: number;
  risk_score_methodology?: string;
  risk_level: RiskLevel;
  reasoning_mode: string | null;
  memory_enabled_summary: string | null;
  recalled_case_refs: string[];
  recalled_memories: RecalledPrecedentSummary[];
  risk_findings: RiskFinding[];
  baseline_checklist: BaselineChecklistItem[];
  comparison_summary: ComparisonSummary | null;
  checklist_items: ChecklistItem[];
  feedback_entries: ReviewerFeedback[];
  dependency_graph: DependencyGraphResponse;
  assessed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ExitCaseCreateInput {
  case_code: string;
  employee_id: number;
  exit_type: ExitType;
  target_exit_date: string;
  initiated_by: string;
  notes?: string;
}

export interface ReviewerFeedbackCreateInput {
  lesson_case_id: string;
  affected_resource: string;
  failure_description: string;
  root_cause?: string;
  corrective_action: string;
  verified_outcome: string;
  verification_status: 'VERIFIED' | 'UNVERIFIED' | 'PENDING';
  reviewer_name: string;
  retain_to_memory: boolean;
}

export interface ExitAssuranceReport {
  exit_case_id: number;
  case_code: string;
  generated_at: string;
  assurance_status: 'ASSURED' | 'ACTION_REQUIRED';
  employee_name: string;
  employee_role: string;
  department: string;
  exit_type: string;
  case_status: string;
  risk_score: number;
  risk_level: string;
  reasoning_mode: string | null;
  checklist_summary: Record<string, number>;
  recalled_case_refs: string[];
  risk_findings: RiskFinding[];
  verified_controls: ChecklistItem[];
  outstanding_controls: ChecklistItem[];
  retained_lessons: ReviewerFeedback[];
  comparison_summary: ComparisonSummary | null;
  markdown_report: string;
}

export interface TwoCaseLearningComparison {
  case_one_code: string;
  case_two_code: string;
  case_one_status: string;
  case_two_status: string;
  case_one_recalled_refs: string[];
  case_two_recalled_refs: string[];
  newly_learned_refs_in_case_two: string[];
  case_one_memory_items: number;
  case_two_memory_items: number;
  newly_added_titles_in_case_two: string[];
  feedback_lessons_retained: string[];
  learning_verified: boolean;
  summary: string;
}

export interface ControlledEvaluationModeMetrics {
  memory_enabled: boolean;
  total_controls: number;
  baseline_controls: number;
  resource_analysis_controls: number;
  memory_derived_controls: number;
  filtered_irrelevant_count: number;
  expected_controls_matched: number;
  expected_controls_total: number;
  relevant_control_coverage: number;
  missed_expected_controls: string[];
  historical_reference_accuracy: number;
  unnecessary_recommendations: number;
  latency_ms: number;
  recalled_case_ids: string[];
}

export interface ControlledEvaluationPair {
  scenario_id: string;
  scenario_title: string;
  employee_role: string;
  department: string;
  expected_case_ids: string[];
  irrelevant_case_ids_injected: string[];
  memory_disabled: ControlledEvaluationModeMetrics;
  memory_enabled: ControlledEvaluationModeMetrics;
}

export interface ControlledEvaluationReport {
  evaluated_at: string;
  execution_mode: string;
  scenarios: ControlledEvaluationPair[];
  notes: string[];
}

