// Spidy AI — Login Page
import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Eye, EyeOff, LogIn, Loader2 } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useToast } from '@/contexts/ToastContext';

const schema = z.object({
  email: z.string().email('Invalid email address'),
  password: z.string().min(1, 'Password is required'),
});

type FormData = z.infer<typeof schema>;

export default function Login() {
  const { login } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [showPwd, setShowPwd] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({ resolver: zodResolver(schema) });

  const onSubmit = async (data: FormData) => {
    try {
      await login(data.email, data.password);
      showToast('Welcome back! 👋', 'success');
      navigate('/dashboard');
    } catch (err: any) {
      const msg =
        err?.response?.data?.detail ??
        (!err?.response
          ? 'Server is waking up or unreachable. Please wait a few seconds and try again.'
          : 'Login failed. Please try again.');
      showToast(msg, 'error');
    }
  };

  return (
    <div className="animate-fade-in">
      <div style={{ marginBottom: 32 }}>
        <h2 style={{ fontSize: '1.75rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: 8 }}>
          Welcome back
        </h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
          Sign in to your Spidy AI account
        </p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
        {/* Email */}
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
            id="login-email"
          />
          {errors.email && (
            <p style={{ fontSize: '0.8rem', color: 'var(--error)', marginTop: 4 }}>
              {errors.email.message}
            </p>
          )}
        </div>

        {/* Password */}
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
            <label style={{ fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)' }}>
              Password
            </label>
            <Link
              to="/forgot-password"
              style={{ fontSize: '0.8rem', color: 'var(--accent)', fontWeight: 500, textDecoration: 'none' }}
            >
              Forgot password?
            </Link>
          </div>
          <div style={{ position: 'relative' }}>
            <input
              {...register('password')}
              type={showPwd ? 'text' : 'password'}
              className="input"
              placeholder="••••••••"
              autoComplete="current-password"
              id="login-password"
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
          {errors.password && (
            <p style={{ fontSize: '0.8rem', color: 'var(--error)', marginTop: 4 }}>
              {errors.password.message}
            </p>
          )}
        </div>

        {/* Submit */}
        <button
          type="submit"
          className="btn-primary"
          disabled={isSubmitting}
          id="login-submit"
          style={{ width: '100%', justifyContent: 'center', padding: '12px 20px', marginTop: 4 }}
        >
          {isSubmitting ? (
            <><Loader2 size={18} className="animate-spin" /> Signing in…</>
          ) : (
            <><LogIn size={18} /> Sign In</>
          )}
        </button>
      </form>

      <div style={{ marginTop: 24, textAlign: 'center', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
        Don't have an account?{' '}
        <Link
          to="/register"
          style={{ color: 'var(--accent)', fontWeight: 600, textDecoration: 'none' }}
        >
          Create one free
        </Link>
        <div style={{ marginTop: 10 }}>
          <Link
            to="/admin/login"
            style={{ fontSize: '0.8rem', color: 'var(--text-muted)', textDecoration: 'none' }}
          >
            Admin Console →
          </Link>
        </div>
      </div>
    </div>
  );
}
