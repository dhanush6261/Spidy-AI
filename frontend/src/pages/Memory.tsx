// Spidy AI — Memory Page
import React, { useCallback, useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Plus, Search, Brain, Trash2, Edit2, X, Check, Loader2 } from 'lucide-react';
import { memoryApi } from '@/services/api';
import { useToast } from '@/contexts/ToastContext';
import type { Memory } from '@/types';

const CATEGORIES = ['all', 'personal', 'work', 'coding', 'client', 'study', 'general'] as const;
const CATEGORY_COLORS: Record<string, string> = {
  personal: 'badge-purple', work: 'badge-blue', coding: 'badge-green',
  client: 'badge-yellow', study: 'badge-red', general: 'badge-blue',
};

interface MemoryFormProps {
  initial?: Partial<Memory>;
  onSave: (data: Partial<Memory>) => Promise<void>;
  onCancel: () => void;
}

function MemoryForm({ initial, onSave, onCancel }: MemoryFormProps) {
  const [title, setTitle] = useState(initial?.title ?? '');
  const [content, setContent] = useState(initial?.content ?? '');
  const [category, setCategory] = useState<string>(initial?.category ?? 'general');
  const [memoryType, setMemoryType] = useState<string>(initial?.memory_type ?? 'long_term');
  const [importance, setImportance] = useState(initial?.importance ?? 5);
  const [saving, setSaving] = useState(false);

  const handleSave = async () => {
    if (!title.trim() || !content.trim()) return;
    setSaving(true);
    try {
      await onSave({ title, content, category: category as Memory['category'], memory_type: memoryType as Memory['memory_type'], importance });
    } finally { setSaving(false); }
  };

  return (
    <div className="card" style={{ marginBottom: 16 }}>
      <h3 style={{ fontSize: '0.95rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: 14 }}>
        {initial?.id ? 'Edit Memory' : 'New Memory'}
      </h3>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <input className="input" placeholder="Memory title…" value={title} onChange={(e) => setTitle(e.target.value)} />
        <textarea className="textarea" placeholder="What do you want to remember?" value={content} onChange={(e) => setContent(e.target.value)} style={{ minHeight: 80 }} />
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <select className="input" value={category} onChange={(e) => setCategory(e.target.value)} style={{ flex: 1, minWidth: 140 }}>
            {CATEGORIES.filter((c) => c !== 'all').map((c) => <option key={c} value={c}>{c.charAt(0).toUpperCase() + c.slice(1)}</option>)}
          </select>
          <select className="input" value={memoryType} onChange={(e) => setMemoryType(e.target.value)} style={{ flex: 1, minWidth: 140 }}>
            <option value="long_term">Long-term</option>
            <option value="short_term">Short-term</option>
          </select>
          <div style={{ flex: 1, minWidth: 140 }}>
            <label style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Importance: {importance}</label>
            <input type="range" min={1} max={10} value={importance} onChange={(e) => setImportance(Number(e.target.value))} style={{ width: '100%' }} />
          </div>
        </div>
        <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
          <button className="btn-secondary" onClick={onCancel}><X size={16} /> Cancel</button>
          <button className="btn-primary" onClick={handleSave} disabled={saving || !title.trim() || !content.trim()}>
            {saving ? <Loader2 size={16} className="animate-spin" /> : <Check size={16} />}
            {initial?.id ? 'Update' : 'Save Memory'}
          </button>
        </div>
      </div>
    </div>
  );
}

export default function MemoryPage() {
  const { showToast } = useToast();
  const [memories, setMemories] = useState<Memory[]>([]);
  const [filtered, setFiltered] = useState<Memory[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('all');
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState<Memory | null>(null);

  const load = useCallback(async () => {
    try {
      const { data } = await memoryApi.list();
      setMemories(data);
    } catch { showToast('Failed to load memories', 'error'); }
    finally { setLoading(false); }
  }, [showToast]);

  useEffect(() => { load(); }, [load]);

  useEffect(() => {
    let list = memories;
    if (category !== 'all') list = list.filter((m) => m.category === category);
    if (search.trim()) {
      const q = search.toLowerCase();
      list = list.filter((m) =>
        m.title.toLowerCase().includes(q) || m.content.toLowerCase().includes(q)
      );
    }
    setFiltered(list);
  }, [memories, search, category]);

  const handleCreate = async (data: Partial<Memory>) => {
    const { data: created } = await memoryApi.create(data);
    setMemories((prev) => [created, ...prev]);
    setShowForm(false);
    showToast('Memory saved!', 'success');
  };

  const handleUpdate = async (data: Partial<Memory>) => {
    if (!editing) return;
    const { data: updated } = await memoryApi.update(editing.id, data);
    setMemories((prev) => prev.map((m) => (m.id === editing.id ? updated : m)));
    setEditing(null);
    showToast('Memory updated', 'success');
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this memory?')) return;
    await memoryApi.delete(id);
    setMemories((prev) => prev.filter((m) => m.id !== id));
    showToast('Memory deleted', 'info');
  };

  return (
    <div className="page-container">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: 8 }}>
            <Brain size={24} color="var(--accent)" /> Memory
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: 4 }}>
            {memories.length} items stored
          </p>
        </div>
        <button className="btn-primary" onClick={() => { setShowForm(true); setEditing(null); }}>
          <Plus size={16} /> Add Memory
        </button>
      </div>

      {/* Search & Filter */}
      <div style={{ display: 'flex', gap: 10, marginBottom: 16, flexWrap: 'wrap' }}>
        <div style={{ position: 'relative', flex: 1, minWidth: 200 }}>
          <Search size={16} style={{ position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
          <input
            className="input"
            placeholder="Search memories…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            style={{ paddingLeft: 38 }}
          />
        </div>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              onClick={() => setCategory(cat)}
              style={{
                padding: '6px 14px', borderRadius: 99, border: 'none', cursor: 'pointer',
                fontSize: '0.8rem', fontWeight: 500, fontFamily: 'var(--font-sans)',
                background: category === cat ? 'var(--accent)' : 'var(--bg-secondary)',
                color: category === cat ? 'white' : 'var(--text-secondary)',
                transition: 'all 0.15s',
              }}
            >
              {cat.charAt(0).toUpperCase() + cat.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {/* Form */}
      <AnimatePresence>
        {(showForm || editing) && (
          <motion.div initial={{ opacity: 0, y: -12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -12 }}>
            <MemoryForm
              initial={editing ?? undefined}
              onSave={editing ? handleUpdate : handleCreate}
              onCancel={() => { setShowForm(false); setEditing(null); }}
            />
          </motion.div>
        )}
      </AnimatePresence>

      {/* Memory Grid */}
      {loading ? (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 14 }}>
          {[1, 2, 3, 4].map((i) => <div key={i} className="skeleton" style={{ height: 120, borderRadius: 12 }} />)}
        </div>
      ) : filtered.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 60, color: 'var(--text-muted)' }}>
          <Brain size={48} style={{ margin: '0 auto 12px', opacity: 0.3 }} />
          <p>{search ? 'No memories match your search' : 'No memories yet. Add something to remember!'}</p>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 14 }}>
          <AnimatePresence>
            {filtered.map((mem) => (
              <motion.div
                key={mem.id}
                className="card"
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.95 }}
                whileHover={{ y: -2 }}
              >
                <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 8, marginBottom: 8 }}>
                  <span className={`badge ${CATEGORY_COLORS[mem.category] ?? 'badge-blue'}`}>
                    {mem.category}
                  </span>
                  <div style={{ display: 'flex', gap: 4 }}>
                    <button className="btn-ghost" style={{ padding: 4 }} onClick={() => setEditing(mem)}><Edit2 size={14} /></button>
                    <button className="btn-ghost" style={{ padding: 4, color: 'var(--error)' }} onClick={() => handleDelete(mem.id)}><Trash2 size={14} /></button>
                  </div>
                </div>
                <h3 style={{ fontSize: '0.9rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: 6 }}>{mem.title}</h3>
                <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', lineHeight: 1.5, display: '-webkit-box', WebkitLineClamp: 3, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>
                  {mem.content}
                </p>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 10 }}>
                  <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                    ⭐ {mem.importance}/10 · {mem.memory_type.replace('_', '-')}
                  </span>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>
        </div>
      )}
    </div>
  );
}
