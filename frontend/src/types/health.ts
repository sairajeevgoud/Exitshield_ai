export interface DatabaseHealth {
  status: 'ok' | 'unavailable';
  engine: string;
}

export interface ProviderIntegrationStatus {
  status: string;
  configured: boolean;
  connected: boolean;
}

export interface IntegrationsHealth {
  hindsight: ProviderIntegrationStatus;
  groq: ProviderIntegrationStatus;
}

export interface HealthResponse {
  status: 'ok' | 'degraded';
  service: string;
  version: string;
  milestone: string;
  environment: string;
  timestamp: string;
  database: DatabaseHealth;
  integrations: IntegrationsHealth;
}

export interface HealthCheckResult {
  data: HealthResponse;
  latencyMs: number;
  requestId: string | null;
  checkedAt: string;
}

