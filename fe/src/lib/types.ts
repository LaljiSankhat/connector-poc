export interface BaseResponse<T> {
  data: T;
  meta?: Record<string, any>;
  error?: {
    code: string;
    message: string;
    details?: any;
  };
}

export interface AllowedUser {
  id: string;
  email: string;
  is_active: boolean;
  isActive?: boolean;
  notes: string | null;
  created_at: string;
  createdAt?: string;
  updated_at: string;
  updatedAt?: string;
}

export interface AllowedUserCreate {
  email: string;
  is_active?: boolean;
  isActive?: boolean;
  notes?: string | null;
}

export interface AllowedUserUpdate {
  is_active?: boolean;
  isActive?: boolean;
  notes?: string | null;
}

export interface ApiLog {
  id: string;
  method: string;
  path: string;
  status_code: number;
  statusCode?: number;
  duration_ms: number;
  durationMs?: number;
  request_body: string | null;
  requestBody?: string | null;
  response_body: string | null;
  responseBody?: string | null;
  error_detail: string | null;
  errorDetail?: string | null;
  user_id: string | null;
  userId?: string | null;
  provider: string | null;
  created_at: string;
  createdAt?: string;
}

export interface ApiLogList {
  total: number;
  page: number;
  limit: number;
  items: ApiLog[];
}

export interface ApiLogStats {
  total_requests: number;
  totalRequests?: number;
  error_count: number;
  errorCount?: number;
  error_rate_percent: number;
  errorRatePercent?: number;
  avg_duration_ms: number;
  avgDurationMs?: number;
  requests_today: number;
  requestsToday?: number;
  active_users_today: number;
  activeUsersToday?: number;
}

export interface ConnectionActivity {
  id: string;
  user_id: string;
  userId?: string;
  provider: string;
  provider_account_email: string;
  providerAccountEmail?: string;
  connected_at: string;
  connectedAt?: string;
  last_used_at: string | null;
  lastUsedAt?: string | null;
  request_count: number;
  requestCount?: number;
}

export interface TopEndpointItem {
  path: string;
  count: number;
}

export interface ActivityStats {
  total_allowed_users: number;
  totalAllowedUsers?: number;
  active_allowed_users: number;
  activeAllowedUsers?: number;
  total_oauth_connections: number;
  totalOauthConnections?: number;
  gmail_connections: number;
  gmailConnections?: number;
  outlook_connections: number;
  outlookConnections?: number;
  total_requests: number;
  totalRequests?: number;
  requests_today: number;
  requestsToday?: number;
  top_endpoints: TopEndpointItem[];
  topEndpoints?: TopEndpointItem[];
}
