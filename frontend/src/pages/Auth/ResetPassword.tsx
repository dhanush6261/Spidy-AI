// Spidy AI — Reset Password Page
import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Eye, EyeOff, Lock, Loader2, ArrowLeft } from 'lucide-react';
import { authApi } from '@/services/api';
import { useToast } from '@/contexts/ToastContext';

const schema = z
  .object({
    email: z.string().email('Valid email address is required').optional().or(z.literal('')),
    otp: z.string().regex(/^\d{6}$/, 'Enter the 6-digit OTP').optional().or(z.literal('')),
    token: z.string().optional(),
    newPassword: z
      .string()
      .min(8, 'Password must be at least 8 characters')
      .regex(/[A-Z]/, 'Must contain an uppercase letter')
      .regex(/[0-9]/, 'Must contain a number'),
    confirmPassword: z.string(),
  })
  .refine((d) => d.newPassword === d.confirmPassword, {
    message: 'Passwords do not match',
    path: ['confirmPassword'],
  })
  .refine((d) => Boolean(d.token?.trim()) || (Boolean(d.email?.trim()) && Boolean(d.otp?.trim())), {
    message: 'Provide your email and 6-digit OTP',
    path: ['otp'],
  });

type FormData = z.infer<typeof schema>;

export default function ResetPassword() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [showPwd, setShowPwd] = useState(false);

  const urlToken = searchParams.get('token') ?? '';
  const urlEmail = searchParams.get('email') ?? '';

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { token: urlToken, email: urlEmail },
  });

  const onSubmit = async (data: FormData) => {
    try {
      await authApi.resetPassword({
        ...(data.token ? { token: data.token } : { email: data.email, otp: data.otp }),
        new_password: data.newPassword,
      });
      showToast('Password reset successful! Please sign in.', 'success');
      navigate('/login');
    } catch (err: any) {
      const msg = err?.response?.data?.detail ?? 'Invalid or expired OTP.';
      showToast(msg, 'error');
    }
  };

  return (
    <div className="animate-fade-in">
      <div style={{ marginBottom: 28 }}>
        <h2 style={{ fontSize: '1.75rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: 8 }}>
          Reset password
        </h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
          Enter your 6-digit verification code and choose a new password
        </p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
        {!urlToken && (
          <>
            <div>
              <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: 6 }}>
                Email
              </label>
              <input
                {...register('email')}
                type="email"
                className="input"
                placeholder="you@example.com"
                id="reset-email"
              />
              {errors.email && (
                <p style={{ fontSize: '0.8rem', color: 'var(--error)', marginTop: 4 }}>{errors.email.message}</p>
              )}
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: 6 }}>
                6-Digit OTP Code
              </label>
              <input
                {...register('otp')}
                type="text"
                inputMode="numeric"
                maxLength={6}
                className="input"
                placeholder="123456"
                id="reset-otp"
              />
              {errors.otp && (
                <p style={{ fontSize: '0.8rem', color: 'var(--error)', marginTop: 4 }}>{errors.otp.message}</p>
              )}
            </div>
          </>
        )}

        <div>
          <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: 6 }}>
            New Password
          </label>
          <div style={{ position: 'relative' }}>
            <input
              {...register('newPassword')}
              type={showPwd ? 'text' : 'password'}
              className="input"
              placeholder="Min 8 chars, 1 uppercase, 1 number"
              autoComplete="new-password"
              id="reset-password"
              style={{ paddingRight: 44 }}
            />
            <button
              type="button"
              onClick={() => setShowPwd((v) => !v)}
              style={{
                position: 'absolute', right: 12, top: '50%',
                transform: 'translateY(-50%)',
                background: 'none', border: 'none', cursor: 'pointer',
                color: 'var(--text-muted)', display: 'flex',
              }}
            >
              {showPwd ? <EyeOff size={18} /> : <Eye size={18} />}
            </button>
          </div>
          {errors.newPassword && (
            <p style={{ fontSize: '0.8rem', color: 'var(--error)', marginTop: 4 }}>{errors.newPassword.message}</p>
          )}
        </div>

        <div>
          <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: 6 }}>
            Confirm Password
          </label>
          <input
            {...register('confirmPassword')}
            type={showPwd ? 'text' : 'password'}
            className="input"
            placeholder="Re-enter your password"
            autoComplete="new-password"
            id="reset-confirm"
          />
          {errors.confirmPassword && (
            <p style={{ fontSize: '0.8rem', color: 'var(--error)', marginTop: 4 }}>{errors.confirmPassword.message}</p>
          )}
        </div>

        <button
          type="submit"
          disabled={isSubmitting}
          className="btn-primary"
          style={{ width: '100%', justifyContent: 'center', padding: '12px 16px', fontSize: '0.95rem' }}
          id="reset-submit"
        >
          {isSubmitting ? <Loader2 size={18} className="animate-spin" /> : <Lock size={18} />}
          {isSubmitting ? 'Resetting…' : 'Reset Password'}
        </button>
      </form>

      <p style={{ textAlign: 'center', marginTop: 24, fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
        <Link to="/login" style={{ color: 'var(--accent)', fontWeight: 600, textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: 6 }}>
          <ArrowLeft size={14} /> Back to Sign In
        </Link>
      </p>
    </div>
  );
}
