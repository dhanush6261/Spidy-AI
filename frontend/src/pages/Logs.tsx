// Spidy AI — Logs Page
import React, { useCallback, useEffect, useState } from 'react';
import { ScrollText, RefreshCw, Filter } from 'lucide-react';
import { logsApi } from '@/services/api';
import { useToast } from '@/contexts/ToastContext';
import type { Log } from '@/types';

const LEVEL_BADGE: Record<string, string> = {
  info: 'badge-blue', warning: 'badge-yellow', error: 'badge-red', debug: 'badge-green',
};

const LEVELS = ['all', 'info', 'warning', 'error', 'debug'];
const CATEGORIES = ['all', 'auth', 'chat', 'memory', 'file', 'task', 'system'];

export default function LogsPage() {
  const { showToast } = useToast();
  const [logs, setLogs] = useState<Log[]>([]);
  const [loading, setLoading] = useState(true);
  const [level, setLevel] = useState('all');
  const [category, setCategory] = useState('all');

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await logsApi.list({
        level: level !== 'all' ? level : undefined,
        category: category !== 'all' ? category : undefined,
        limit: 100,
      });
      setLogs(data);
    } catch { showToast('Failed to load logs', 'error'); }
    finally { setLoading(false); }
  }, [level, category, showToast]);

  useEffect(() => { load(); }, [load]);

  return (
    <div className="page-container">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: 8 }}>
            <ScrollText size={24} color="var(--accent)" /> Logs
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: 4 }}>
            {logs.length} entries
          </p>
        </div>
        <button className="btn-secondary" onClick={load}>
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      {/* Filters */}
      <div style={{ display: 'flex', gap: 12, marginBottom: 16, flexWrap: 'wrap', alignItems: 'center' }}>
        <Filter size={16} color="var(--text-muted)" />
        <div style={{ display: 'flex', gap: 6 }}>
          {LEVELS.map((l) => (
            <button
              key={l}
              onClick={() => setLevel(l)}
              style={{
                padding: '5px 12px', borderRadius: 99, border: 'none', cursor: 'pointer',
                fontSize: '0.78rem', fontWeight: 500, fontFamily: 'var(--font-sans)',
                background: level === l ? 'var(--accent)' : 'var(--bg-secondary)',
                color: level === l ? 'white' : 'var(--text-muted)',
                transition: 'all 0.15s',
              }}
            >
              {l.charAt(0).toUpperCase() + l.slice(1)}
            </button>
          ))}
        </div>
        <div style={{ display: 'flex', gap: 6 }}>
          {CATEGORIES.map((c) => (
            <button
              key={c}
              onClick={() => setCategory(c)}
              style={{
                padding: '5px 12px', borderRadius: 99, border: 'none', cursor: 'pointer',
                fontSize: '0.78rem', fontWeight: 500, fontFamily: 'var(--font-sans)',
                background: category === c ? 'var(--bg-tertiary)' : 'transparent',
                color: category === c ? 'var(--text-primary)' : 'var(--text-muted)',
                transition: 'all 0.15s',
              }}
            >
              {c.charAt(0).toUpperCase() + c.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {/* Log Table */}
      {loading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          {[1, 2, 3, 4, 5].map((i) => <div key={i} className="skeleton" style={{ height: 44, borderRadius: 8 }} />)}
        </div>
      ) : logs.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 60, color: 'var(--text-muted)' }}>
          <ScrollText size={48} style={{ margin: '0 auto 12px', opacity: 0.3 }} />
          <p>No logs found for selected filters</p>
        </div>
      ) : (
        <div className="logs-scroll-wrap" style={{
          background: 'var(--bg-secondary)', borderRadius: 12,
          border: '1px solid var(--border)',
        }}>
          {/* Header */}
          <div style={{
            display: 'grid', gridTemplateColumns: '120px 80px 100px 1fr 140px',
            padding: '10px 16px', background: 'var(--bg-tertiary)',
            fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-muted)',
            textTransform: 'uppercase', letterSpacing: '0.05em',
          }}>
            <span>Time</span><span>Level</span><span>Category</span>
            <span>Action</span><span>Status</span>
          </div>
          {logs.map((log, idx) => (
            <div
              key={log.id}
              style={{
                display: 'grid', gridTemplateColumns: '120px 80px 100px 1fr 140px',
                padding: '10px 16px', fontSize: '0.8rem',
                borderTop: idx === 0 ? 'none' : '1px solid var(--border)',
                alignItems: 'center',
                background: log.level === 'error' ? 'rgba(239,68,68,0.04)' : 'transparent',
              }}
            >
              <span style={{ color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', fontSize: '0.72rem' }}>
                {new Date(log.created_at).toLocaleTimeString()}
              </span>
              <span className={`badge ${LEVEL_BADGE[log.level] ?? 'badge-blue'}`} style={{ display: 'inline-flex' }}>
                {log.level}
              </span>
              <span style={{ color: 'var(--text-secondary)' }}>{log.category}</span>
              <span style={{ color: 'var(--text-primary)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                {log.action}
                {log.detail && (
                  <span style={{ color: 'var(--text-muted)', marginLeft: 6, fontSize: '0.75rem' }}>
                    — {log.detail.slice(0, 80)}
                  </span>
                )}
              </span>
              <span style={{ color: 'var(--text-muted)', fontSize: '0.72rem', fontFamily: 'var(--font-mono)' }}>
                {log.status_code ?? '—'} {log.ip_address ? `· ${log.ip_address}` : ''}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
