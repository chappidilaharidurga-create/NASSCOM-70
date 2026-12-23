import axios from 'axios';
import type {
  AdminOverview,
  AnalysisDetail,
  AnalysisStatusResponse,
  AnalysisSummary,
  AnalyticsData,
  AuthResponse,
  DashboardStats,
  LanguageOption,
  PaginatedResponse,
  User,
} from '@/types/api';

const baseURL = import.meta.env.VITE_API_BASE_URL || '/api';

export const apiClient = axios.create({
  baseURL,
  withCredentials: true, // Uses HttpOnly cookie auth — no secrets stored in localStorage
  timeout: 60000,
});

export function extractErrorMessage(err: unknown, fallback = 'Request failed.'): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as { error?: { message?: string }; detail?: string } | undefined;
    if (data?.error?.message) return data.error.message;
    if (typeof data?.detail === 'string') return data.detail;
    if (err.code === 'ECONNABORTED') return 'Request timed out. Please try again.';
    if (!err.response) return 'Network error — could not reach the TRUTHGUARD AI backend.';
  }
  return fallback;
}

export const authApi = {
  register: (payload: { email: string; full_name: string; password: string; organization?: string }) =>
    apiClient.post<AuthResponse>('/auth/register', payload).then((r) => r.data),
  login: (payload: { email: string; password: string }) =>
    apiClient.post<AuthResponse>('/auth/login', payload).then((r) => r.data),
  logout: () => apiClient.post<{ message: string }>('/auth/logout').then((r) => r.data),
  me: () => apiClient.get<User>('/auth/me').then((r) => r.data),
};

export const analysisApi = {
  analyzeText: (payload: {
    text: string;
    title?: string;
    language: LanguageOption;
    context?: string;
    source_url?: string;
  }) => apiClient.post<AnalysisDetail>('/analyze/text', payload).then((r) => r.data),

  uploadMedia: (
    modality: 'image' | 'video' | 'audio',
    formData: FormData,
    onProgress?: (percent: number) => void
  ) =>
    apiClient
      .post<AnalysisDetail | AnalysisStatusResponse>(`/analyze/${modality}`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (evt) => {
          if (onProgress && evt.total) {
            onProgress(Math.round((evt.loaded * 100) / evt.total));
          }
        },
      })
      .then((r) => r.data),

  getStatus: (id: string) =>
    apiClient.get<AnalysisStatusResponse>(`/analyze/${id}/status`).then((r) => r.data),
};

export const historyApi = {
  list: (params: Record<string, string | number | undefined>) =>
    apiClient.get<PaginatedResponse<AnalysisSummary>>('/history', { params }).then((r) => r.data),
  get: (id: string) => apiClient.get<AnalysisDetail>(`/history/${id}`).then((r) => r.data),
  remove: (id: string) => apiClient.delete<{ message: string }>(`/history/${id}`).then((r) => r.data),
  dashboardStats: () => apiClient.get<DashboardStats>('/dashboard/stats').then((r) => r.data),
  analytics: () => apiClient.get<AnalyticsData>('/analytics').then((r) => r.data),
};

export const reportApi = {
  submitFeedback: (payload: { analysis_id: string; helpful: boolean; comment?: string }) =>
    apiClient.post('/feedback', payload).then((r) => r.data),
  downloadPdfUrl: (analysisId: string) => `${baseURL}/reports/${analysisId}`,
};

export const profileApi = {
  get: () => apiClient.get<User>('/profile').then((r) => r.data),
  update: (payload: { full_name?: string; organization?: string; preferred_language?: LanguageOption }) =>
    apiClient.patch<User>('/profile', payload).then((r) => r.data),
  changePassword: (payload: { current_password: string; new_password: string }) =>
    apiClient.post<{ message: string }>('/profile/change-password', payload).then((r) => r.data),
};

export const adminApi = {
  overview: () => apiClient.get<AdminOverview>('/admin/overview').then((r) => r.data),
};
