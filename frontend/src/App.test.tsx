import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { App } from './App';

const MOCK_HEALTH_PAYLOAD = {
  status: 'ok',
  service: 'ExitShield AI',
  version: '0.8.0',
  milestone: 'M08',
  environment: 'development',
  timestamp: '2026-12-18T10:00:00Z',
  database: {
    status: 'ok',
    engine: 'sqlite',
  },
  integrations: {
    hindsight: {
      status: 'connected_m01',
      configured: true,
      connected: true,
    },
    groq: {
      status: 'unconfigured_m04',
      configured: false,
      connected: false,
    },
  },
};

const MOCK_MEMORY_STATUS = {
  request_id: 'req-mem-status-1',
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
  provider_api_version: '1.3.0',
  message: "Hindsight memory bank 'exitshield-ai-demo-bank' is reachable and verified.",
};

function jsonResponse(body: unknown, status = 200, headers: Record<string, string> = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'Content-Type': 'application/json',
      ...headers,
    },
  });
}

describe('ExitShield AI M00-M05 Shell & Health Connectivity', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('displays explicit loading state while awaiting GET /health', () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(
      () => new Promise<Response>(() => {}),
    );

    render(<App />);

    expect(screen.getByText('Checking API')).toBeInTheDocument();
    expect(
      screen.getByText(/Checking Backend Health Endpoint/i),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Refresh Status/i })).toBeDisabled();
  });

  it('renders product branding, connected backend telemetry, and switches sections cleanly', async () => {
    const user = userEvent.setup();

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = typeof input === 'string' ? input : input.toString();
      if (url.endsWith('/health')) {
        return jsonResponse(MOCK_HEALTH_PAYLOAD, 200, { 'X-Request-ID': 'req-smoke-001' });
      }
      if (url.endsWith('/api/memory/status')) {
        return jsonResponse(MOCK_MEMORY_STATUS);
      }
      if (url.endsWith('/api/employees')) {
        return jsonResponse([]);
      }
      if (url.endsWith('/api/exits')) {
        return jsonResponse([]);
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
          summary: 'Ready for two-case demonstration.',
        });
      }
      throw new Error(`Unexpected URL: ${url}`);
    });

    render(<App />);

    expect(screen.getAllByText('ExitShield AI').length).toBeGreaterThan(0);

    await waitFor(() => {
      expect(screen.getByText('Backend Connected')).toBeInTheDocument();
    });

    expect(
      await screen.findByText(/Two-Case Offboarding Learning Demonstration/i),
    ).toBeInTheDocument();

    // Switch to M01 Memory Lab
    await user.click(screen.getByRole('button', { name: /Hindsight Memory Lab \(M01\)/i }));
    await waitFor(() => {
      expect(screen.getByText('Hindsight Persistent Memory Lab')).toBeInTheDocument();
    });

    // Switch to M00 Runtime & Architecture telemetry
    await user.click(screen.getByRole('button', { name: /Runtime & Architecture \(M00\)/i }));
    expect(screen.getByText('v0.8.0')).toBeInTheDocument();
    expect(screen.getByText('sqlite')).toBeInTheDocument();
    expect(screen.getByText('Connected (Live)')).toBeInTheDocument();
  });

  it('renders clear unavailable state and recovers on retry when backend comes online', async () => {
    const user = userEvent.setup();
    let healthAttempts = 0;

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = typeof input === 'string' ? input : input.toString();
      if (url.endsWith('/health')) {
        healthAttempts += 1;
        if (healthAttempts === 1) {
          throw new TypeError('Failed to fetch');
        }
        return jsonResponse(MOCK_HEALTH_PAYLOAD);
      }
      if (url.endsWith('/api/employees') || url.endsWith('/api/exits')) {
        return jsonResponse([]);
      }
      if (url.endsWith('/api/demo/two-case-summary')) {
        return jsonResponse({ error: { code: 'NOT_FOUND', message: 'Not seeded' } }, 404);
      }
      throw new Error(`Unexpected URL: ${url}`);
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Backend Service Unavailable/i)).toBeInTheDocument();
    });
    expect(screen.getByText('Backend Offline')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /Retry Connection/i }));

    await waitFor(() => {
      expect(screen.getByText('Backend Connected')).toBeInTheDocument();
    });
    expect(healthAttempts).toBe(2);
  });
});
