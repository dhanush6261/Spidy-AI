// Spidy AI — Enterprise Admin Console (Analytics, User Governance, Approvals, Audit Logs)
import { useEffect, useState } from 'react';
import {
  ShieldCheck, Users, MessageSquare, FileText, CheckSquare,
  HardDrive, UserCheck, UserX, Trash2, Search, ScrollText,
  RefreshCw, Eye, X, Ban, CheckCircle2,
} from 'lucide-react';
import { adminApi } from '@/services/api';
import { useAuth } from '@/contexts/AuthContext';
import { useToast } from '@/contexts/ToastContext';
import type { AdminAnalytics, AdminAuditLog, AdminUserItem } from '@/types';

type Tab = 'overview' | 'users' | 'logs';
type UserFilter = 'all' | 'pending_admin' | 'admins' | 'suspended';

function formatMb(bytes: number) {
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function AdminDashboard() {
  const { user: currentUser } = useAuth();
  const { showToast } = useToast();

  const [tab, setTab] = useState<Tab>('overview');
  const [analytics, setAnalytics] = useState<AdminAnalytics | null>(null);
  const [users, setUsers] = useState<AdminUserItem[]>([]);
  const [logs, setLogs] = useState<AdminAuditLog[]>([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState('');
  const [userFilter, setUserFilter] = useState<UserFilter>('all');
  const [logCategory, setLogCategory] = useState('');
  const [selectedUser, setSelectedUser] = useState<AdminUserItem | null>(null);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [aRes, uRes, lRes] = await Promise.all([
        adminApi.analytics(),
        adminApi.users({ filter_by: userFilter, ...(search.trim() ? { q: search.trim() } : {}) }),
        adminApi.logs({ ...(logCategory ? { category: logCategory } : {}), limit: 150 }),
      ]);
      setAnalytics(aRes.data);
      setUsers(uRes.data);
      setLogs(lRes.data);
    } catch (err: any) {
      showToast(err?.response?.data?.detail ?? 'Failed to load admin console', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [userFilter, logCategory]);

  const handleUserAction = async (
    target: AdminUserItem,
    payload: { is_active?: boolean; is_admin?: boolean; admin_action?: 'approve' | 'reject' },
    successMsg: string
  ) => {
    try {
      await adminApi.updateUser(target.id, payload);
      showToast(successMsg, 'success');
      await loadAll();
    } catch (err: any) {
      showToast(err?.response?.data?.detail ?? 'Action failed', 'error');
    }
  };

  const handleDeleteUser = async (target: AdminUserItem) => {
    if (!window.confirm(`Delete user ${target.email}? This immediately revokes all their sessions.`)) {
      return;
    }
    try {
      await adminApi.deleteUser(target.id);
      showToast(`Deleted ${target.email}`, 'success');
      if (selectedUser?.id === target.id) setSelectedUser(null);
      await loadAll();
    } catch (err: any) {
      showToast(err?.response?.data?.detail ?? 'Failed to delete user', 'error');
    }
  };

  const kpis = analytics?.kpis;

  return (
    <div className="page-container">
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12, marginBottom: 20 }}>
        <div>
          <h1 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: 8 }}>
            <ShieldCheck size={24} color="var(--accent)" /> Admin Console
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: 4 }}>
            Platform analytics, user governance, admin approval queue &amp; security audit logs
          </p>
        </div>
        <button className="btn-ghost" onClick={loadAll} disabled={loading}>
          <RefreshCw size={15} className={loading ? 'animate-spin' : ''} /> Refresh
        </button>
      </div>

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', gap: 8, marginBottom: 20, flexWrap: 'wrap' }}>
        <button className={tab === 'overview' ? 'btn-primary' : 'btn-ghost'} onClick={() => setTab('overview')}>
          Overview &amp; Analytics
        </button>
        <button className={tab === 'users' ? 'btn-primary' : 'btn-ghost'} onClick={() => setTab('users')}>
          <Users size={15} /> Users &amp; Approvals ({kpis?.pending_approvals ?? 0} pending)
        </button>
        <button className={tab === 'logs' ? 'btn-primary' : 'btn-ghost'} onClick={() => setTab('logs')}>
          <ScrollText size={15} /> Audit Logs
        </button>
      </div>

      {/* ── Overview & Analytics ──────────────────────────────────────────────── */}
      {tab === 'overview' && kpis && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: 12 }}>
            {[
              { label: 'Total Users', value: kpis.total_users, sub: `${kpis.active_users} active · ${kpis.suspended_users} suspended`, icon: <Users size={18} /> },
              { label: 'Pending Approvals', value: kpis.pending_approvals, sub: `${kpis.admin_users} admins total`, icon: <UserCheck size={18} /> },
              { label: 'Chats & Messages', value: kpis.total_messages, sub: `${kpis.total_chats} conversations`, icon: <MessageSquare size={18} /> },
              { label: 'Documents & Storage', value: kpis.total_documents, sub: formatMb(kpis.total_storage_bytes), icon: <HardDrive size={18} /> },
              { label: 'AI Tasks', value: kpis.total_tasks, sub: `${kpis.total_memories} stored memories`, icon: <CheckSquare size={18} /> },
            ].map((card) => (
              <div key={card.label} className="card" style={{ padding: 16 }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', color: 'var(--accent)', marginBottom: 8 }}>
                  <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontWeight: 600 }}>{card.label}</span>
                  {card.icon}
                </div>
                <div style={{ fontSize: '1.65rem', fontWeight: 700, color: 'var(--text-primary)' }}>{card.value}</div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: 4 }}>{card.sub}</div>
              </div>
            ))}
          </div>

          {/* Breakdowns */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 14 }}>
            <div className="card">
              <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: 12, display: 'flex', alignItems: 'center', gap: 6 }}>
                <FileText size={16} color="var(--accent)" /> Documents by Type
              </h3>
              {Object.keys(analytics.documents_by_type).length === 0 ? (
                <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>No documents uploaded yet.</p>
              ) : (
                Object.entries(analytics.documents_by_type).map(([type, count]) => (
                  <div key={type} style={{ marginBottom: 10 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', marginBottom: 4 }}>
                      <span style={{ textTransform: 'uppercase', fontWeight: 600 }}>{type}</span>
                      <span>{count}</span>
                    </div>
                    <div style={{ height: 6, borderRadius: 4, background: 'var(--bg-tertiary)', overflow: 'hidden' }}>
                      <div style={{ height: '100%', width: `${Math.min(100, (count / Math.max(1, kpis.total_documents)) * 100)}%`, background: 'var(--accent)' }} />
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="card">
              <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: 12, display: 'flex', alignItems: 'center', gap: 6 }}>
                <CheckSquare size={16} color="var(--accent)" /> Tasks by Status
              </h3>
              {Object.keys(analytics.tasks_by_status).length === 0 ? (
                <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>No tasks created yet.</p>
              ) : (
                Object.entries(analytics.tasks_by_status).map(([status, count]) => (
                  <div key={status} style={{ marginBottom: 10 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', marginBottom: 4 }}>
                      <span style={{ textTransform: 'capitalize', fontWeight: 600 }}>{status}</span>
                      <span>{count}</span>
                    </div>
                    <div style={{ height: 6, borderRadius: 4, background: 'var(--bg-tertiary)', overflow: 'hidden' }}>
                      <div style={{ height: '100%', width: `${Math.min(100, (count / Math.max(1, kpis.total_tasks)) * 100)}%`, background: 'var(--accent)' }} />
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Recent Signups */}
          <div className="card">
            <h3 style={{ fontSize: '0.92rem', fontWeight: 600, marginBottom: 12 }}>Recent Signups</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {analytics.recent_users.map((u) => (
                <div key={u.id} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '8px 10px', borderRadius: 8, background: 'var(--bg-tertiary)', fontSize: '0.82rem' }}>
                  <div>
                    <strong style={{ color: 'var(--text-primary)' }}>{u.name}</strong>{' '}
                    <span style={{ color: 'var(--text-muted)' }}>({u.email})</span>
                  </div>
                  <div style={{ display: 'flex', gap: 6 }}>
                    {u.is_admin && <span className="badge badge-blue">Admin</span>}
                    {u.admin_request_status === 'pending' && <span className="badge badge-yellow">Pending Approval</span>}
                    <span className={`badge ${u.is_active ? 'badge-green' : 'badge-red'}`}>
                      {u.is_active ? 'Active' : 'Suspended'}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ── Users & Approvals ─────────────────────────────────────────────────── */}
      {tab === 'users' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
            <div style={{ position: 'relative', flex: '1 1 240px' }}>
              <Search size={15} style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
              <input
                className="input"
                style={{ paddingLeft: 32 }}
                placeholder="Search by name or email…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && loadAll()}
              />
            </div>
            {(['all', 'pending_admin', 'admins', 'suspended'] as UserFilter[]).map((f) => (
              <button
                key={f}
                className={userFilter === f ? 'btn-primary' : 'btn-ghost'}
                style={{ fontSize: '0.8rem' }}
                onClick={() => setUserFilter(f)}
              >
                {f === 'all' ? 'All' : f === 'pending_admin' ? 'Pending Approval' : f === 'admins' ? 'Admins' : 'Suspended'}
              </button>
            ))}
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {users.map((u) => {
              const isSelf = u.id === currentUser?.id;
              return (
                <div key={u.id} className="card" style={{ padding: 14, display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 12 }}>
                  <div style={{ minWidth: 220 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                      <strong style={{ color: 'var(--text-primary)' }}>{u.name}</strong>
                      {u.is_admin && <span className="badge badge-blue">Admin</span>}
                      {u.admin_request_status === 'pending' && <span className="badge badge-yellow">Approval Requested</span>}
                      <span className={`badge ${u.is_active ? 'badge-green' : 'badge-red'}`}>
                        {u.is_active ? 'Active' : 'Suspended'}
                      </span>
                    </div>
                    <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: 3 }}>
                      {u.email} {u.phone_number ? `· ${u.phone_number}` : ''}
                    </p>
                    <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: 2 }}>
                      Chats: {u.chats_count} · Docs: {u.documents_count} · Tasks: {u.tasks_count} · Memories: {u.memories_count}
                    </p>
                  </div>

                  <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                    <button className="btn-ghost" style={{ fontSize: '0.76rem' }} onClick={() => setSelectedUser(u)}>
                      <Eye size={14} /> Details
                    </button>

                    {u.admin_request_status === 'pending' && (
                      <>
                        <button
                          className="btn-primary"
                          style={{ fontSize: '0.76rem', padding: '6px 10px' }}
                          onClick={() => handleUserAction(u, { admin_action: 'approve' }, `Approved ${u.email} as Admin`)}
                        >
                          <CheckCircle2 size={14} /> Approve Admin
                        </button>
                        <button
                          className="btn-ghost"
                          style={{ fontSize: '0.76rem', color: 'var(--error)' }}
                          onClick={() => handleUserAction(u, { admin_action: 'reject' }, `Rejected ${u.email}`)}
                        >
                          <UserX size={14} /> Reject
                        </button>
                      </>
                    )}

                    {!isSelf && (
                      <>
                        <button
                          className="btn-ghost"
                          style={{ fontSize: '0.76rem' }}
                          onClick={() =>
                            handleUserAction(
                              u,
                              { is_active: !u.is_active },
                              u.is_active ? `Suspended ${u.email}` : `Activated ${u.email}`
                            )
                          }
                        >
                          <Ban size={14} /> {u.is_active ? 'Suspend' : 'Activate'}
                        </button>
                        <button
                          className="btn-ghost"
                          style={{ fontSize: '0.76rem' }}
                          onClick={() =>
                            handleUserAction(
                              u,
                              { is_admin: !u.is_admin },
                              u.is_admin ? `Revoked admin from ${u.email}` : `Promoted ${u.email} to Admin`
                            )
                          }
                        >
                          <ShieldCheck size={14} /> {u.is_admin ? 'Revoke Admin' : 'Make Admin'}
                        </button>
                        <button
                          className="btn-ghost"
                          style={{ fontSize: '0.76rem', color: 'var(--error)' }}
                          onClick={() => handleDeleteUser(u)}
                        >
                          <Trash2 size={14} /> Delete
                        </button>
                      </>
                    )}
                  </div>
                </div>
              );
            })}
            {users.length === 0 && (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.88rem', textAlign: 'center', padding: 24 }}>
                No matching users found.
              </p>
            )}
          </div>
        </div>
      )}

      {/* ── Audit Logs ────────────────────────────────────────────────────────── */}
      {tab === 'logs' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            {['', 'admin', 'auth', 'chat', 'file', 'task'].map((cat) => (
              <button
                key={cat || 'all'}
                className={logCategory === cat ? 'btn-primary' : 'btn-ghost'}
                style={{ fontSize: '0.8rem', textTransform: 'capitalize' }}
                onClick={() => setLogCategory(cat)}
              >
                {cat || 'All Categories'}
              </button>
            ))}
          </div>

          <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            {logs.map((l) => (
              <div key={l.id} style={{ padding: '10px 14px', borderBottom: '1px solid var(--border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10, fontSize: '0.8rem' }}>
                <div>
                  <span className={`badge ${l.level === 'warning' || l.level === 'error' ? 'badge-red' : 'badge-blue'}`} style={{ marginRight: 8 }}>
                    {l.category}:{l.action}
                  </span>
                  <span style={{ color: 'var(--text-primary)' }}>{l.detail ?? '—'}</span>
                </div>
                <span style={{ color: 'var(--text-muted)', fontSize: '0.72rem', whiteSpace: 'nowrap' }}>
                  {new Date(l.created_at).toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── User Details Modal ────────────────────────────────────────────────── */}
      {selectedUser && (
        <div
          style={{
            position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.6)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 100, padding: 16,
          }}
          onClick={() => setSelectedUser(null)}
        >
          <div className="card" style={{ maxWidth: 440, width: '100%' }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
              <h3 style={{ fontSize: '1.05rem', fontWeight: 700 }}>User Details</h3>
              <button className="btn-ghost" style={{ padding: 4 }} onClick={() => setSelectedUser(null)}>
                <X size={16} />
              </button>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, fontSize: '0.85rem' }}>
              <div><strong>Name:</strong> {selectedUser.name}</div>
              <div><strong>Email:</strong> {selectedUser.email}</div>
              <div><strong>Phone:</strong> {selectedUser.phone_number ?? 'Not provided'}</div>
              <div><strong>Role:</strong> {selectedUser.is_admin ? 'Administrator' : 'Standard User'}</div>
              <div><strong>Approval Status:</strong> {selectedUser.admin_request_status}</div>
              <div><strong>Verified:</strong> {selectedUser.is_verified ? 'Yes' : 'No'}</div>
              <div><strong>Joined:</strong> {new Date(selectedUser.created_at).toLocaleString()}</div>
              <div><strong>Activity:</strong> {selectedUser.chats_count} chats, {selectedUser.documents_count} docs, {selectedUser.tasks_count} tasks, {selectedUser.memories_count} memories</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
