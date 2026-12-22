// Spidy AI — Auth Layout (login / register pages)
import { Outlet, Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { Bot } from 'lucide-react';

export default function AuthLayout() {
  const { isAuthenticated, isLoading, user } = useAuth();
  const location = useLocation();

  if (isLoading) return null;
  if (isAuthenticated) {
    if (location.pathname.startsWith('/admin')) {
      if (user?.is_admin) return <Navigate to="/admin" replace />;
    } else {
      return <Navigate to="/dashboard" replace />;
    }
  }

  return (
    <div
      className="auth-shell"
      style={{
        minHeight: '100vh',
        display: 'grid',
        gridTemplateColumns: '1fr 1fr',
        background: 'var(--bg-primary)',
      }}
    >
      {/* Left Panel — Branding */}
      <div
        className="auth-brand-panel"
        style={{
          background: 'linear-gradient(135deg, #1a0533 0%, #0d1117 50%, #0a1628 100%)',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '48px',
        position: 'relative',
        overflow: 'hidden',
      }}>
        {/* Decorative circles */}
        <div style={{
          position: 'absolute', top: -100, left: -100,
          width: 400, height: 400, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(124,58,237,0.3) 0%, transparent 70%)',
        }} />
        <div style={{
          position: 'absolute', bottom: -80, right: -80,
          width: 300, height: 300, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(236,72,153,0.2) 0%, transparent 70%)',
        }} />

        <div style={{ position: 'relative', textAlign: 'center', maxWidth: 400 }}>
          <div style={{
            width: 80, height: 80, borderRadius: 20,
            background: 'linear-gradient(135deg, var(--accent), #ec4899)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            margin: '0 auto 24px',
            boxShadow: '0 0 40px rgba(124,58,237,0.5)',
          }}>
            <Bot size={40} color="white" />
          </div>

          <h1 style={{ fontSize: '2.5rem', fontWeight: 800, color: '#e6edf3', marginBottom: 12 }}>
            Spidy AI
          </h1>
          <p style={{ fontSize: '1.1rem', color: '#8b949e', lineHeight: 1.6, marginBottom: 32 }}>
            Your intelligent personal assistant for work, creativity, and productivity
          </p>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            {[
              { emoji: '🧠', text: 'Long-term memory that remembers you' },
              { emoji: '⚡', text: 'Automate proposals, resumes & invoices' },
              { emoji: '📄', text: 'Understand PDFs, Excel, and documents' },
              { emoji: '🔀', text: 'Multiple profiles for every context' },
            ].map(({ emoji, text }) => (
              <div key={text} style={{ display: 'flex', alignItems: 'center', gap: 12, textAlign: 'left' }}>
                <span style={{ fontSize: '1.25rem', flexShrink: 0 }}>{emoji}</span>
                <span style={{ color: '#8b949e', fontSize: '0.9rem' }}>{text}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Right Panel — Auth Form */}
      <div
        className="auth-form-panel"
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '48px',
          background: 'var(--bg-primary)',
        }}
      >
        <div style={{ width: '100%', maxWidth: 420 }}>
          <Outlet />
        </div>
      </div>
    </div>
  );
}
