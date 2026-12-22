// Spidy AI — Tasks Page
import React, { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Plus, CheckSquare, Trash2, Circle, CheckCircle2, Clock, AlertCircle, Download } from 'lucide-react';
import { taskApi } from '@/services/api';
import { useToast } from '@/contexts/ToastContext';
import type { Task } from '@/types';
import { MarkdownContent } from '@/components/shared/MarkdownContent';

const STATUS_CONFIG = {
  todo:        { label: 'To Do',       icon: <Circle size={14} />,        badge: 'badge-yellow' },
  in_progress: { label: 'In Progress', icon: <Clock size={14} />,         badge: 'badge-blue'   },
  done:        { label: 'Done',        icon: <CheckCircle2 size={14} />,  badge: 'badge-green'  },
  failed:      { label: 'Failed',      icon: <AlertCircle size={14} />,   badge: 'badge-red'    },
};

const FILTERS = ['all', 'todo', 'in_progress', 'done', 'failed'] as const;

export default function TasksPage() {
  const { showToast } = useToast();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<string>('all');
  const [newTitle, setNewTitle] = useState('');
  const [adding, setAdding] = useState(false);
  const [expanded, setExpanded] = useState<string | null>(null);

  const load = () =>
    taskApi.list().then(({ data }) => setTasks(data)).catch(() => {}).finally(() => setLoading(false));

  useEffect(() => { load(); }, []);

  const handleAdd = async () => {
    if (!newTitle.trim()) return;
    setAdding(true);
    try {
      const { data } = await taskApi.create({ title: newTitle.trim(), task_type: 'manual' });
      setTasks((prev) => [data, ...prev]);
      setNewTitle('');
      showToast('Task created', 'success');
    } catch { showToast('Failed to create task', 'error'); }
    finally { setAdding(false); }
  };

  const handleStatus = async (task: Task, status: Task['status']) => {
    try {
      const { data } = await taskApi.update(task.id, { status });
      setTasks((prev) => prev.map((t) => (t.id === task.id ? data : t)));
    } catch { showToast('Failed to update', 'error'); }
  };

  const handleDelete = async (id: string) => {
    await taskApi.delete(id);
    setTasks((prev) => prev.filter((t) => t.id !== id));
    showToast('Task deleted', 'info');
  };

  const filtered = filter === 'all' ? tasks : tasks.filter((t) => t.status === filter);

  return (
    <div className="page-container">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: 8 }}>
            <CheckSquare size={24} color="var(--accent)" /> Tasks
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: 4 }}>
            {tasks.filter((t) => t.status !== 'done').length} active · {tasks.filter((t) => t.status === 'done').length} done
          </p>
        </div>
      </div>

      {/* Quick Add */}
      <div style={{ display: 'flex', gap: 10, marginBottom: 20 }}>
        <input
          className="input"
          placeholder="Add a new task…"
          value={newTitle}
          onChange={(e) => setNewTitle(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleAdd()}
          style={{ flex: 1 }}
          id="task-input"
        />
        <button className="btn-primary" onClick={handleAdd} disabled={adding || !newTitle.trim()} id="task-add">
          <Plus size={16} /> Add
        </button>
      </div>

      {/* Filter Tabs */}
      <div style={{ display: 'flex', gap: 6, marginBottom: 16, flexWrap: 'wrap' }}>
        {FILTERS.map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            style={{
              padding: '6px 14px', borderRadius: 99, border: 'none', cursor: 'pointer',
              fontSize: '0.8rem', fontWeight: 500, fontFamily: 'var(--font-sans)',
              background: filter === f ? 'var(--accent)' : 'var(--bg-secondary)',
              color: filter === f ? 'white' : 'var(--text-secondary)',
              transition: 'all 0.15s',
            }}
          >
            {f.replace('_', ' ').replace(/^\w/, (c) => c.toUpperCase())}
            {f !== 'all' && (
              <span style={{ marginLeft: 6, opacity: 0.7 }}>
                ({tasks.filter((t) => t.status === f).length})
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Task List */}
      {loading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {[1, 2, 3].map((i) => <div key={i} className="skeleton" style={{ height: 60, borderRadius: 12 }} />)}
        </div>
      ) : filtered.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 60, color: 'var(--text-muted)' }}>
          <CheckSquare size={48} style={{ margin: '0 auto 12px', opacity: 0.3 }} />
          <p>No tasks here. {filter === 'all' ? 'Add your first task above!' : `No ${filter.replace('_', ' ')} tasks.`}</p>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          <AnimatePresence>
            {filtered.map((task) => {
              const cfg = STATUS_CONFIG[task.status];
              return (
                <motion.div
                  key={task.id}
                  initial={{ opacity: 0, x: -12 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 12 }}
                  className="card"
                  style={{ padding: '14px 16px' }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    {/* Quick complete toggle */}
                    <button
                      onClick={() => handleStatus(task, task.status === 'done' ? 'todo' : 'done')}
                      style={{
                        background: 'none', border: 'none', cursor: 'pointer',
                        color: task.status === 'done' ? 'var(--success)' : 'var(--text-muted)',
                        display: 'flex', flexShrink: 0,
                      }}
                    >
                      {task.status === 'done' ? <CheckCircle2 size={20} /> : <Circle size={20} />}
                    </button>

                    <div style={{ flex: 1, minWidth: 0 }}>
                      <p style={{
                        fontSize: '0.9rem', fontWeight: 500, color: 'var(--text-primary)',
                        textDecoration: task.status === 'done' ? 'line-through' : 'none',
                        opacity: task.status === 'done' ? 0.6 : 1,
                      }}>
                        {task.title}
                      </p>
                      {task.task_type !== 'manual' && (
                        <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: 2 }}>
                          AI Generated · {task.task_type.replace('_', ' ')}
                        </p>
                      )}
                    </div>

                    <span className={`badge ${cfg.badge}`} style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                      {cfg.icon} {cfg.label}
                    </span>

                    {/* Status selector */}
                    <select
                      value={task.status}
                      onChange={(e) => handleStatus(task, e.target.value as Task['status'])}
                      style={{
                        background: 'var(--bg-tertiary)', border: '1px solid var(--border)',
                        borderRadius: 6, padding: '4px 8px', fontSize: '0.75rem',
                        color: 'var(--text-secondary)', cursor: 'pointer',
                      }}
                    >
                      <option value="todo">To Do</option>
                      <option value="in_progress">In Progress</option>
                      <option value="done">Done</option>
                      <option value="failed">Failed</option>
                    </select>

                    <button
                      className="btn-ghost"
                      onClick={() => handleDelete(task.id)}
                      style={{ color: 'var(--error)', padding: 4 }}
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>

                  {/* Result preview for AI tasks */}
                  {task.result && (
                    <div style={{ marginTop: 10 }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <button
                          className="btn-ghost"
                          onClick={() => setExpanded(expanded === task.id ? null : task.id)}
                          style={{ fontSize: '0.75rem' }}
                        >
                          {expanded === task.id ? '▲ Hide result' : '▼ View AI result'}
                        </button>
                        <button
                          className="btn-ghost"
                          onClick={async () => {
                            try {
                              const { data } = await taskApi.exportDocx(task.id);
                              const url = URL.createObjectURL(data);
                              const a = document.createElement('a');
                              a.href = url;
                              a.download = `${task.task_type || 'document'}.docx`;
                              a.click();
                              URL.revokeObjectURL(url);
                            } catch {
                              showToast('Failed to export Word document', 'error');
                            }
                          }}
                          style={{ fontSize: '0.75rem' }}
                        >
                          <Download size={13} /> Word (.docx)
                        </button>
                      </div>
                      <AnimatePresence>
                        {expanded === task.id && (
                          <motion.div
                            initial={{ height: 0, opacity: 0 }}
                            animate={{ height: 'auto', opacity: 1 }}
                            exit={{ height: 0, opacity: 0 }}
                            style={{
                              marginTop: 8, padding: 12, background: 'var(--bg-tertiary)',
                              borderRadius: 8, maxHeight: 300, overflowY: 'auto',
                            }}
                          >
                            <MarkdownContent
                              content={task.result}
                              style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}
                            />
                          </motion.div>
                        )}
                      </AnimatePresence>
                    </div>
                  )}
                </motion.div>
              );
            })}
          </AnimatePresence>
        </div>
      )}
    </div>
  );
}
