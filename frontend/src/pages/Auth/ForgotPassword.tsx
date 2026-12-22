// Spidy AI — Forgot Password Page
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Mail, ArrowLeft, Loader2, KeyRound } from 'lucide-react';
import { authApi } from '@/services/api';
import { useToast } from '@/contexts/ToastContext';

const schema = z.object({
  email: z.string().email('Invalid email address'),
});

type FormData = z.infer<typeof schema>;

export default function ForgotPassword() {
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [sentMessage, setSentMessage] = useState<string | null>(null);
  const [devToken, setDevToken] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({ resolver: zodResolver(schema) });

  const onSubmit = async (data: FormData) => {
    try {
      const res = await authApi.forgotPassword(data.email);
      setSentMessage(res.data.message);
      setDevToken(res.data.dev_reset_token ?? null);
      showToast('Password reset instructions sent', 'success');
    } catch (err: any) {
      const msg =
        err?.response?.data?.detail ??
        (!err?.response
          ? 'Server is waking up or unreachable. Please try again.'
          : 'Failed to request password reset.');
      showToast(msg, 'error');
    }
  };

  return (
    <div className="animate-fade-in">
      <div style={{ marginBottom: 28 }}>
        <h2 style={{ fontSize: '1.75rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: 8 }}>
          Forgot password
        </h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
          Enter your email and we&apos;ll send you a reset link
        </p>
      </div>

      {sentMessage ? (
        <div className="card" style={{ padding: 20, marginBottom: 20 }}>
          <p style={{ fontSize: '0.9rem', color: 'var(--text-primary)', lineHeight: 1.6, marginBottom: 12 }}>
            {sentMessage}
          </p>
          {devToken && (
            <button
              type="button"
              className="btn-primary"
              style={{ width: '100%', justifyContent: 'center', marginBottom: 10 }}
              onClick={() => navigate(`/reset-password?token=${encodeURIComponent(devToken)}`)}
            >
              <KeyRound size={16} /> Continue to Reset Password
            </button>
          )}
          <Link
            to="/reset-password"
            style={{ display: 'block', textAlign: 'center', fontSize: '0.85rem', color: 'var(--accent)', fontWeight: 600, textDecoration: 'none' }}
          >
            Already have a reset token? Reset password
          </Link>
        </div>
      ) : (
        <form onSubmit={handleSubmit(onSubmit)} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: 6 }}>
              Email
            </label>
            <input
              {...register('email')}
              type="email"
              className="input"
              placeholder="you@example.com"
              autoComplete="email"
              id="forgot-email"
            />
            {errors.email && (
              <p style={{ fontSize: '0.8rem', color: 'var(--error)', marginTop: 4 }}>
                {errors.email.message}
              </p>
            )}
          </div>

          <button
            type="submit"
            className="btn-primary"
            disabled={isSubmitting}
            id="forgot-submit"
            style={{ width: '100%', justifyContent: 'center', padding: '12px 20px' }}
          >
            {isSubmitting ? (
              <><Loader2 size={18} className="animate-spin" /> Sending…</>
            ) : (
              <><Mail size={18} /> Send Reset Link</>
            )}
          </button>
        </form>
      )}

      <div style={{ marginTop: 24, textAlign: 'center', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
        <Link
          to="/login"
          style={{ color: 'var(--accent)', fontWeight: 600, textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: 6 }}
        >
          <ArrowLeft size={15} /> Back to Sign In
        </Link>
      </div>
    </div>
  );
}
