export type OriginType = 'fact' | 'bank_position' | 'ai_inference';

export interface SourceRef {
  source_id: string;
  source_type: 'news' | 'bank_analytics' | 'client_data';
  title?: string | null;
  url?: string | null;
  published_at?: string | null;
}

export interface NewsItem {
  news_id: string;
  title: string;
  text: string;
  url?: string | null;
  published_at?: string | null;
  source_name?: string | null;
  industries?: string[];
  topics?: string[];
  event_type?: string | null;
}

export interface RankedEvent {
  event_id: string;
  cluster: NewsItem[];
  relevance_score: number;
  matched_features: string[];
  bank_analytics_refs: SourceRef[];
}

export interface BriefingEvent {
  event_id: string;
  title: string;
  relevance_score: number;
  event_type?: string | null;
  published_at?: string | null;
  url?: string | null;
}

export interface BriefingProduct {
  name: string;
  reason: string;
}

export interface CompanyBriefing {
  company_id: string;
  generated_at: string;
  summary: string;
  top_events: BriefingEvent[];
  key_risks: string[];
  urgent_actions: string[];
  focus_products: BriefingProduct[];
  share_text: string;
}

export interface Claim {
  text: string;
  origin: OriginType;
  source_refs?: SourceRef[];
  confidence?: number | null;
}

export interface Interpretation {
  event_id: string;
  company_id: string;
  what_happened: Claim[];
  why_important: Claim[];
  consequences: Claim[];
  suggested_actions: Claim[];
  bank_assessment: Claim[];
  basis: SourceRef[];
  trace_id?: string | null;
}

export interface CompanyFeatures {
  industry_okved_code?: string | null;
  industry_okved_name?: string | null;
  revenue?: number | null;
  scale_gradation?: string | null;
  business_stage?: string | null;
  age_gradation?: string | null;
  region?: string | null;
  city?: string | null;
  has_loans?: boolean;
  has_leasing?: boolean;
  has_deposits?: boolean;
  has_guarantees?: boolean;
  has_factoring?: boolean;
  has_rko?: boolean;
  has_payroll?: boolean;
  is_exporter_importer?: boolean;
  foreign_trade_countries?: string[];
  group_size?: number;
  top_counterparties?: string[];
}

export interface CompanyProfile {
  company_id: string;
  features: CompanyFeatures;
  confidence?: Record<string, number>;
}

export interface Counterparty {
  company_id: string;
  direction: 'outgoing' | 'incoming';
  pay_amt?: number | null;
  pay_cnt?: number | null;
  okved_name?: string | null;
  region?: string | null;
}

export interface CompanyGraph {
  company_id: string;
  group_id?: string | null;
  group_companies: string[];
  counterparties: Counterparty[];
  linked_via_persons: string[];
}

export interface CompanyListItem {
  company_id: string;
  okved_code?: string | null;
  okved_name?: string | null;
  region?: string | null;
  city?: string | null;
  revenue?: number | null;
  cl_type?: string | null;
  group_id?: string | null;
}

export interface TraceStep {
  step_no: number;
  tool_name: string;
  args: Record<string, any>;
  output_summary: Record<string, any>;
  source_ids: string[];
  cost_rub?: number | null;
  latency_ms?: number | null;
}

export interface Trace {
  run_id: string;
  company_id?: string | null;
  kind: string;
  status: string;
  steps: TraceStep[];
  used_features: string[];
  used_sources: SourceRef[];
  total_cost_rub: number;
}

export interface UserSession {
  login: string;
  displayName: string;
  role: string;
  companyId: string;
  token?: string;
}
