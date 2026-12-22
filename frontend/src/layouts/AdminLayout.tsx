// Spidy AI — Dedicated Admin Console Layout (isolated from User App)
import { Navigate, Outlet, useNavigate } from 'react-router-dom';
import { ShieldCheck, LogOut, Sun, Moon, MessageSquare } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useTheme } from '@/contexts/ThemeContext';
import { authApi } from '@/services/api';

export default function AdminLayout() {
  const { user, isLoading } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();

  if (isLoading) {
    return (
      <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'var(--bg-primary)' }}>
        <div style={{ width: 32, height: 32, border: '3px solid var(--border)', borderTopColor: 'var(--accent)', borderRadius: '50%', animation: 'spin 0.8s linear infinite' }} />
      </div>
    );
  }

  if (!user?.is_admin) {
    return <Navigate to="/admin/login" replace />;
  }

  const handleAdminLogout = () => {
    const refresh = localStorage.getItem('refresh_token');
    if (localStorage.getItem('access_token')) {
      authApi.logout(refresh).catch(() => {});
    }
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    navigate('/admin/login');
    window.location.href = '/admin/login';
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column', background: 'var(--bg-primary)' }}>
      {/* Dedicated Top Admin Bar */}
      <header
        className="admin-header"
        style={{
          height: 60,
          borderBottom: '1px solid var(--border)',
          background: 'var(--bg-secondary)',
          padding: '0 24px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          position: 'sticky',
          top: 0,
          zIndex: 30,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div
            style={{
              width: 34,
              height: 34,
              borderRadius: 10,
              background: 'var(--accent)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#fff',
            }}
          >
            <ShieldCheck size={18} />
          </div>
          <div>
            <div style={{ fontWeight: 700, fontSize: '0.95rem', color: 'var(--text-primary)' }}>
              Spidy AI — Admin Console
            </div>
            <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
              Signed in as {user.email}
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <a
            href="/dashboard"
            target="_blank"
            rel="noopener noreferrer"
            className="btn-ghost"
            style={{ textDecoration: 'none', fontSize: '0.82rem' }}
          >
            <MessageSquare size={15} /> AI Workspace
          </a>
          <button
            type="button"
            className="btn-ghost"
            onClick={toggleTheme}
            aria-label="Toggle theme"
          >
            {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
          </button>
          <button
            type="button"
            className="btn-ghost"
            style={{ color: 'var(--error)' }}
            onClick={handleAdminLogout}
          >
            <LogOut size={16} /> Sign Out
          </button>
        </div>
      </header>

      <main style={{ flex: 1, overflowY: 'auto' }}>
        <Outlet />
      </main>
    </div>
  );
}
