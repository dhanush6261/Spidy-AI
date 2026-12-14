// Spidy AI — 404 Not Found Page
import { useNavigate } from 'react-router-dom';
import { Home, Bot } from 'lucide-react';
import { motion } from 'framer-motion';

export default function NotFound() {
  const navigate = useNavigate();
  return (
    <div style={{
      height: '100vh', display: 'flex', flexDirection: 'column',
      alignItems: 'center', justifyContent: 'center',
      background: 'var(--bg-primary)', padding: 24,
    }}>
      <motion.div
        initial={{ scale: 0.8, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={{ type: 'spring', stiffness: 200 }}
        style={{ textAlign: 'center', maxWidth: 400 }}
      >
        <div style={{
          fontSize: '6rem', lineHeight: 1, marginBottom: 16,
          filter: 'drop-shadow(0 0 24px rgba(124,58,237,0.4))',
        }}>
          🕷️
        </div>
        <h1 style={{ fontSize: '4rem', fontWeight: 800, color: 'var(--accent)', marginBottom: 8 }}>404</h1>
        <h2 style={{ fontSize: '1.25rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: 12 }}>
          Page Not Found
        </h2>
        <p style={{ color: 'var(--text-muted)', marginBottom: 28, lineHeight: 1.6 }}>
          Spidy couldn't find this page. It may have moved or doesn't exist.
        </p>
        <button className="btn-primary" onClick={() => navigate('/dashboard')}>
          <Home size={18} /> Back to Dashboard
        </button>
      </motion.div>
    </div>
  );
}
