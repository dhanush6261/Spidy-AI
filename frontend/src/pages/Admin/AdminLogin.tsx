// Spidy AI — Dedicated Admin Console Login & Access Request Page
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ShieldCheck, Lock, Mail, Loader2, ArrowLeft, UserCheck, Eye, EyeOff } from 'lucide-react';
import { adminApi } from '@/services/api';
import { useAuth } from '@/contexts/AuthContext';
import { useToast } from '@/contexts/ToastContext';

export default function AdminLogin() {
  const navigate = useNavigate();
  const { setSession } = useAuth();
  const { showToast } = useToast();

  const [mode, setMode] = useState<'login' | 'request'>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPwd, setShowPwd] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim() || !password) {
      showToast('Enter email and password', 'error');
      return;
    }
    setSubmitting(true);
    try {
      if (mode === 'login') {
        const { data } = await adminApi.login(email.trim(), password);
        setSession(data.access_token, data.refresh_token, data.user);
        showToast('Welcome to Spidy AI Admin Console', 'success');
        navigate('/admin');
      } else {
        const { data } = await adminApi.requestAccess(email.trim(), password);
        showToast(data.message, 'success');
        setMode('login');
      }
    } catch (err: any) {
      const msg =
        err?.response?.data?.detail ??
        (!err?.response
          ? 'Server is waking up or unreachable. Please wait a few seconds.'
          : 'Admin authentication failed');
      showToast(msg, 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="animate-fade-in">
      <div style={{ marginBottom: 24 }}>
        <div
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 8,
            padding: '4px 10px',
            borderRadius: 999,
            background: 'rgba(139, 92, 246, 0.14)',
            color: 'var(--accent)',
            fontSize: '0.75rem',
            fontWeight: 600,
            marginBottom: 12,
          }}
        >
          <ShieldCheck size={14} /> Enterprise Admin Portal
        </div>
        <h2 style={{ fontSize: '1.75rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: 6 }}>
          {mode === 'login' ? 'Admin Sign In' : 'Request Admin Access'}
        </h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.88rem' }}>
          {mode === 'login'
            ? 'Restricted console for platform analytics, approvals, and user governance'
            : 'Submit an admin approval request for review by an existing administrator'}
        </p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8, marginBottom: 18 }}>
        <button
          type="button"
          className={mode === 'login' ? 'btn-primary' : 'btn-ghost'}
          style={{ justifyContent: 'center' }}
          onClick={() => setMode('login')}
        >
          <Lock size={15} /> Admin Login
        </button>
        <button
          type="button"
          className={mode === 'request' ? 'btn-primary' : 'btn-ghost'}
          style={{ justifyContent: 'center' }}
          onClick={() => setMode('request')}
        >
          <UserCheck size={15} /> Request Access
        </button>
      </div>

      <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
        <div>
          <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: 6 }}>
            Email
          </label>
          <div style={{ position: 'relative' }}>
            <input
              type="email"
              className="input"
              placeholder="admin@company.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              id="admin-email"
            />
          </div>
        </div>

        <div>
          <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: 6 }}>
            Password
          </label>
          <div style={{ position: 'relative' }}>
            <input
              type={showPwd ? 'text' : 'password'}
              className="input"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              id="admin-password"
              style={{ paddingRight: 44 }}
            />
            <button
              type="button"
              aria-label={showPwd ? 'Hide password' : 'Show password'}
              onClick={() => setShowPwd((v) => !v)}
              style={{
                position: 'absolute',
                right: 12,
                top: '50%',
                transform: 'translateY(-50%)',
                background: 'none',
                border: 'none',
                cursor: 'pointer',
                color: 'var(--text-muted)',
                display: 'flex',
              }}
            >
              {showPwd ? <EyeOff size={18} /> : <Eye size={18} />}
            </button>
          </div>
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="btn-primary"
          style={{ width: '100%', justifyContent: 'center', padding: '12px 16px', marginTop: 4 }}
          id="admin-submit"
        >
          {submitting ? (
            <Loader2 size={18} className="animate-spin" />
          ) : mode === 'login' ? (
            <ShieldCheck size={18} />
          ) : (
            <Mail size={18} />
          )}
          {submitting
            ? 'Verifying…'
            : mode === 'login'
              ? 'Enter Admin Console'
              : 'Submit Approval Request'}
        </button>
      </form>

      <p style={{ textAlign: 'center', marginTop: 22, fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
        <Link
          to="/login"
          style={{ color: 'var(--accent)', fontWeight: 600, textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: 6 }}
        >
          <ArrowLeft size={14} /> Back to User Login
        </Link>
      </p>
    </div>
  );
}
