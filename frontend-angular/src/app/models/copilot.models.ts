export type RoleType = 'ADMIN' | 'SALES' | 'PURCHASE' | 'VIEWER';

export interface UserProfile {
  userId: number;
  username: string;
  fullName: string;
  tenantId: string;
  tenantName: string;
  dbName: string;
  role: RoleType;
}

export interface LoginResponse {
  token: string;
  user: UserProfile;
}

export interface KpiCard {
  label: string;
  value: string;
  subtext: string;
  tone: 'neutral' | 'positive' | 'warning' | 'danger';
}

export interface ChartSeries {
  chart_type: 'bar' | 'line';
  title: string;
  labels: string[];
  values: number[];
  unit: string;
  anomalies: string[];
}

export interface SecurityTrace {
  tenant_id: string;
  db_name: string;
  db_user: string;
  role: RoleType;
  llm_mode_used: string;
  prompt_guard_passed: boolean;
  rbac_decision: 'ALLOWED' | 'BLOCKED';
  allowed_tables: string[];
  masked_columns: string[];
  tool_used?: string | null;
  validated_sql?: string | null;
  block_reason?: string | null;
  latency_ms: number;
}

export interface CopilotQueryResponse {
  request_id: string;
  status: 'ok' | 'blocked';
  answer: string;
  kpis: KpiCard[];
  chart?: ChartSeries | null;
  table_columns: string[];
  table_rows: Record<string, unknown>[];
  security_trace: SecurityTrace;
}

export interface ErpOverview {
  tenantId: string;
  tenantName: string;
  dbName: string;
  role: RoleType;
  inventorySummary?: {
    total_skus: number;
    net_available_units: number;
    low_stock_count: number;
  };
  salesSummary?: {
    total_orders: number;
    total_revenue: number;
  };
  purchaseSummary?: {
    total_pos: number;
    total_spend: number;
  };
  activeVendors?: number;
}
