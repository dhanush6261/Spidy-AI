// Spidy AI — Settings Page
import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Settings, Sun, Moon, Key, Bot, Save, Loader2, User, Lock } from 'lucide-react';
import { settingsApi, authApi } from '@/services/api';
import { useAuth } from '@/contexts/AuthContext';
import { useTheme } from '@/contexts/ThemeContext';
import { useToast } from '@/contexts/ToastContext';
import type { Setting } from '@/types';

const MODELS = [
  'qwen2.5-coder:7b',
  'openai/gpt-oss-120b',
  'openai/gpt-oss-20b',
  'llama-3.3-70b-versatile',
  'llama-3.1-8b-instant',
  'gemini-2.5-flash',
  'gemini-2.0-flash',
  'gpt-4o',
  'gpt-4o-mini',
  'gpt-3.5-turbo',
  'gpt-4',
  'llama3.2',
  'llama3.1',
  'mistral',
];

export default function SettingsPage() {
  const { user, updateUser } = useAuth();
  const { theme, setTheme } = useTheme();
  const { showToast } = useToast();

  const [settings, setSettings] = useState<Setting | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  // Profile form
  const [name, setName] = useState(user?.name ?? '');
  const [bio, setBio] = useState(user?.bio ?? '');

  // Password form
  const [currPwd, setCurrPwd] = useState('');
  const [newPwd, setNewPwd] = useState('');
  const [changingPwd, setChangingPwd] = useState(false);

  useEffect(() => {
    settingsApi.get()
      .then(({ data }) => setSettings(data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const handleSaveSettings = async () => {
    if (!settings) return;
    setSaving(true);
    try {
      const { data } = await settingsApi.update({
        theme: settings.theme,
        default_model: settings.default_model,
        ai_provider: settings.ai_provider,
        openai_api_key: settings.openai_api_key ?? undefined,
        ollama_url: settings.ollama_url ?? undefined,
        memory_enabled: settings.memory_enabled,
        auto_title: settings.auto_title,
        notifications_enabled: settings.notifications_enabled,
      });
      setSettings(data);
      setTheme(data.theme as 'dark' | 'light');
      showToast('Settings saved!', 'success');
    } catch { showToast('Failed to save settings', 'error'); }
    finally { setSaving(false); }
  };

  const handleSaveProfile = async () => {
    try {
      const { data } = await authApi.updateMe({ name, bio });
      updateUser(data);
      showToast('Profile updated!', 'success');
    } catch { showToast('Failed to update profile', 'error'); }
  };

  const handleChangePassword = async () => {
    if (!currPwd || !newPwd) return;
    setChangingPwd(true);
    try {
      await authApi.changePassword(currPwd, newPwd);
      setCurrPwd(''); setNewPwd('');
      showToast('Password changed successfully', 'success');
    } catch (err: any) {
      showToast(err?.response?.data?.detail ?? 'Failed to change password', 'error');
    } finally { setChangingPwd(false); }
  };

  if (loading) {
    return (
      <div className="page-container">
        {[1, 2, 3].map((i) => <div key={i} className="skeleton" style={{ height: 200, borderRadius: 12, marginBottom: 16 }} />)}
      </div>
    );
  }

  return (
    <div className="page-container" style={{ maxWidth: 720 }}>
      <h1 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: 8, marginBottom: 24 }}>
        <Settings size={24} color="var(--accent)" /> Settings
      </h1>

      {/* Profile Section */}
      <motion.div className="card" style={{ marginBottom: 16 }} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
        <h2 style={{ fontSize: '0.95rem', fontWeight: 600, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: 8, marginBottom: 16 }}>
          <User size={18} color="var(--accent)" /> Profile
        </h2>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 12 }}>
          <div>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>Name</label>
            <input className="input" value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>Email</label>
            <input className="input" value={user?.email ?? ''} disabled style={{ opacity: 0.6 }} />
          </div>
        </div>
        <div style={{ marginBottom: 12 }}>
          <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>Bio</label>
          <textarea className="textarea" value={bio} onChange={(e) => setBio(e.target.value)} placeholder="Tell us about yourself…" style={{ minHeight: 60 }} />
        </div>
        <button className="btn-primary" onClick={handleSaveProfile}>
          <Save size={16} /> Save Profile
        </button>
      </motion.div>

      {/* Appearance */}
      <motion.div className="card" style={{ marginBottom: 16 }} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.05 }}>
        <h2 style={{ fontSize: '0.95rem', fontWeight: 600, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: 8, marginBottom: 16 }}>
          {theme === 'dark' ? <Moon size={18} color="var(--accent)" /> : <Sun size={18} color="var(--accent)" />} Appearance
        </h2>
        <div style={{ display: 'flex', gap: 10 }}>
          {(['dark', 'light'] as const).map((t) => (
            <button
              key={t}
              onClick={() => { setTheme(t); setSettings((s) => s ? { ...s, theme: t } : s); }}
              style={{
                flex: 1, padding: '14px 20px', borderRadius: 12, border: '2px solid',
                borderColor: theme === t ? 'var(--accent)' : 'var(--border)',
                background: theme === t ? 'var(--accent-light)' : 'var(--bg-tertiary)',
                cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8,
                color: theme === t ? 'var(--accent)' : 'var(--text-secondary)',
                fontFamily: 'var(--font-sans)', fontWeight: 500, fontSize: '0.875rem',
                transition: 'all 0.15s',
              }}
            >
              {t === 'dark' ? <Moon size={18} /> : <Sun size={18} />}
              {t.charAt(0).toUpperCase() + t.slice(1)} Mode
            </button>
          ))}
        </div>
      </motion.div>

      {/* AI Configuration */}
      {settings && (
        <motion.div className="card" style={{ marginBottom: 16 }} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}>
          <h2 style={{ fontSize: '0.95rem', fontWeight: 600, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: 8, marginBottom: 16 }}>
            <Bot size={18} color="var(--accent)" /> AI Configuration
          </h2>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 12 }}>
            <div>
              <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>AI Provider</label>
              <select className="input" value={settings.ai_provider} onChange={(e) => setSettings({ ...settings, ai_provider: e.target.value })}>
                <option value="openai">OpenAI</option>
                <option value="ollama">Ollama (Local)</option>
              </select>
            </div>
            <div>
              <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>Default Model</label>
              <select className="input" value={settings.default_model} onChange={(e) => setSettings({ ...settings, default_model: e.target.value })}>
                {MODELS.map((m) => <option key={m} value={m}>{m}</option>)}
              </select>
            </div>
          </div>
          <div style={{ marginBottom: 12 }}>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>
              <Key size={14} style={{ display: 'inline', marginRight: 4 }} />
              OpenAI API Key
            </label>
            <input
              className="input"
              type="password"
              placeholder={settings.has_openai_api_key ? 'API key saved (enter new key to replace)' : 'sk-… / gsk_…'}
              value={(settings as any).openai_api_key ?? ''}
              onChange={(e) => setSettings({ ...settings, ...{ openai_api_key: e.target.value } } as Setting)}
            />
          </div>
          {settings.ai_provider === 'ollama' && (
            <div style={{ marginBottom: 12 }}>
              <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>Ollama URL</label>
              <input
                className="input"
                placeholder="http://localhost:11434"
                value={(settings as any).ollama_url ?? ''}
                onChange={(e) => setSettings({ ...settings, ...{ ollama_url: e.target.value } } as Setting)}
              />
            </div>
          )}

          <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap', marginBottom: 16 }}>
            {[
              { key: 'memory_enabled', label: '🧠 Enable Memory' },
              { key: 'auto_title', label: '✏️ Auto-title Chats' },
              { key: 'notifications_enabled', label: '🔔 Notifications' },
            ].map(({ key, label }) => (
              <label key={key} style={{ display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                <input
                  type="checkbox"
                  checked={(settings as any)[key] ?? false}
                  onChange={(e) => setSettings({ ...settings, [key]: e.target.checked })}
                />
                {label}
              </label>
            ))}
          </div>

          <button className="btn-primary" onClick={handleSaveSettings} disabled={saving}>
            {saving ? <Loader2 size={16} className="animate-spin" /> : <Save size={16} />}
            Save Settings
          </button>
        </motion.div>
      )}

      {/* Change Password */}
      <motion.div className="card" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }}>
        <h2 style={{ fontSize: '0.95rem', fontWeight: 600, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: 8, marginBottom: 16 }}>
          <Lock size={18} color="var(--accent)" /> Change Password
        </h2>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <input className="input" type="password" placeholder="Current password" value={currPwd} onChange={(e) => setCurrPwd(e.target.value)} />
          <input className="input" type="password" placeholder="New password (min 8 chars, 1 uppercase, 1 number)" value={newPwd} onChange={(e) => setNewPwd(e.target.value)} />
          <button className="btn-secondary" onClick={handleChangePassword} disabled={changingPwd || !currPwd || !newPwd} style={{ alignSelf: 'flex-start' }}>
            {changingPwd ? <Loader2 size={16} className="animate-spin" /> : <Lock size={16} />}
            Change Password
          </button>
        </div>
      </motion.div>
    </div>
  );
}
