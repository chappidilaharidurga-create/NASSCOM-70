export type Verdict = 'VERIFIED' | 'MISLEADING' | 'UNVERIFIED' | 'MIXED';
export type Modality = 'text' | 'image' | 'video' | 'audio';
export type EvidenceStrength = 'STRONG' | 'MODERATE' | 'LIMITED' | 'INSUFFICIENT';
export type ServiceStatus = 'COMPLETED' | 'UNAVAILABLE' | 'FAILED' | 'SKIPPED';
export type LanguageOption = 'auto' | 'en' | 'te' | 'hi';

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: 'user' | 'admin';
  organization?: string | null;
  preferred_language: string;
  is_active: boolean;
  created_at: string;
  last_login_at?: string | null;
}

export interface AuthResponse {
  user: User;
  token_type: string;
  expires_at: string;
}

export interface EvidenceSource {
  id: string;
  stance: 'SUPPORTING' | 'CONTRADICTING' | 'QUALIFYING' | 'NEUTRAL';
  title: string;
  url: string;
  publisher?: string | null;
  published_at?: string | null;
  retrieved_at: string;
  source_type: string;
  excerpt: string;
  credibility_notes?: string | null;
  provider_name: string;
}

export interface VerificationResult {
  verdict: Verdict;
  evidence_strength: EvidenceStrength;
  model_confidence?: number | null;
  rationale: string;
  method: string;
}

export interface ExtractedClaim {
  id: string;
  claim_index: number;
  original_text: string;
  normalized_text: string;
  language?: string | null;
  verifiability: string;
  timestamp_start_sec?: number | null;
  timestamp_end_sec?: number | null;
  verification?: VerificationResult | null;
  evidence_sources: EvidenceSource[];
}

export interface ServiceRun {
  id: string;
  service_name: string;
  provider_name: string;
  status: ServiceStatus;
  duration_ms?: number | null;
  detail?: string | null;
  version?: string | null;
}

export interface UploadedFileSummary {
  id: string;
  modality: string;
  original_filename: string;
  detected_mime: string;
  file_size_bytes: number;
  sha256_hash: string;
  metadata_json: Record<string, unknown>;
}

export interface AnalysisSummary {
  id: string;
  title: string;
  modality: Modality;
  status: string;
  verdict?: Verdict | null;
  model_confidence?: number | null;
  evidence_strength: EvidenceStrength;
  language_requested: string;
  language_detected?: string | null;
  progress_percent: number;
  current_stage: string;
  processing_duration_ms?: number | null;
  is_sample_data: boolean;
  created_at: string;
  completed_at?: string | null;
}

export interface AnalysisDetail extends AnalysisSummary {
  input_text?: string | null;
  context_text?: string | null;
  source_url?: string | null;
  extracted_text?: string | null;
  summary?: string | null;
  explanation?: string | null;
  limitations_json: string[];
  media_findings_json: Record<string, unknown>;
  credibility_factors_json: Array<{ factor: string; value: string; note?: string }>;
  error_message?: string | null;
  uploaded_file?: UploadedFileSummary | null;
  claims: ExtractedClaim[];
  service_runs: ServiceRun[];
}

export interface AnalysisStatusResponse {
  id: string;
  status: string;
  progress_percent: number;
  current_stage: string;
  verdict?: Verdict | null;
  error_message?: string | null;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ChartDatum {
  name?: string;
  date?: string;
  period?: string;
  value?: number;
  count?: number;
}

export interface DashboardStats {
  total_analyses: number;
  verified: number;
  misleading: number;
  unverified: number;
  mixed: number;
  media_analyses: number;
  recent_activity: AnalysisSummary[];
  daily_trend: ChartDatum[];
  verdict_distribution: ChartDatum[];
  modality_distribution: ChartDatum[];
}

export interface AnalyticsData {
  total_analyses: number;
  daily_trend: ChartDatum[];
  weekly_trend: ChartDatum[];
  monthly_trend: ChartDatum[];
  verdict_distribution: ChartDatum[];
  modality_distribution: ChartDatum[];
  evidence_strength_distribution: ChartDatum[];
  evaluation_note: string;
}

export interface AdminOverview {
  metrics: {
    total_users: number;
    total_analyses: number;
    failed_analyses: number;
    processing_analyses: number;
    failed_jobs: number;
    total_feedback: number;
  };
  providers: Array<{
    service: string;
    configured: boolean;
    provider: string;
    status: string;
  }>;
  recent_feedback: Array<{
    id: string;
    analysis_id: string;
    helpful: boolean;
    comment?: string | null;
    created_at: string;
  }>;
  users: Array<{
    id: string;
    email: string;
    full_name: string;
    role: string;
    is_active: boolean;
    created_at: string;
  }>;
  privacy_policy_note: string;
}
