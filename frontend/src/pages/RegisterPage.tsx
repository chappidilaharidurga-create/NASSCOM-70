import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { ShieldCheck } from 'lucide-react';
import { authApi, extractErrorMessage } from '@/services/api';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';

const registerSchema = z.object({
  full_name: z.string().min(2, 'Full name must be at least 2 characters.'),
  email: z.string().email('Enter a valid email address.'),
  organization: z.string().max(120).optional(),
  password: z.string().min(8, 'Password must be at least 8 characters.'),
});

type RegisterValues = z.infer<typeof registerSchema>;

export const RegisterPage: React.FC = () => {
  const { setUser } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (values: RegisterValues) => {
    setServerError(null);
    try {
      const res = await authApi.register(values);
      setUser(res.user);
      showToast('Account created successfully.', 'success');
      navigate('/dashboard', { replace: true });
    } catch (err) {
      setServerError(extractErrorMessage(err, 'Registration failed.'));
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-void cyber-grid px-4 py-12">
      <div className="w-full max-w-md">
        <div className="mb-6 flex flex-col items-center text-center">
          <Link to="/" className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl border border-neon/40 bg-neon/10 text-neon">
            <ShieldCheck className="h-6 w-6" />
          </Link>
          <h1 className="text-2xl font-bold text-ink">Create your account</h1>
          <p className="mt-1 text-sm text-muted">Start verifying text, images, video, and audio.</p>
        </div>

        <Card>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            {serverError && (
              <div role="alert" className="rounded-xl border border-[#FF5D6C]/40 bg-[#FF5D6C]/10 p-3 text-xs text-[#FF5D6C]">
                {serverError}
              </div>
            )}

            <div>
              <label htmlFor="full_name" className="mb-1.5 block text-xs font-medium text-muted">Full Name</label>
              <input
                id="full_name"
                type="text"
                {...register('full_name')}
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2.5 text-sm text-ink focus:border-neon focus:outline-none"
                placeholder="Priya Sharma"
              />
              {errors.full_name && <p className="mt-1 text-xs text-[#FF5D6C]">{errors.full_name.message}</p>}
            </div>

            <div>
              <label htmlFor="email" className="mb-1.5 block text-xs font-medium text-muted">Email</label>
              <input
                id="email"
                type="email"
                {...register('email')}
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2.5 text-sm text-ink focus:border-neon focus:outline-none"
                placeholder="analyst@example.com"
              />
              {errors.email && <p className="mt-1 text-xs text-[#FF5D6C]">{errors.email.message}</p>}
            </div>

            <div>
              <label htmlFor="organization" className="mb-1.5 block text-xs font-medium text-muted">Organization (optional)</label>
              <input
                id="organization"
                type="text"
                {...register('organization')}
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2.5 text-sm text-ink focus:border-neon focus:outline-none"
                placeholder="University / Newsroom / Security Team"
              />
            </div>

            <div>
              <label htmlFor="password" className="mb-1.5 block text-xs font-medium text-muted">Password</label>
              <input
                id="password"
                type="password"
                {...register('password')}
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2.5 text-sm text-ink focus:border-neon focus:outline-none"
                placeholder="Minimum 8 characters"
              />
              {errors.password && <p className="mt-1 text-xs text-[#FF5D6C]">{errors.password.message}</p>}
            </div>

            <Button type="submit" variant="primary" size="lg" loading={isSubmitting} className="w-full">
              Create Account
            </Button>
          </form>

          <p className="mt-5 text-center text-xs text-muted">
            Already registered?{' '}
            <Link to="/login" className="font-medium text-neon hover:underline">
              Sign in
            </Link>
          </p>
        </Card>
      </div>
    </div>
  );
};
