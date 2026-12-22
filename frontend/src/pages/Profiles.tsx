// Spidy AI — Profiles Page
import React, { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Plus, User2, Edit2, Trash2, Star, Check, X, Loader2 } from 'lucide-react';
import { profileApi } from '@/services/api';
import { useToast } from '@/contexts/ToastContext';
import type { Profile } from '@/types';

const EMOJIS = ['🤖', '💼', '💻', '🎓', '👤', '🎯', '📊', '✍️', '🔬', '🏆'];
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
  'codellama',
];

interface ProfileFormProps {
  initial?: Partial<Profile>;
  onSave: (data: Partial<Profile>) => Promise<void>;
  onCancel: () => void;
}

function ProfileForm({ initial, onSave, onCancel }: ProfileFormProps) {
  const [name, setName] = useState(initial?.name ?? '');
  const [description, setDescription] = useState(initial?.description ?? '');
  const [systemPrompt, setSystemPrompt] = useState(initial?.system_prompt ?? '');
  const [model, setModel] = useState(initial?.model ?? 'qwen2.5-coder:7b');
  const [provider, setProvider] = useState(initial?.ai_provider ?? 'ollama');
  const [emoji, setEmoji] = useState(initial?.avatar_emoji ?? '🤖');
  const [temperature, setTemperature] = useState(initial?.temperature ?? 0.7);
  const [maxTokens] = useState(initial?.max_tokens ?? 2048);
  const [memoryEnabled, setMemoryEnabled] = useState(initial?.memory_enabled ?? true);
  const [saving, setSaving] = useState(false);

  const handleSave = async () => {
    if (!name.trim()) return;
    setSaving(true);
    try {
      await onSave({ name, description, system_prompt: systemPrompt, model, ai_provider: provider, avatar_emoji: emoji, temperature, max_tokens: maxTokens, memory_enabled: memoryEnabled });
    } finally { setSaving(false); }
  };

  return (
    <div className="glass" style={{ padding: 24, marginBottom: 20 }}>
      <h3 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: 16 }}>
        {initial?.id ? 'Edit Profile' : 'Create Profile'}
      </h3>

      {/* Emoji Picker */}
      <div style={{ marginBottom: 12 }}>
        <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 6 }}>Avatar</label>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {EMOJIS.map((e) => (
            <button key={e} onClick={() => setEmoji(e)}
              style={{
                width: 38, height: 38, borderRadius: 8, border: '2px solid',
                borderColor: emoji === e ? 'var(--accent)' : 'var(--border)',
                background: emoji === e ? 'var(--accent-light)' : 'var(--bg-tertiary)',
                fontSize: '1.2rem', cursor: 'pointer',
              }}
            >{e}</button>
          ))}
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 12 }}>
        <div>
          <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>Profile Name *</label>
          <input className="input" placeholder="e.g. Work Assistant" value={name} onChange={(e) => setName(e.target.value)} />
        </div>
        <div>
          <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>AI Provider</label>
          <select className="input" value={provider} onChange={(e) => setProvider(e.target.value)}>
            <option value="openai">OpenAI</option>
            <option value="ollama">Ollama (Local)</option>
          </select>
        </div>
        <div>
          <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>Model</label>
          <select className="input" value={model} onChange={(e) => setModel(e.target.value)}>
            {MODELS.map((m) => <option key={m} value={m}>{m}</option>)}
          </select>
        </div>
        <div>
          <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>Temperature: {temperature}</label>
          <input type="range" min={0} max={2} step={0.1} value={temperature} onChange={(e) => setTemperature(Number(e.target.value))} style={{ width: '100%', marginTop: 6 }} />
        </div>
      </div>

      <div style={{ marginBottom: 12 }}>
        <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>Description</label>
        <input className="input" placeholder="What is this profile for?" value={description} onChange={(e) => setDescription(e.target.value)} />
      </div>

      <div style={{ marginBottom: 12 }}>
        <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>System Prompt</label>
        <textarea className="textarea" placeholder="You are a helpful assistant focused on…" value={systemPrompt} onChange={(e) => setSystemPrompt(e.target.value)} style={{ minHeight: 90 }} />
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 16 }}>
        <input type="checkbox" id="mem-enabled" checked={memoryEnabled} onChange={(e) => setMemoryEnabled(e.target.checked)} />
        <label htmlFor="mem-enabled" style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', cursor: 'pointer' }}>Enable memory for this profile</label>
      </div>

      <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
        <button className="btn-secondary" onClick={onCancel}><X size={16} /> Cancel</button>
        <button className="btn-primary" onClick={handleSave} disabled={saving || !name.trim()}>
          {saving ? <Loader2 size={16} className="animate-spin" /> : <Check size={16} />}
          {initial?.id ? 'Update' : 'Create Profile'}
        </button>
      </div>
    </div>
  );
}

export default function ProfilesPage() {
  const { showToast } = useToast();
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState<Profile | null>(null);

  const load = () => profileApi.list().then(({ data }) => setProfiles(data)).catch(() => {}).finally(() => setLoading(false));
  useEffect(() => { load(); }, []);

  const handleCreate = async (data: Partial<Profile>) => {
    const { data: created } = await profileApi.create(data);
    setProfiles((prev) => [...prev, created]);
    setShowForm(false);
    showToast('Profile created!', 'success');
  };

  const handleUpdate = async (data: Partial<Profile>) => {
    if (!editing) return;
    const { data: updated } = await profileApi.update(editing.id, data);
    setProfiles((prev) => prev.map((p) => (p.id === editing.id ? updated : p)));
    setEditing(null);
    showToast('Profile updated', 'success');
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this profile? All associated chats will be affected.')) return;
    await profileApi.delete(id);
    setProfiles((prev) => prev.filter((p) => p.id !== id));
    showToast('Profile deleted', 'info');
  };

  const handleSetDefault = async (id: string) => {
    await profileApi.update(id, { is_default: true });
    setProfiles((prev) => prev.map((p) => ({ ...p, is_default: p.id === id })));
    showToast('Default profile updated', 'success');
  };

  return (
    <div className="page-container">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: 8 }}>
            <User2 size={24} color="var(--accent)" /> Profiles
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: 4 }}>
            Create unlimited AI profiles with unique settings and prompts
          </p>
        </div>
        <button className="btn-primary" onClick={() => { setShowForm(true); setEditing(null); }}>
          <Plus size={16} /> New Profile
        </button>
      </div>

      <AnimatePresence>
        {(showForm || editing) && (
          <motion.div initial={{ opacity: 0, y: -12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -12 }}>
            <ProfileForm
              initial={editing ?? undefined}
              onSave={editing ? handleUpdate : handleCreate}
              onCancel={() => { setShowForm(false); setEditing(null); }}
            />
          </motion.div>
        )}
      </AnimatePresence>

      {loading ? (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 16 }}>
          {[1, 2, 3].map((i) => <div key={i} className="skeleton" style={{ height: 160, borderRadius: 12 }} />)}
        </div>
      ) : profiles.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 60, color: 'var(--text-muted)' }}>
          <User2 size={48} style={{ margin: '0 auto 12px', opacity: 0.3 }} />
          <p>No profiles yet. Create one to get started!</p>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 16 }}>
          {profiles.map((profile) => (
            <motion.div
              key={profile.id}
              className="card"
              whileHover={{ y: -3 }}
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 14, marginBottom: 12 }}>
                <div style={{
                  width: 52, height: 52, borderRadius: 14, fontSize: '1.5rem',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  background: 'var(--accent-light)',
                }}>
                  {profile.avatar_emoji}
                </div>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                    <h3 style={{ fontSize: '0.95rem', fontWeight: 600, color: 'var(--text-primary)' }}>{profile.name}</h3>
                    {profile.is_default && <span className="badge badge-purple">Default</span>}
                  </div>
                  <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: 2 }}>{profile.model} · {profile.ai_provider}</p>
                </div>
              </div>

              {profile.description && (
                <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginBottom: 10, lineHeight: 1.5 }}>
                  {profile.description}
                </p>
              )}

              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 12 }}>
                <span className="badge badge-green">🌡️ {profile.temperature}</span>
                <span className="badge badge-blue">🔤 {profile.max_tokens} tokens</span>
                {profile.memory_enabled && <span className="badge badge-purple">🧠 Memory ON</span>}
              </div>

              <div style={{ display: 'flex', gap: 6 }}>
                {!profile.is_default && (
                  <button className="btn-ghost" onClick={() => handleSetDefault(profile.id)} style={{ fontSize: '0.75rem' }}>
                    <Star size={14} /> Set Default
                  </button>
                )}
                <button className="btn-ghost" onClick={() => setEditing(profile)} style={{ marginLeft: 'auto' }}>
                  <Edit2 size={14} />
                </button>
                <button className="btn-ghost" style={{ color: 'var(--error)' }} onClick={() => handleDelete(profile.id)}>
                  <Trash2 size={14} />
                </button>
              </div>
            </motion.div>
          ))}
        </div>
      )}
    </div>
  );
}
