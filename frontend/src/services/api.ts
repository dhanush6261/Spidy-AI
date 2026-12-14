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
  timeout: 30000,
});

// ── Request Interceptor: attach JWT ─────────────────────────────────────────
api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem('access_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// ── Response Interceptor: auto-refresh token ────────────────────────────────
let _refreshing = false;
let _queue: Array<(token: string) => void> = [];

api.interceptors.response.use(
  (res) => res,
  async (error: AxiosError) => {
    const original = error.config as InternalAxiosRequestConfig & { _retry?: boolean };

    if (error.response?.status === 401 && !original._retry) {
      original._retry = true;
      const refresh = localStorage.getItem('refresh_token');
      if (!refresh) {
        _logout();
        return Promise.reject(error);
      }

      if (_refreshing) {
        return new Promise((resolve) => {
          _queue.push((token) => {
            original.headers!.Authorization = `Bearer ${token}`;
            resolve(api(original));
          });
        });
      }

      _refreshing = true;
      try {
        const { data } = await axios.post<TokenResponse>(`${BASE_URL}/auth/refresh`, {
          refresh_token: refresh,
        });
        localStorage.setItem('access_token', data.access_token);
        localStorage.setItem('refresh_token', data.refresh_token);
        _queue.forEach((cb) => cb(data.access_token));
        _queue = [];
        original.headers!.Authorization = `Bearer ${data.access_token}`;
        return api(original);
      } catch {
        _logout();
        return Promise.reject(error);
      } finally {
        _refreshing = false;
      }
    }
    return Promise.reject(error);
  }
);

function _logout() {
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
  window.location.href = '/login';
}

// ── Auth ─────────────────────────────────────────────────────────────────────
export const authApi = {
  register: (name: string, email: string, password: string) =>
    api.post<TokenResponse>('/auth/register', { name, email, password }),

  login: (email: string, password: string, remember_me = false) =>
    api.post<TokenResponse>('/auth/login', { email, password, remember_me }),

  refresh: (refresh_token: string) =>
    api.post<TokenResponse>('/auth/refresh', { refresh_token }),

  getMe: () => api.get<User>('/auth/me'),

  updateMe: (data: Partial<{ name: string; bio: string; language: string; avatar: string }>) =>
    api.patch<User>('/auth/me', data),

  changePassword: (current_password: string, new_password: string) =>
    api.post('/auth/change-password', { current_password, new_password }),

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
  const token = localStorage.getItem('access_token');
  const response = await fetch(`${BASE_URL}/chat/${chatId}/send`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({ content, profile_id, stream: true }),
  });

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }

  const reader = response.body!.getReader();
  const decoder = new TextDecoder();
  let fullText = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    const raw = decoder.decode(value);
    const lines = raw.split('\n');
    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const chunk = line.slice(6);
        if (chunk === '[DONE]') break;
        fullText += chunk;
        onChunk?.(chunk);
      }
    }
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

  delete: (id: string) => api.delete(`/tasks/${id}`),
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
