// Spidy AI — Forgot Password Page
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Mail, MessageSquare, ArrowLeft, Loader2, KeyRound } from 'lucide-react';
import { authApi } from '@/services/api';
import { useToast } from '@/contexts/ToastContext';

const schema = z.object({
  email: z.string().email('Invalid email address'),
  channel: z.enum(['email', 'sms']),
});

type FormData = z.infer<typeof schema>;

export default function ForgotPassword() {
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [sentMessage, setSentMessage] = useState<string | null>(null);
  const [submittedEmail, setSubmittedEmail] = useState<string>('');
  const [devOtp, setDevOtp] = useState<string | null>(null);

  const {
    register,
    watch,
    setValue,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { channel: 'email' },
  });

  const selectedChannel = watch('channel');

  const onSubmit = async (data: FormData) => {
    try {
      const res = await authApi.forgotPassword(data.email, data.channel);
      setSubmittedEmail(data.email);
      setSentMessage(res.data.message);
      setDevOtp(res.data.dev_otp ?? null);
      showToast('Verification code sent!', 'success');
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
          Choose whether to receive your 6-digit OTP via Email or Mobile SMS
        </p>
      </div>

      {sentMessage ? (
        <div className="card" style={{ padding: 20, marginBottom: 20 }}>
          <p style={{ fontSize: '0.9rem', color: 'var(--text-primary)', lineHeight: 1.6, marginBottom: 12 }}>
            {sentMessage}
          </p>
          {devOtp && (
            <p style={{ fontSize: '0.82rem', color: 'var(--accent)', marginBottom: 12, fontFamily: 'var(--font-mono)' }}>
              Dev OTP: {devOtp}
            </p>
          )}
          <button
            type="button"
            className="btn-primary"
            style={{ width: '100%', justifyContent: 'center', marginBottom: 10 }}
            onClick={() => navigate(`/reset-password?email=${encodeURIComponent(submittedEmail)}`)}
          >
            <KeyRound size={16} /> Enter 6-Digit OTP & Reset Password
          </button>
        </div>
      ) : (
        <form onSubmit={handleSubmit(onSubmit)} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: 6 }}>
              Account Email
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
              <p style={{ fontSize: '0.8rem', color: 'var(--error)', marginTop: 4 }}>{errors.email.message}</p>
            )}
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: 6 }}>
              Send Verification Code To
            </label>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
              <button
                type="button"
                className={selectedChannel === 'email' ? 'btn-primary' : 'btn-ghost'}
                style={{ justifyContent: 'center', padding: '10px 12px' }}
                onClick={() => setValue('channel', 'email')}
              >
                <Mail size={16} /> Email (Mail)
              </button>
              <button
                type="button"
                className={selectedChannel === 'sms' ? 'btn-primary' : 'btn-ghost'}
                style={{ justifyContent: 'center', padding: '10px 12px' }}
                onClick={() => setValue('channel', 'sms')}
              >
                <MessageSquare size={16} /> Mobile (SMS OTP)
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="btn-primary"
            style={{ width: '100%', justifyContent: 'center', padding: '12px 16px', fontSize: '0.95rem' }}
            id="forgot-submit"
          >
            {isSubmitting ? <Loader2 size={18} className="animate-spin" /> : <Mail size={18} />}
            {isSubmitting ? 'Sending OTP…' : 'Send 6-Digit OTP'}
          </button>
        </form>
      )}

      <p style={{ textAlign: 'center', marginTop: 24, fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
        <Link to="/login" style={{ color: 'var(--accent)', fontWeight: 600, textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: 6 }}>
          <ArrowLeft size={14} /> Back to Sign In
        </Link>
      </p>
    </div>
  );
}
