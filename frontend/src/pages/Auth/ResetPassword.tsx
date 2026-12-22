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
    token: z.string().min(10, 'Valid reset token is required'),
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
  });

type FormData = z.infer<typeof schema>;

export default function ResetPassword() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [showPwd, setShowPwd] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { token: searchParams.get('token') ?? '' },
  });

  const onSubmit = async (data: FormData) => {
    try {
      await authApi.resetPassword(data.token, data.newPassword);
      showToast('Password reset successful! Please sign in.', 'success');
      navigate('/login');
    } catch (err: any) {
      const msg = err?.response?.data?.detail ?? 'Invalid or expired reset token.';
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
          Choose a strong new password for your account
        </p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
        {!searchParams.get('token') && (
          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: 6 }}>
              Reset Token
            </label>
            <input
              {...register('token')}
              type="text"
              className="input"
              placeholder="Paste your reset token"
              id="reset-token"
            />
            {errors.token && (
              <p style={{ fontSize: '0.8rem', color: 'var(--error)', marginTop: 4 }}>{errors.token.message}</p>
            )}
          </div>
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
              aria-label="Toggle password visibility"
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
            placeholder="Repeat new password"
            autoComplete="new-password"
            id="reset-confirm-password"
          />
          {errors.confirmPassword && (
            <p style={{ fontSize: '0.8rem', color: 'var(--error)', marginTop: 4 }}>{errors.confirmPassword.message}</p>
          )}
        </div>

        <button
          type="submit"
          className="btn-primary"
          disabled={isSubmitting}
          id="reset-submit"
          style={{ width: '100%', justifyContent: 'center', padding: '12px 20px', marginTop: 4 }}
        >
          {isSubmitting ? (
            <><Loader2 size={18} className="animate-spin" /> Resetting…</>
          ) : (
            <><Lock size={18} /> Reset Password</>
          )}
        </button>
      </form>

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
