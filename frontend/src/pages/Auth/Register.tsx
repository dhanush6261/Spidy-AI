// Spidy AI — Register Page
import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Eye, EyeOff, UserPlus, Loader2 } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useToast } from '@/contexts/ToastContext';

const schema = z
  .object({
    name: z.string().min(2, 'Name must be at least 2 characters'),
    email: z.string().email('Invalid email address'),
    phoneNumber: z.string().optional(),
    verificationChannel: z.enum(['email', 'sms']),
    password: z
      .string()
      .min(8, 'Password must be at least 8 characters')
      .regex(/[A-Z]/, 'Must contain an uppercase letter')
      .regex(/[0-9]/, 'Must contain a number'),
    confirmPassword: z.string(),
  })
  .refine((d) => d.password === d.confirmPassword, {
    message: 'Passwords do not match',
    path: ['confirmPassword'],
  });

type FormData = z.infer<typeof schema>;

export default function Register() {
  const { register: authRegister } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [showPwd, setShowPwd] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { verificationChannel: 'email' },
  });

  const onSubmit = async (data: FormData) => {
    try {
      await authRegister(
        data.name,
        data.email,
        data.password,
        data.phoneNumber?.trim() || undefined,
        data.verificationChannel
      );
      showToast('Account created! Welcome to Spidy AI 🚀', 'success');
      navigate('/dashboard');
    } catch (err: any) {
      const msg = err?.response?.data?.detail ?? 'Registration failed. Please try again.';
      showToast(msg, 'error');
    }
  };

  return (
    <div className="animate-fade-in">
      <div style={{ marginBottom: 32 }}>
        <h2 style={{ fontSize: '1.75rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: 8 }}>
          Create your account
        </h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
          Start your AI-powered productivity journey
        </p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
        {/* Name */}
        <div>
          <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: 6 }}>
            Full Name
          </label>
          <input
            {...register('name')}
            type="text"
            className="input"
            placeholder="Your name"
            autoComplete="name"
            id="reg-name"
          />
          {errors.name && (
            <p style={{ fontSize: '0.8rem', color: 'var(--error)', marginTop: 4 }}>{errors.name.message}</p>
          )}
        </div>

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
            id="reg-email"
          />
          {errors.email && (
            <p style={{ fontSize: '0.8rem', color: 'var(--error)', marginTop: 4 }}>{errors.email.message}</p>
          )}
        </div>

        {/* Mobile Number & OTP Channel */}
        <div className="responsive-grid-2" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: 6 }}>
              Mobile Number (Optional)
            </label>
            <input
              {...register('phoneNumber')}
              type="tel"
              className="input"
              placeholder="+919876543210"
              autoComplete="tel"
              id="reg-phone"
            />
          </div>
          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: 6 }}>
              Verify OTP Via
            </label>
            <select {...register('verificationChannel')} className="input" id="reg-channel">
              <option value="email">Email (Mail)</option>
              <option value="sms">Mobile (SMS OTP)</option>
            </select>
          </div>
        </div>

        {/* Password */}
        <div>
          <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: 6 }}>
            Password
          </label>
          <div style={{ position: 'relative' }}>
            <input
              {...register('password')}
              type={showPwd ? 'text' : 'password'}
              className="input"
              placeholder="Min 8 chars, 1 uppercase, 1 number"
              autoComplete="new-password"
              id="reg-password"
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
            <p style={{ fontSize: '0.8rem', color: 'var(--error)', marginTop: 4 }}>{errors.password.message}</p>
          )}
        </div>

        {/* Confirm Password */}
        <div>
          <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: 6 }}>
            Confirm Password
          </label>
          <input
            {...register('confirmPassword')}
            type={showPwd ? 'text' : 'password'}
            className="input"
            placeholder="Repeat password"
            autoComplete="new-password"
            id="reg-confirm-password"
          />
          {errors.confirmPassword && (
            <p style={{ fontSize: '0.8rem', color: 'var(--error)', marginTop: 4 }}>{errors.confirmPassword.message}</p>
          )}
        </div>

        {/* Submit */}
        <button
          type="submit"
          className="btn-primary"
          disabled={isSubmitting}
          id="reg-submit"
          style={{ width: '100%', justifyContent: 'center', padding: '12px 20px', marginTop: 4 }}
        >
          {isSubmitting ? (
            <><Loader2 size={18} className="animate-spin" /> Creating account…</>
          ) : (
            <><UserPlus size={18} /> Create Account</>
          )}
        </button>
      </form>

      <div style={{ marginTop: 24, textAlign: 'center', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
        Already have an account?{' '}
        <Link to="/login" style={{ color: 'var(--accent)', fontWeight: 600, textDecoration: 'none' }}>
          Sign in
        </Link>
      </div>
    </div>
  );
}
