import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { MemoryLab } from './components/MemoryLab';

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('M01 Hindsight Memory Lab', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('executes Retain, Recall, and Reflect through backend memory endpoints and displays case references', async () => {
    const user = userEvent.setup();

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = typeof input === 'string' ? input : input.toString();

      if (url.endsWith('/api/memory/status')) {
        return jsonResponse({
          request_id: 'req-status',
          operation: 'status',
          execution_status: 'ok',
          execution_mode: 'live',
          provider: 'hindsight',
          sdk_version: '1.3.2',
          api_url: 'https://api.hindsight.vectorize.io',
          bank_id: 'exitshield-ai-demo-bank',
          configured: true,
          reachable: true,
          bank_verified: true,
          provider_api_version: '1.3.2',
          message: "Hindsight memory bank 'exitshield-ai-demo-bank' is reachable and verified.",
        });
      }

      if (url.endsWith('/api/memory/retain')) {
        return jsonResponse({
          request_id: 'req-retain',
          operation: 'retain',
          execution_status: 'retained',
          execution_mode: 'live',
          bank_id: 'exitshield-ai-demo-bank',
          case_id: 'EXIT-001',
          document_id: 'EXIT-001',
          items_count: 1,
          redactions_applied: false,
          case_references: ['EXIT-001'],
          retained_at: '2026-12-18T09:45:00Z',
        });
      }

      if (url.endsWith('/api/memory/recall')) {
        return jsonResponse({
          request_id: 'req-recall',
          operation: 'recall',
          execution_status: 'completed',
          execution_mode: 'live',
          bank_id: 'exitshield-ai-demo-bank',
          query: 'developer offboarding failures involving repository credentials',
          total_results: 1,
          case_references: ['EXIT-001'],
          results: [
            {
              id: 'mem-1',
              text: '[Case ID: EXIT-001] Standard offboarding omitted repository credential verification.',
              memory_type: 'experience',
              case_id: 'EXIT-001',
              document_id: 'EXIT-001',
              context: 'verified_offboarding_experience',
              tags: ['case:EXIT-001'],
            },
          ],
        });
      }

      if (url.endsWith('/api/memory/reflect')) {
        return jsonResponse({
          request_id: 'req-reflect',
          operation: 'reflect',
          execution_status: 'completed',
          execution_mode: 'live',
          bank_id: 'exitshield-ai-demo-bank',
          query: 'How could future developer offboarding cases avoid the same mistake?',
          reflection:
            'Verify repository credentials when applicable during developer offboarding (referencing EXIT-001).',
          supporting_facts_count: 1,
          case_references: ['EXIT-001'],
        });
      }

      throw new Error(`Unexpected URL: ${url}`);
    });

    render(<MemoryLab />);

    await waitFor(() => {
      expect(screen.getByText('Hindsight Memory Connected')).toBeInTheDocument();
    });

    // 1. Retain EXIT-001
    await user.click(screen.getByRole('button', { name: /Retain Experience/i }));
    await waitFor(() => {
      expect(screen.getByText(/Experience Retained \(EXIT-001\)/i)).toBeInTheDocument();
    });

    // 2. Recall EXIT-001
    await user.click(screen.getByRole('button', { name: /Recall Precedents/i }));
    await waitFor(() => {
      expect(screen.getByText(/Recall Results \(1\)/i)).toBeInTheDocument();
    });
    expect(
      screen.getByText(/Standard offboarding omitted repository credential verification/i),
    ).toBeInTheDocument();

    // 3. Reflect on EXIT-001
    await user.click(screen.getByRole('button', { name: /Reflect on Lessons/i }));
    await waitFor(() => {
      expect(
        screen.getByText(/Verify repository credentials when applicable/i),
      ).toBeInTheDocument();
    });
    expect(screen.getAllByText('EXIT-001').length).toBeGreaterThanOrEqual(2);
  });

  it('surfaces real backend error responses without fabricating memories when unconfigured', async () => {
    const user = userEvent.setup();

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = typeof input === 'string' ? input : input.toString();
      if (url.endsWith('/api/memory/status')) {
        return jsonResponse({
          request_id: 'req-unconf',
          operation: 'status',
          execution_status: 'unconfigured',
          execution_mode: 'unconfigured',
          provider: 'hindsight',
          sdk_version: '1.3.2',
          api_url: 'https://api.hindsight.vectorize.io',
          bank_id: 'exitshield-ai-demo-bank',
          configured: false,
          reachable: false,
          bank_verified: false,
          provider_api_version: null,
          message: 'Hindsight API key is not configured.',
        });
      }
      if (url.endsWith('/api/memory/retain')) {
        return jsonResponse(
          {
            error: {
              code: 'MEMORY_NOT_CONFIGURED',
              message: 'Set a valid HINDSIGHT_API_KEY in C:\\ExitShieldAI\\.env.',
              request_id: 'req-err-503',
            },
          },
          503,
        );
      }
      throw new Error(`Unexpected URL: ${url}`);
    });

    render(<MemoryLab />);

    await waitFor(() => {
      expect(screen.getByText('Hindsight Credentials Not Configured')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Retain Experience/i }));

    const alertBox = await screen.findByRole('alert');
    expect(alertBox).toHaveTextContent('Retain Failed');
    expect(alertBox).toHaveTextContent('MEMORY_NOT_CONFIGURED');
    expect(alertBox).toHaveTextContent('req-err-503');
  });
});

