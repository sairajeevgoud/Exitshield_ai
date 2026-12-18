import type { HealthCheckResult, HealthResponse } from '../types/health';

const DEFAULT_API_BASE_URL = 'http://127.0.0.1:8001';

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL as string | undefined;
  const raw = configured && configured.trim().length > 0 ? configured.trim() : DEFAULT_API_BASE_URL;
  return raw.replace(/\/+$/, '');
}

export function getHealthEndpointUrl(): string {
  return `${getApiBaseUrl()}/health`;
}

export async function fetchBackendHealth(signal?: AbortSignal): Promise<HealthCheckResult> {
  const endpoint = getHealthEndpointUrl();
  const startedAt = performance.now();

  const response = await fetch(endpoint, {
    method: 'GET',
    headers: {
      Accept: 'application/json',
    },
    signal,
  });

  const latencyMs = Math.max(1, Math.round(performance.now() - startedAt));

  if (!response.ok) {
    throw new Error(`Health endpoint returned HTTP ${response.status}`);
  }

  const data = (await response.json()) as HealthResponse;
  return {
    data,
    latencyMs,
    requestId: response.headers.get('x-request-id'),
    checkedAt: new Date().toISOString(),
  };
}

