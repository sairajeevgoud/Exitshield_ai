import { getApiBaseUrl } from './health';
import type {
  ApiErrorEnvelope,
  MemoryStatusResponse,
  OffboardingExperienceInput,
  RecallMemoryRequest,
  RecallMemoryResponse,
  ReflectMemoryRequest,
  ReflectMemoryResponse,
  RetainMemoryResponse,
} from '../types/memory';

export class MemoryApiError extends Error {
  readonly code: string;
  readonly statusCode: number;
  readonly requestId: string | null;

  constructor(message: string, statusCode: number, code = 'API_ERROR', requestId: string | null = null) {
    super(message);
    this.name = 'MemoryApiError';
    this.statusCode = statusCode;
    this.code = code;
    this.requestId = requestId;
  }
}

async function parseResponse<T>(response: Response): Promise<T> {
  const headerReqId = response.headers.get('x-request-id');

  if (!response.ok) {
    let message = `Request failed with HTTP ${response.status}`;
    let code = 'HTTP_ERROR';
    let requestId = headerReqId;

    try {
      const errBody = (await response.json()) as ApiErrorEnvelope;
      if (errBody?.error?.message) {
        message = errBody.error.message;
      }
      if (errBody?.error?.code) {
        code = errBody.error.code;
      }
      if (errBody?.error?.request_id) {
        requestId = errBody.error.request_id;
      }
    } catch {
      // Non-JSON error body; fall back to HTTP status summary
    }

    throw new MemoryApiError(message, response.status, code, requestId);
  }

  return (await response.json()) as T;
}

export async function fetchMemoryStatus(signal?: AbortSignal): Promise<MemoryStatusResponse> {
  const response = await fetch(`${getApiBaseUrl()}/api/memory/status`, {
    method: 'GET',
    headers: { Accept: 'application/json' },
    signal,
  });
  return parseResponse<MemoryStatusResponse>(response);
}

export async function retainOffboardingExperience(
  payload: OffboardingExperienceInput,
): Promise<RetainMemoryResponse> {
  const response = await fetch(`${getApiBaseUrl()}/api/memory/retain`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
    },
    body: JSON.stringify(payload),
  });
  return parseResponse<RetainMemoryResponse>(response);
}

export async function recallOffboardingMemories(
  payload: RecallMemoryRequest,
): Promise<RecallMemoryResponse> {
  const response = await fetch(`${getApiBaseUrl()}/api/memory/recall`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
    },
    body: JSON.stringify(payload),
  });
  return parseResponse<RecallMemoryResponse>(response);
}

export async function reflectOffboardingMemories(
  payload: ReflectMemoryRequest,
): Promise<ReflectMemoryResponse> {
  const response = await fetch(`${getApiBaseUrl()}/api/memory/reflect`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
    },
    body: JSON.stringify(payload),
  });
  return parseResponse<ReflectMemoryResponse>(response);
}

