// Spidy AI — Shared TypeScript Types

export interface User {
  id: string;
  name: string;
  email: string;
  avatar?: string | null;
  bio?: string | null;
  is_active: boolean;
  is_verified: boolean;
  is_admin: boolean;
  language: string;
  created_at: string;
  updated_at: string;
}

export interface Profile {
  id: string;
  user_id: string;
  name: string;
  description?: string | null;
  system_prompt?: string | null;
  model: string;
  ai_provider: string;
  language: string;
  memory_enabled: boolean;
  is_default: boolean;
  avatar_emoji: string;
  temperature: number;
  max_tokens: number;
  created_at: string;
  updated_at: string;
}

export interface Message {
  id: string;
  chat_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  tokens: number;
  model?: string | null;
  is_error: boolean;
  created_at: string;
}

export interface Chat {
  id: string;
  user_id: string;
  profile_id?: string | null;
  title: string;
  model?: string | null;
  total_tokens: number;
  messages: Message[];
  created_at: string;
  updated_at: string;
}

export interface ChatListItem {
  id: string;
  user_id: string;
  profile_id?: string | null;
  title: string;
  model?: string | null;
  total_tokens: number;
  created_at: string;
  updated_at: string;
}

export interface Memory {
  id: string;
  user_id: string;
  profile_id?: string | null;
  memory_type: 'short_term' | 'long_term';
  category: 'personal' | 'work' | 'coding' | 'client' | 'study' | 'general';
  title: string;
  content: string;
  tags?: string | null;
  importance: number;
  created_at: string;
  updated_at: string;
}

export interface Task {
  id: string;
  user_id: string;
  title: string;
  description?: string | null;
  status: 'todo' | 'in_progress' | 'done' | 'failed';
  task_type: string;
  result?: string | null;
  priority: number;
  created_at: string;
  updated_at: string;
}

export interface Document {
  id: string;
  user_id: string;
  filename: string;
  original_name: string;
  file_type: string;
  file_size: number;
  mime_type?: string | null;
  status: 'pending' | 'processing' | 'done' | 'failed';
  extracted_text?: string | null;
  summary?: string | null;
  page_count?: number | null;
  word_count?: number | null;
  created_at: string;
  updated_at: string;
}

export interface Setting {
  id: string;
  user_id: string;
  theme: 'dark' | 'light' | 'system';
  language: string;
  default_model: string;
  ai_provider: string;
  openai_api_key?: string | null;
  has_openai_api_key?: boolean;
  ollama_url?: string | null;
  notifications_enabled: boolean;
  memory_enabled: boolean;
  auto_title: boolean;
  created_at: string;
  updated_at: string;
}

export interface Log {
  id: string;
  user_id?: string | null;
  level: string;
  category: string;
  action: string;
  detail?: string | null;
  ip_address?: string | null;
  status_code?: number | null;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface ApiError {
  detail: string;
}

export interface PaginationParams {
  skip?: number;
  limit?: number;
}

export type ToastType = 'success' | 'error' | 'info' | 'warning';

export interface Toast {
  id: string;
  type: ToastType;
  message: string;
}
