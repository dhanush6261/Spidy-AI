// Spidy AI — Axios API Client
// All backend API calls go through this centralized service layer.

import axios, { AxiosError } from 'axios';
import type { AxiosInstance, InternalAxiosRequestConfig } from 'axios';
import type {
  Chat, ChatListItem, Document, Log, Memory, Message,
  Profile, Setting, Task, TokenResponse, User,
} from '@/types';

const RAW_API_URL = (import.meta.env.VITE_API_URL || '').trim().replace(/\/+$/, '');
const BASE_URL = RAW_API_URL
  ? (RAW_API_URL.endsWith('/api') ? RAW_API_URL : `${RAW_API_URL}/api`)
  : '/api';

// ── Create Axios Instance ────────────────────────────────────────────────────
const api: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 65000,
});

// ── Request Interceptor: attach JWT ─────────────────────────────────────────
api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem('access_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// ── Response Interceptor: single-flight token refresh ────────────────────────
let _refreshPromise: Promise<string> | null = null;

async function refreshAccessToken(): Promise<string> {
  if (_refreshPromise) return _refreshPromise;

  const refresh = localStorage.getItem('refresh_token');
  if (!refresh) {
    _logout();
    throw new Error('No refresh token available');
  }

  _refreshPromise = axios
    .post<TokenResponse>(
      `${BASE_URL}/auth/refresh`,
      { refresh_token: refresh },
      { timeout: 15000 }
    )
    .then(({ data }) => {
      localStorage.setItem('access_token', data.access_token);
      localStorage.setItem('refresh_token', data.refresh_token);
      return data.access_token;
    })
    .catch((err) => {
      _logout();
      throw err;
    })
    .finally(() => {
      _refreshPromise = null;
    });

  return _refreshPromise;
}

api.interceptors.response.use(
  (res) => res,
  async (error: AxiosError) => {
    const original = error.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined;

    if (error.response?.status === 401 && original && !original._retry) {
      original._retry = true;
      try {
        const newToken = await refreshAccessToken();
        if (original.headers) {
          original.headers.Authorization = `Bearer ${newToken}`;
        }
        return api(original);
      } catch (refreshErr) {
        return Promise.reject(refreshErr);
      }
    }
    return Promise.reject(error);
  }
);

function _logout() {
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
  if (window.location.pathname !== '/login') {
    window.location.href = '/login';
  }
}

// ── Auth ─────────────────────────────────────────────────────────────────────
export const authApi = {
  register: (
    name: string,
    email: string,
    password: string,
    phone_number?: string,
    verification_channel: 'email' | 'sms' = 'email'
  ) =>
    api.post<TokenResponse>('/auth/register', {
      name,
      email,
      password,
      ...(phone_number ? { phone_number } : {}),
      verification_channel,
    }),

  verifyOtp: (email: string, otp: string) =>
    api.post('/auth/verify-otp', { email, otp }),

  login: (email: string, password: string, remember_me = false) =>
    api.post<TokenResponse>('/auth/login', { email, password, remember_me }),

  refresh: (refresh_token: string) =>
    api.post<TokenResponse>('/auth/refresh', { refresh_token }),

  logout: (refresh_token?: string | null) =>
    api.post('/auth/logout', refresh_token ? { refresh_token } : {}),

  getMe: () => api.get<User>('/auth/me'),

  updateMe: (data: Partial<{ name: string; bio: string; language: string; avatar: string }>) =>
    api.patch<User>('/auth/me', data),

  changePassword: (current_password: string, new_password: string) =>
    api.post('/auth/change-password', { current_password, new_password }),

  forgotPassword: (email: string, channel: 'email' | 'sms' = 'email') =>
    api.post<{
      message: string;
      channel: 'email' | 'sms';
      dev_otp?: string | null;
      dev_reset_token?: string | null;
    }>('/auth/forgot-password', { email, channel }),

  resetPassword: (payload: {
    email?: string;
    otp?: string;
    token?: string;
    new_password: string;
  }) => api.post('/auth/reset-password', payload),

  uploadAvatar: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return api.post<User>('/auth/avatar', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
};

// ── Profiles ──────────────────────────────────────────────────────────────────
export const profileApi = {
  list: () => api.get<Profile[]>('/profile'),

  get: (id: string) => api.get<Profile>(`/profile/${id}`),

  create: (data: Partial<Profile>) => api.post<Profile>('/profile', data),

  update: (id: string, data: Partial<Profile>) => api.patch<Profile>(`/profile/${id}`, data),

  delete: (id: string) => api.delete(`/profile/${id}`),
};

// ── Chat ──────────────────────────────────────────────────────────────────────
export const chatApi = {
  list: (params?: { profile_id?: string; skip?: number; limit?: number }) =>
    api.get<ChatListItem[]>('/chat', { params }),

  get: (id: string) => api.get<Chat>(`/chat/${id}`),

  create: (data: { title?: string; profile_id?: string; model?: string }) =>
    api.post<Chat>('/chat', data),

  delete: (id: string) => api.delete(`/chat/${id}`),

  sendMessage: (
    chatId: string,
    content: string,
    profile_id?: string,
    stream = false
  ) =>
    api.post<Message>(`/chat/${chatId}/send`, { content, profile_id, stream }),
};

// ── Streaming helper (SSE via fetch) ─────────────────────────────────────────
export async function streamMessage(
  chatId: string,
  content: string,
  profile_id?: string,
  onChunk?: (chunk: string) => void
): Promise<string> {
  const sendFetch = (authToken: string | null) =>
    fetch(`${BASE_URL}/chat/${chatId}/send`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
      },
      body: JSON.stringify({ content, profile_id, stream: true }),
    });

  let response = await sendFetch(localStorage.getItem('access_token'));
  if (response.status === 401) {
    const newToken = await refreshAccessToken();
    response = await sendFetch(newToken);
  }

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }

  const reader = response.body!.getReader();
  const decoder = new TextDecoder();
  let fullText = '';
  let buffer = '';

  const processEvent = (eventBlock: string): boolean => {
    const dataLines = eventBlock
      .split(/\r?\n/)
      .filter((line) => line.startsWith('data: '))
      .map((line) => line.slice(6));

    if (dataLines.length === 0) return false;
    const rawData = dataLines.join('\n');
    if (rawData === '[DONE]') return true;

    let chunk = rawData;
    try {
      const parsed = JSON.parse(rawData) as { delta?: string; error?: string };
      if (typeof parsed.error === 'string') {
        chunk = parsed.error;
      } else if (typeof parsed.delta === 'string') {
        chunk = parsed.delta;
      }
    } catch {
      // Fallback for plain-text SSE payloads
    }

    fullText += chunk;
    onChunk?.(chunk);
    return false;
  };

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const events = buffer.split(/\r?\n\r?\n/);
    buffer = events.pop() ?? '';
    for (const evt of events) {
      if (processEvent(evt)) return fullText;
    }
  }

  buffer += decoder.decode();
  if (buffer.trim()) {
    processEvent(buffer);
  }

  return fullText;
}

// ── Memory ────────────────────────────────────────────────────────────────────
export const memoryApi = {
  list: (params?: { profile_id?: string; category?: string; memory_type?: string }) =>
    api.get<Memory[]>('/memory', { params }),

  search: (query: string, category?: string, memory_type?: string, limit = 10) =>
    api.post<Memory[]>('/memory/search', { query, category, memory_type, limit }),

  get: (id: string) => api.get<Memory>(`/memory/${id}`),

  create: (data: Partial<Memory>) => api.post<Memory>('/memory', data),

  update: (id: string, data: Partial<Memory>) => api.patch<Memory>(`/memory/${id}`, data),

  delete: (id: string) => api.delete(`/memory/${id}`),
};

// ── Tasks ─────────────────────────────────────────────────────────────────────
export const taskApi = {
  list: (params?: { status_filter?: string; skip?: number; limit?: number }) =>
    api.get<Task[]>('/tasks', { params }),

  get: (id: string) => api.get<Task>(`/tasks/${id}`),

  create: (data: Partial<Task>) => api.post<Task>('/tasks', data),

  generate: (task_type: string, params: Record<string, string>, title?: string) =>
    api.post<Task>('/tasks/generate', { task_type, params, title }),

  update: (id: string, data: Partial<Task>) => api.patch<Task>(`/tasks/${id}`, data),

  exportDocx: (id: string) =>
    api.get(`/tasks/${id}/export`, { params: { format: 'docx' }, responseType: 'blob' }),

  delete: (id: string) => api.delete(`/tasks/${id}`),
};

// ── Admin API ───────────────────────────────────────────────────────────────
export const adminApi = {
  login: (email: string, password: string) =>
    api.post<TokenResponse>('/admin/login', { email, password }),

  requestAccess: (email: string, password: string) =>
    api.post<{ message: string; status: string }>('/admin/request-access', { email, password }),

  analytics: () => api.get('/admin/analytics'),

  users: (params?: { q?: string; filter_by?: string }) =>
    api.get('/admin/users', { params }),

  updateUser: (
    userId: string,
    payload: { is_active?: boolean; is_admin?: boolean; admin_action?: 'approve' | 'reject' }
  ) => api.patch(`/admin/users/${userId}`, payload),

  deleteUser: (userId: string) => api.delete(`/admin/users/${userId}`),

  logs: (params?: { category?: string; level?: string; limit?: number }) =>
    api.get('/admin/logs', { params }),
};

// ── Files ─────────────────────────────────────────────────────────────────────
export const fileApi = {
  list: (params?: { skip?: number; limit?: number }) =>
    api.get<Document[]>('/files', { params }),

  get: (id: string) => api.get<Document>(`/files/${id}`),

  upload: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return api.post<Document>('/files/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  delete: (id: string) => api.delete(`/files/${id}`),

  downloadUrl: (id: string) => `${BASE_URL}/files/${id}/download`,

  download: async (id: string, filename: string) => {
    const res = await api.get<Blob>(`/files/${id}/download`, { responseType: 'blob' });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
};

// ── Settings ──────────────────────────────────────────────────────────────────
export const settingsApi = {
  get: () => api.get<Setting>('/settings'),
  update: (data: Partial<Setting>) => api.patch<Setting>('/settings', data),
};

// ── Logs ──────────────────────────────────────────────────────────────────────
export const logsApi = {
  list: (params?: { level?: string; category?: string; skip?: number; limit?: number }) =>
    api.get<Log[]>('/logs', { params }),
};

export default api;
