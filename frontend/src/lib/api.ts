// frontend/src/lib/api.ts
// Centralized Axios API client + TypeScript interface definitions

import axios, { AxiosError, AxiosInstance, AxiosResponse } from 'axios';

// ══════════════════════════════════════════════════════════════════════════
// TypeScript Interfaces
// ══════════════════════════════════════════════════════════════════════════

export interface Prediction {
  rank: number;
  drug_id: string;
  drug_name: string;
  score: number;
  evidence: string;
  safety_check: string;
  time_to_approval: string;
}

export interface PredictionResponse {
  disease: string;
  predictions: Prediction[];
  total: number;
  processing_time_ms: number;
}

export interface PredictRequest {
  disease_name: string;
  top_k?: number;
  include_evidence?: boolean;
}

export interface GraphNode {
  id: string;
  label: string;
  name: string;
  type: 'Drug' | 'Disease' | 'Gene' | 'Protein' | 'Tissue' | 'Pathway' | 'SideEffect' | 'Side Effect' | 'Entity';
  is_center?: boolean;
  degree?: number;
  // 3D positioning (populated by force-graph)
  x?: number;
  y?: number;
  z?: number;
}

export interface GraphLink {
  source: string;
  target: string;
  relation: string;
  score?: number;
}

export interface SubgraphData {
  nodes: GraphNode[];
  links: GraphLink[];
  center_id: string;
  total_nodes: number;
  total_links: number;
}

export interface FeedbackRecord {
  id: number;
  drug_id: string;
  drug_name: string;
  disease_id: string;
  disease_name: string;
  prediction_score: number;
  feedback: 'Plausible' | 'Impossible' | 'Not Sure';
  comments: string;
  timestamp: string;
  researcher_id: string;
}

export interface FeedbackListResponse {
  total: number;
  records: FeedbackRecord[];
}

export interface FeedbackPayload {
  drug_id: string;
  drug_name: string;
  disease_id: string;
  disease_name: string;
  prediction_score: number;
  feedback: 'Plausible' | 'Impossible' | 'Not Sure';
  comments?: string;
  researcher_id?: string;
}

export interface FeedbackCreateResponse {
  success: boolean;
  feedback_id: number;
  message: string;
}

export interface RetrainEvent {
  id: number;
  samples_count: number;
  triggered_at: string;
  status: string;
}

export interface FeedbackStats {
  total_feedback: number;
  plausible_count: number;
  impossible_count: number;
  not_sure_count: number;
  precision_rate: number;
  unique_drugs_evaluated: number;
  unique_diseases_evaluated: number;
  unprocessed_feedback: number;
  retrain_threshold: number;
  retrain_progress_pct: number;
  recent_retrain_events: RetrainEvent[];
}

export interface Citation {
  pmid: string;
  title: string;
  year?: number;
  authors: string;
  journal: string;
  url: string;
}

export interface SummaryResponse {
  drug_name: string;
  disease_name: string;
  summary: string;
  citations: Citation[];
  llm_enabled: boolean;
  cached: boolean;
  evidence_count: number;
  model_used: string;
}

export interface HealthComponent {
  neo4j: string;
  entity_resolver: string;
  inference_engine: string;
  safety_filter: string;
  survival_engine: string;
  active_learning: string;
  llm_provider: string;
  llm_status: string;
}

export interface HealthResponse {
  status: string;
  timestamp: number;
  project: string;
  environment: string;
  components: HealthComponent;
}

export interface ApiError {
  error: true;
  status_code: number;
  message: string;
}

// ══════════════════════════════════════════════════════════════════════════
// Axios Instance
// ══════════════════════════════════════════════════════════════════════════

const BASE_URL =
  import.meta.env.VITE_API_URL ||
  (typeof window !== 'undefined' && window.location.port !== '5173' && window.location.port !== '3000'
    ? ''
    : 'http://localhost:8000');
const TIMEOUT = 60_000;

const axiosInstance: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  timeout: TIMEOUT,
  headers: {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  },
});

// Response interceptor: normalize errors
axiosInstance.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error: AxiosError<ApiError>) => {
    const message =
      error.response?.data?.message ||
      error.message ||
      'An unexpected error occurred.';
    return Promise.reject(new Error(message));
  }
);

// ══════════════════════════════════════════════════════════════════════════
// API Functions
// ══════════════════════════════════════════════════════════════════════════

export const api = {
  // Health
  getHealth: (): Promise<HealthResponse> =>
    axiosInstance.get('/health').then((r) => r.data),

  // Predictions
  predict: (payload: PredictRequest): Promise<PredictionResponse> =>
    axiosInstance.post('/predict', payload).then((r) => r.data),

  // Subgraph
  getSubgraph: (drugId: string, diseaseId: string, hops = 2, maxNodes = 65): Promise<SubgraphData> =>
    axiosInstance
      .get(`/subgraph/${encodeURIComponent(drugId)}/${encodeURIComponent(diseaseId)}`, {
        params: { hops, max_nodes: maxNodes },
      })
      .then((r) => r.data),

  // Literature Summary
  getSummary: (drugId: string, diseaseId: string): Promise<SummaryResponse> =>
    axiosInstance
      .get(`/summary/${encodeURIComponent(drugId)}/${encodeURIComponent(diseaseId)}`)
      .then((r) => r.data),

  // Feedback — list
  getFeedback: (params?: {
    limit?: number;
    offset?: number;
    disease?: string;
    feedback?: string;
  }): Promise<FeedbackListResponse> =>
    axiosInstance.get('/feedback', { params }).then((r) => r.data),

  // Feedback — submit
  submitFeedback: (payload: FeedbackPayload): Promise<FeedbackCreateResponse> =>
    axiosInstance.post('/feedback', payload).then((r) => r.data),

  // Feedback — stats
  getFeedbackStats: (): Promise<FeedbackStats> =>
    axiosInstance.get('/feedback/stats').then((r) => r.data),
};

export default api;
