import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { ShieldCheck } from 'lucide-react';
import { authApi, extractErrorMessage } from '@/services/api';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address.'),
  password: z.string().min(1, 'Password is required.'),
});

type LoginValues = z.infer<typeof loginSchema>;

export const LoginPage: React.FC = () => {
  const { setUser } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [serverError, setServerError] = useState<string | null>(null);

  const from = (location.state as { from?: string } | null)?.from || '/dashboard';

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginValues>({ resolver: zodResolver(loginSchema) });

  const onSubmit = async (values: LoginValues) => {
    setServerError(null);
    try {
      const res = await authApi.login(values);
      setUser(res.user);
      showToast(`Welcome back, ${res.user.full_name}.`, 'success');
      navigate(from, { replace: true });
    } catch (err) {
      setServerError(extractErrorMessage(err, 'Invalid credentials.'));
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-void cyber-grid px-4 py-12">
      <div className="w-full max-w-md">
        <div className="mb-6 flex flex-col items-center text-center">
          <Link to="/" className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl border border-neon/40 bg-neon/10 text-neon">
            <ShieldCheck className="h-6 w-6" />
          </Link>
          <h1 className="text-2xl font-bold text-ink">Sign in to TRUTHGUARD AI</h1>
          <p className="mt-1 text-sm text-muted">Access your evidence-based verification workspace.</p>
        </div>

        <Card>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            {serverError && (
              <div role="alert" className="rounded-xl border border-[#FF5D6C]/40 bg-[#FF5D6C]/10 p-3 text-xs text-[#FF5D6C]">
                {serverError}
              </div>
            )}

            <div>
              <label htmlFor="email" className="mb-1.5 block text-xs font-medium text-muted">Email</label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                {...register('email')}
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2.5 text-sm text-ink placeholder:text-muted/60 focus:border-neon focus:outline-none"
                placeholder="analyst@example.com"
              />
              {errors.email && <p className="mt-1 text-xs text-[#FF5D6C]">{errors.email.message}</p>}
            </div>

            <div>
              <label htmlFor="password" className="mb-1.5 block text-xs font-medium text-muted">Password</label>
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                {...register('password')}
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2.5 text-sm text-ink placeholder:text-muted/60 focus:border-neon focus:outline-none"
                placeholder="••••••••"
              />
              {errors.password && <p className="mt-1 text-xs text-[#FF5D6C]">{errors.password.message}</p>}
            </div>

            <Button type="submit" variant="primary" size="lg" loading={isSubmitting} className="w-full">
              Sign In
            </Button>
          </form>

          <p className="mt-5 text-center text-xs text-muted">
            Don’t have an account?{' '}
            <Link to="/register" className="font-medium text-neon hover:underline">
              Create one
            </Link>
          </p>
        </Card>
      </div>
    </div>
  );
};
