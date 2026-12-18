import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { OffboardingWorkspace } from './components/OffboardingWorkspace';

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

const EMPLOYEE_1 = {
  id: 1,
  employee_code: 'EMP-SYN-01',
  full_name: 'Aarav Mehta (Synthetic)',
  email: 'aarav.mehta@nexagrid.example',
  role: 'Software Engineer',
  department: 'Engineering',
  clearance_tier: 'ELEVATED',
  employment_type: 'FULL_TIME',
  manager_name: 'Vikram Kulkarni (Synthetic)',
  status: 'OFFBOARDING',
  created_at: '2026-12-18T10:00:00Z',
  assets: [
    {
      id: 10,
      employee_id: 1,
      system_name: 'Source code repository',
      category: 'SOURCE_CODE',
      auth_type: 'SSH_DEPLOY_KEY',
      access_level: 'ADMIN',
      is_sole_owner: false,
      continuity_criticality: 'MEDIUM',
      downstream_dependency: 'CI/CD Release Pipeline',
      notes: null,
    },
  ],
};

const CASE_1_ASSESSED = {
  id: 1,
  case_code: 'CASE-001',
  employee: EMPLOYEE_1,
  exit_type: 'URGENT_TERMINATION',
  target_exit_date: '2026-12-19',
  status: 'ASSESSED',
  initiated_by: 'Rohan Verma (Synthetic)',
  notes: null,
  risk_score: 79,
  risk_score_methodology: 'Heuristic Index (0-100, non-probabilistic)',
  risk_level: 'CRITICAL',
  reasoning_mode: 'hindsight_live_grounded',
  memory_enabled_summary: 'Verify repository credentials when applicable [EXIT-001].',
  recalled_case_refs: ['EXIT-001'],
  recalled_memories: [],
  risk_findings: [
    {
      finding_id: 'MEM-EXIT-001',
      title: 'Historical precedent EXIT-001 applies to Software Engineer',
      category: 'HISTORICAL_MEMORY',
      severity: 'HIGH',
      affected_resource: 'Source code repository',
      rationale: 'Standard offboarding omitted repository credential verification.',
      recommended_action: 'Verify repository credentials when applicable.',
      cited_case_ids: ['EXIT-001'],
    },
  ],
  baseline_checklist: [
    {
      step_order: 10,
      phase: 'ACCESS_REVOCATION',
      title: 'Disable primary corporate SSO & email account',
      description: 'Deactivate SSO.',
      priority: 'HIGH',
      source: 'baseline',
      affected_resource: 'Corporate Email & Identity SSO',
    },
  ],
  comparison_summary: {
    baseline_item_count: 1,
    adaptive_item_count: 2,
    resource_analysis_item_count: 1,
    memory_derived_item_count: 1,
    continuity_item_count: 0,
    filtered_irrelevant_count: 1,
    filtered_irrelevant_refs: ['EXIT-IRR-99'],
    recalled_case_ids: ['EXIT-001'],
    missed_by_baseline: ['[EXIT-001] Verify separately configured Source code repository credentials (when applicable)'],
    missed_by_baseline_resource: ['Audit SSH_DEPLOY_KEY access on Source code repository'],
    missed_by_baseline_memory: ['[EXIT-001] Verify separately configured Source code repository credentials (when applicable)'],
    hindsight_execution_mode: 'live',
    latency_ms: 42,
  },
  checklist_items: [
    {
      id: 100,
      exit_case_id: 1,
      step_order: 45,
      phase: 'CREDENTIAL_VERIFICATION',
      title: '[EXIT-001] Verify separately configured Source code repository credentials (when applicable)',
      description: 'Recalled historical precedent EXIT-001.',
      priority: 'CRITICAL',
      source: 'hindsight_memory',
      affected_resource: 'Source code repository',
      cited_case_ids: ['EXIT-001'],
      evidence_note: 'Hindsight Recall (live) • EXIT-001',
      verification_status: 'PENDING',
      reviewer_name: null,
      reviewer_notes: null,
      verified_at: null,
    },
  ],
  feedback_entries: [],
  dependency_graph: {
    exit_case_id: 1,
    case_code: 'CASE-001',
    nodes: [
      {
        id: 'emp-EMP-SYN-01',
        node_type: 'employee',
        label: 'Aarav Mehta (Synthetic)',
        subtitle: 'Software Engineer',
        risk_level: 'CRITICAL',
        position: { x: 40, y: 120 },
        metadata: {},
      },
      {
        id: 'mem-EXIT-001',
        node_type: 'memory_precedent',
        label: 'Hindsight Precedent: EXIT-001',
        subtitle: 'Repository credential verification omitted.',
        risk_level: 'HIGH',
        position: { x: 740, y: 120 },
        metadata: {},
      },
    ],
    edges: [
      {
        id: 'edge-1',
        source: 'emp-EMP-SYN-01',
        target: 'mem-EXIT-001',
        label: 'Recalled Lesson',
        edge_type: 'memory_precedent',
        animated: true,
      },
    ],
  },
  assessed_at: '2026-12-18T10:15:00Z',
  created_at: '2026-12-18T10:00:00Z',
  updated_at: '2026-12-18T10:15:00Z',
};

describe('M02-M05 Offboarding Assurance Workspace', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('assesses CASE-001, switches to React Flow graph & feedback tabs, and submits verified Hindsight feedback', async () => {
    const user = userEvent.setup();
    let isAssessed = false;

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = typeof input === 'string' ? input : input.toString();
      const method = init?.method ?? 'GET';

      if (url.endsWith('/api/employees')) {
        return jsonResponse([EMPLOYEE_1]);
      }
      if (url.endsWith('/api/exits')) {
        return jsonResponse([
          {
            id: 1,
            case_code: 'CASE-001',
            employee_id: 1,
            employee_code: 'EMP-SYN-01',
            employee_name: 'Aarav Mehta (Synthetic)',
            employee_role: 'Software Engineer',
            department: 'Engineering',
            exit_type: 'URGENT_TERMINATION',
            target_exit_date: '2026-12-19',
            status: isAssessed ? 'ASSESSED' : 'OPEN',
            risk_score: isAssessed ? 78 : 0,
            risk_level: isAssessed ? 'CRITICAL' : 'UNASSESSED',
            recalled_case_refs: isAssessed ? ['EXIT-001'] : [],
            checklist_total: isAssessed ? 1 : 0,
            checklist_verified: 0,
            feedback_count: 0,
            assessed_at: isAssessed ? '2026-12-18T10:15:00Z' : null,
            created_at: '2026-12-18T10:00:00Z',
          },
        ]);
      }
      if (url.endsWith('/api/exits/1') && method === 'GET') {
        return jsonResponse(
          isAssessed
            ? CASE_1_ASSESSED
            : {
                ...CASE_1_ASSESSED,
                status: 'OPEN',
                checklist_items: [],
                risk_findings: [],
                comparison_summary: null,
                assessed_at: null,
              },
        );
      }
      if (url.endsWith('/api/exits/1/assess')) {
        isAssessed = true;
        return jsonResponse(CASE_1_ASSESSED);
      }
      if (url.endsWith('/api/exits/1/feedback')) {
        return jsonResponse({
          feedback: {
            id: 1,
            exit_case_id: 1,
            lesson_case_id: 'EXIT-002',
            affected_resource: 'Staging Alerting Webhook',
            failure_description: 'Webhook stayed active.',
            root_cause: 'Not tracked in SSO.',
            corrective_action: 'Rotated secret.',
            verified_outcome: 'Confirmed disabled.',
            verification_status: 'VERIFIED',
            reviewer_name: 'Rohan Verma (Synthetic)',
            retained_in_hindsight: true,
            hindsight_document_id: 'EXIT-002',
            hindsight_execution_mode: 'live',
            created_at: '2026-12-18T10:20:00Z',
          },
          exit_case: CASE_1_ASSESSED,
        });
      }
      if (url.endsWith('/api/demo/two-case-summary')) {
        return jsonResponse({
          case_one_code: 'CASE-001',
          case_two_code: 'CASE-002',
          case_one_status: 'OPEN',
          case_two_status: 'OPEN',
          case_one_recalled_refs: [],
          case_two_recalled_refs: [],
          newly_learned_refs_in_case_two: [],
          case_one_memory_items: 0,
          case_two_memory_items: 0,
          newly_added_titles_in_case_two: [],
          feedback_lessons_retained: [],
          learning_verified: false,
          summary: 'Run CASE-001 assessment first.',
        });
      }
      if (url.endsWith('/api/demo/evaluation')) {
        return jsonResponse({
          evaluated_at: '2026-12-18T11:00:00Z',
          execution_mode: 'controlled_evaluation_harness',
          scenarios: [
            {
              scenario_id: 'EVAL-01',
              scenario_title: 'Software Engineer + Marketing Noise',
              employee_role: 'Software Engineer',
              department: 'Engineering',
              expected_case_ids: ['EXIT-001'],
              irrelevant_case_ids_injected: ['EXIT-IRR-99'],
              memory_disabled: {
                memory_enabled: false,
                total_controls: 4,
                baseline_controls: 4,
                resource_analysis_controls: 0,
                memory_derived_controls: 0,
                filtered_irrelevant_count: 0,
                expected_controls_matched: 1,
                expected_controls_total: 4,
                relevant_control_coverage: 0.25,
                missed_expected_controls: ['source code repository'],
                historical_reference_accuracy: 0.0,
                unnecessary_recommendations: 0,
                latency_ms: 1,
                recalled_case_ids: [],
              },
              memory_enabled: {
                memory_enabled: true,
                total_controls: 11,
                baseline_controls: 4,
                resource_analysis_controls: 5,
                memory_derived_controls: 2,
                filtered_irrelevant_count: 1,
                expected_controls_matched: 4,
                expected_controls_total: 4,
                relevant_control_coverage: 1.0,
                missed_expected_controls: [],
                historical_reference_accuracy: 1.0,
                unnecessary_recommendations: 0,
                latency_ms: 2,
                recalled_case_ids: ['EXIT-001'],
              },
            },
          ],
          notes: ['Controlled test'],
        });
      }
      throw new Error(`Unexpected fetch: ${method} ${url}`);
    });

    render(<OffboardingWorkspace />);

    await waitFor(() => {
      expect(screen.getByText(/Two-Case Offboarding Learning Demonstration/i)).toBeInTheDocument();
    });

    // Assess CASE-001
    await user.click(screen.getByRole('button', { name: /Assess with Hindsight Memory/i }));
    await waitFor(() => {
      expect(screen.getByText(/Hindsight Reflect Synthesis/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/2\. Current Resource Analysis/i)).toBeInTheDocument();
    expect(screen.getByText(/3\. Hindsight Memory Controls/i)).toBeInTheDocument();
    expect(screen.getAllByText('EXIT-001').length).toBeGreaterThanOrEqual(1);

    // Inspect Access Graph & Risk Findings tab + click node inspector button
    await user.click(screen.getByRole('tab', { name: /Access Graph & Risks/i }));
    expect(
      screen.getByLabelText('Employee access and dependency graph'),
    ).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Hindsight Precedent: EXIT-001' }));
    expect(
      screen.getAllByText(/Repository credential verification omitted\./i).length,
    ).toBeGreaterThanOrEqual(2);

    // Inspect Employees & Apps tab
    await user.click(screen.getByRole('tab', { name: /Employees & Apps/i }));
    expect(screen.getByText(/Synthetic Employee & Resource Ownership Workspace/i)).toBeInTheDocument();

    // Inspect Controlled Evaluation tab
    await user.click(screen.getByRole('tab', { name: /M07 Evaluation/i }));
    await waitFor(() => {
      expect(screen.getByText(/EVAL-01: Software Engineer \+ Marketing Noise/i)).toBeInTheDocument();
    });

    // Submit verified feedback lesson into Hindsight
    await user.click(screen.getByRole('tab', { name: /Learning Feedback/i }));
    await user.click(screen.getByRole('button', { name: /Retain Verified Discovery in Hindsight/i }));
    await waitFor(() => {
      expect(
        screen.getByText(/Verified lesson EXIT-002 retained into Hindsight \(live\)/i),
      ).toBeInTheDocument();
    });
  });
});

