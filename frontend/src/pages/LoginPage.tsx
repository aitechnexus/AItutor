import { useState } from 'react';
import { useForm, UseFormRegister, FieldValues, Path } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { LogIn, Building2, Sparkles, ShieldCheck, GraduationCap, Mail, Lock, Eye, EyeOff, User, Loader2 } from 'lucide-react';
import { authApi, ApiError } from '../services/api';
import { useAuthStore } from '../stores/authStore';
import { Link } from 'react-router-dom';

// Simplified login schema - just email and password
const loginSchema = z.object({
  email: z.string().email('Invalid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
});

// Simplified registration schema
const registerSchema = z.object({
  email: z.string().email('Invalid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
  confirmPassword: z.string().min(8, 'Password must be at least 8 characters'),
  fullName: z.string().optional(),
  organizationName: z.string().optional(),
}).refine((data) => data.password === data.confirmPassword, {
  message: 'Passwords do not match',
  path: ['confirmPassword'],
});

type LoginForm = z.infer<typeof loginSchema>;
type RegisterForm = z.infer<typeof registerSchema>;

interface LoginResponse {
  access_token: string;
  user_id: string;
  role: string;
  tenant_id: string;
  subscription_plan?: string;
}

// Animated Input Component with Icons
interface AnimatedInputProps<T extends FieldValues> {
  label: string;
  icon: React.ReactNode;
  type?: string;
  placeholder: string;
  error?: string;
  register: UseFormRegister<T>;
  name: Path<T>;
  showPasswordToggle?: boolean;
}

function AnimatedInput<T extends FieldValues>({
  label,
  icon,
  type = 'text',
  placeholder,
  error,
  register,
  name,
  showPasswordToggle = false,
}: AnimatedInputProps<T>) {
  const [isFocused, setIsFocused] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const inputType = showPasswordToggle ? (showPassword ? 'text' : 'password') : type;
  const paddingRightClass = showPasswordToggle ? 'pr-10' : 'pr-4';

  return (
    <div className="space-y-1.5">
      <label className="block text-sm font-medium text-gray-700 transition-colors duration-200">
        {label}
      </label>
      <div className="relative group">
        <div
          className={`absolute left-3 top-1/2 -translate-y-1/2 transition-all duration-300 ${isFocused ? 'text-indigo-600 scale-110' : 'text-gray-400'
            }`}
        >
          {icon}
        </div>
        <input
          {...register(name)}
          type={inputType}
          placeholder={placeholder}
          onFocus={() => setIsFocused(true)}
          onBlur={() => setIsFocused(false)}
          aria-invalid={error ? 'true' : 'false'}
          aria-describedby={error ? `${String(name)}-error` : undefined}
          className={`block w-full pl-10 ${paddingRightClass} py-3 border rounded-xl shadow-sm 
            transition-all duration-300 ease-out
            focus:outline-none focus:ring-2 focus:ring-offset-0 focus:border-transparent
            ${error
              ? 'border-red-300 focus:ring-red-500/50'
              : 'border-gray-200 focus:ring-indigo-500/50 focus:border-indigo-500'
            }
            ${isFocused ? 'shadow-lg shadow-indigo-500/10 scale-[1.01]' : 'shadow-sm'}
            bg-gray-50/50 text-gray-900 placeholder-gray-400
            hover:border-gray-300 hover:bg-white
          `}
        />
        {showPasswordToggle && (
          <button
            type="button"
            onClick={() => setShowPassword(!showPassword)}
            aria-label={showPassword ? 'Hide password' : 'Show password'}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-indigo-600 transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 rounded"
          >
            {showPassword ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
          </button>
        )}
        <div
          className={`absolute inset-0 rounded-xl border-2 border-indigo-500/50 pointer-events-none transition-opacity duration-300 ${isFocused ? 'opacity-100' : 'opacity-0'
            }`}
        />
      </div>
      {error && (
        <p id={`${String(name)}-error`} role="alert" className="text-sm text-red-600 flex items-center gap-1 animate-fadeIn">
          <span className="inline-block w-1 h-1 bg-red-500 rounded-full" aria-hidden="true" />
          {error}
        </p>
      )}
    </div>
  );
}

export default function LoginPage() {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const login = useAuthStore((state) => state.login);

  const {
    register: registerLogin,
    handleSubmit: handleLoginSubmit,
    formState: { errors: loginErrors },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
  });

  const {
    register: registerRegister,
    handleSubmit: handleRegisterSubmit,
    formState: { errors: registerErrors },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
  });

  const onLoginSubmit = async (data: LoginForm) => {
    setIsLoading(true);
    setError(null);

    try {
      const response: LoginResponse = await authApi.login(data.email, data.password);

      login(response.access_token, {
        id: response.user_id,
        email: data.email,
        role: response.role,
        tenant_id: response.tenant_id,
        subscription_plan: response.subscription_plan,
      });
    } catch (err) {
      const apiError = err as ApiError;
      const detail = apiError.response?.data?.detail;
      if (typeof detail === 'string') {
        setError(detail);
      } else if (Array.isArray(detail)) {
        setError(detail.map((e: any) => e.msg).join(', '));
      } else if (typeof detail === 'object' && detail !== null) {
        setError(JSON.stringify(detail));
      } else {
        setError('Login failed. Please try again.');
      }
    } finally {
      setIsLoading(false);
    }
  };

  const onRegisterSubmit = async (data: RegisterForm) => {
    setIsLoading(true);
    setError(null);

    try {
      const response: LoginResponse = await authApi.register(
        data.email,
        data.password,
        data.fullName,
        data.organizationName
      );

      login(response.access_token, {
        id: response.user_id,
        email: data.email,
        role: response.role,
        tenant_id: response.tenant_id,
        subscription_plan: response.subscription_plan,
      });
    } catch (err) {
      const apiError = err as ApiError;
      const detail = apiError.response?.data?.detail;
      if (typeof detail === 'string') {
        setError(detail);
      } else if (Array.isArray(detail)) {
        setError(detail.map((e: any) => e.msg).join(', '));
      } else if (typeof detail === 'object' && detail !== null) {
        setError(JSON.stringify(detail));
      } else {
        setError('Registration failed. Please try again.');
      }
    } finally {
      setIsLoading(false);
    }
  };

  const switchMode = (newMode: 'login' | 'register') => {
    setMode(newMode);
    setError(null);
  };

  return (
    <div className="min-h-screen bg-slate-950 overflow-hidden">
      {/* Animated Background */}
      <div className="relative isolate min-h-screen">
        {/* Gradient Orbs */}
        <div className="absolute -top-40 -left-40 w-96 h-96 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-full opacity-20 blur-3xl animate-pulse" aria-hidden="true" />
        <div className="absolute -bottom-40 -right-40 w-96 h-96 bg-gradient-to-r from-purple-500 to-pink-600 rounded-full opacity-20 blur-3xl animate-pulse" style={{ animationDelay: '1s' }} aria-hidden="true" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-gradient-to-r from-indigo-600/10 to-purple-600/10 rounded-full blur-3xl" aria-hidden="true" />

        {/* Grid Pattern */}
        <div className="absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.02)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.02)_1px,transparent_1px)] bg-[size:72px_72px]" aria-hidden="true" />

        {/* Content */}
        <div className="relative flex min-h-screen items-center justify-center px-4 py-12 sm:px-6 lg:px-8">
          <div className="w-full max-w-md">
            {/* Logo and Branding */}
            <div className="text-center mb-8">
              <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white/5 border border-white/10 backdrop-blur-sm">
                <Sparkles className="h-4 w-4 text-indigo-300" aria-hidden="true" />
                AI-powered learning
              </div>
              <h1 className="mt-4 text-3xl font-bold text-white">
                Intelligent Tutoring
              </h1>
              <p className="mt-2 text-sm text-white/60">
                Secure AI-powered educational platform
              </p>
            </div>

            {/* Form Card with Glassmorphism */}
            <div className="rounded-3xl border border-white/20 bg-white/[0.97] p-6 sm:p-8 shadow-2xl shadow-indigo-500/10 backdrop-blur-xl relative overflow-hidden">
              {/* Subtle shimmer effect */}
              <div className="absolute inset-0 bg-gradient-to-br from-indigo-50/50 via-transparent to-purple-50/30 pointer-events-none" aria-hidden="true" />

              <div className="relative">
                {/* Header */}
                <div className="text-center">
                  <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-600 to-indigo-700 shadow-lg shadow-indigo-500/30 ring-4 ring-indigo-500/10">
                    <Building2 className="h-7 w-7 text-white" aria-hidden="true" />
                  </div>
                  <h2 className="mt-6 text-2xl sm:text-3xl font-bold text-gray-900">
                    {mode === 'login' ? 'Welcome back' : 'Create account'}
                  </h2>
                  <p className="mt-2 text-sm text-gray-500">
                    {mode === 'login'
                      ? 'Sign in with your email and password'
                      : 'Get started with your free account'}
                  </p>
                </div>

                {/* Error Alert */}
                {error && (
                  <div className="mt-6 animate-fadeIn" role="alert" aria-live="polite">
                    <div className="flex items-center gap-3 rounded-xl bg-red-50 border border-red-200/50 px-4 py-3 text-red-700">
                      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-red-100">
                        <span className="text-red-600 text-sm font-medium" aria-hidden="true">!</span>
                      </div>
                      <p className="text-sm font-medium">{error}</p>
                    </div>
                  </div>
                )}

                {/* Forms */}
                <div className="mt-8 transition-all duration-500 ease-out">
                  {mode === 'login' ? (
                    <form className="space-y-5" onSubmit={handleLoginSubmit(onLoginSubmit)} noValidate>
                      <AnimatedInput<LoginForm>
                        label="Email Address"
                        icon={<Mail className="h-5 w-5" />}
                        type="email"
                        placeholder="you@example.com"
                        error={loginErrors.email?.message}
                        register={registerLogin}
                        name="email"
                      />

                      <AnimatedInput<LoginForm>
                        label="Password"
                        icon={<Lock className="h-5 w-5" />}
                        type="password"
                        placeholder="••••••••"
                        error={loginErrors.password?.message}
                        register={registerLogin}
                        name="password"
                        showPasswordToggle
                      />

                      <button
                        type="submit"
                        disabled={isLoading}
                        className="group relative w-full flex items-center justify-center gap-2 py-3.5 px-6 
                          text-base font-semibold rounded-xl text-white 
                          bg-gradient-to-r from-indigo-600 to-indigo-700 
                          hover:from-indigo-700 hover:to-indigo-800
                          focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 
                          disabled:opacity-60 disabled:cursor-not-allowed
                          transition-all duration-300 ease-out
                          shadow-lg shadow-indigo-500/30 hover:shadow-xl hover:shadow-indigo-500/40
                          hover:scale-[1.02] active:scale-[0.98]
                          mt-6"
                      >
                        {isLoading ? (
                          <>
                            <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
                            <span>Signing in...</span>
                          </>
                        ) : (
                          <>
                            <LogIn className="h-5 w-5 transition-transform duration-300 group-hover:translate-x-0.5" aria-hidden="true" />
                            <span>Sign in</span>
                          </>
                        )}
                      </button>

                      <div className="text-center mt-4">
                        <Link
                          to="/forgot-password"
                          className="text-sm text-indigo-600 hover:text-indigo-500 font-medium"
                        >
                          Forgot password?
                        </Link>
                      </div>
                    </form>
                  ) : (
                    <form className="space-y-4" onSubmit={handleRegisterSubmit(onRegisterSubmit)} noValidate>
                      <AnimatedInput<RegisterForm>
                        label="Full Name (Optional)"
                        icon={<User className="h-5 w-5" />}
                        placeholder="John Doe"
                        error={registerErrors.fullName?.message}
                        register={registerRegister}
                        name="fullName"
                      />

                      <AnimatedInput<RegisterForm>
                        label="Organization Name (Optional)"
                        icon={<Building2 className="h-5 w-5" />}
                        placeholder="My School"
                        error={registerErrors.organizationName?.message}
                        register={registerRegister}
                        name="organizationName"
                      />

                      <AnimatedInput<RegisterForm>
                        label="Email Address"
                        icon={<Mail className="h-5 w-5" />}
                        type="email"
                        placeholder="you@example.com"
                        error={registerErrors.email?.message}
                        register={registerRegister}
                        name="email"
                      />

                      <AnimatedInput<RegisterForm>
                        label="Password"
                        icon={<Lock className="h-5 w-5" />}
                        type="password"
                        placeholder="••••••••"
                        error={registerErrors.password?.message}
                        register={registerRegister}
                        name="password"
                        showPasswordToggle
                      />

                      <AnimatedInput<RegisterForm>
                        label="Confirm Password"
                        icon={<Lock className="h-5 w-5" />}
                        type="password"
                        placeholder="••••••••"
                        error={registerErrors.confirmPassword?.message}
                        register={registerRegister}
                        name="confirmPassword"
                        showPasswordToggle
                      />

                      <button
                        type="submit"
                        disabled={isLoading}
                        className="group relative w-full flex items-center justify-center gap-2 py-3.5 px-6 
                          text-base font-semibold rounded-xl text-white 
                          bg-gradient-to-r from-indigo-600 to-indigo-700 
                          hover:from-indigo-700 hover:to-indigo-800
                          focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 
                          disabled:opacity-60 disabled:cursor-not-allowed
                          transition-all duration-300 ease-out
                          shadow-lg shadow-indigo-500/30 hover:shadow-xl hover:shadow-indigo-500/40
                          hover:scale-[1.02] active:scale-[0.98]
                          mt-4"
                      >
                        {isLoading ? (
                          <>
                            <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
                            <span>Creating account...</span>
                          </>
                        ) : (
                          <>
                            <ShieldCheck className="h-5 w-5 transition-transform duration-300 group-hover:scale-110" aria-hidden="true" />
                            <span>Create free account</span>
                          </>
                        )}
                      </button>
                    </form>
                  )}
                </div>

                {/* Mode Toggle */}
                <div className="mt-6 text-center">
                  <p className="text-sm text-gray-600">
                    {mode === 'login' ? (
                      <>
                        Don't have an account?{' '}
                        <button
                          type="button"
                          onClick={() => switchMode('register')}
                          className="font-semibold text-indigo-600 hover:text-indigo-500 transition-colors"
                        >
                          Create one
                        </button>
                      </>
                    ) : (
                      <>
                        Already have an account?{' '}
                        <button
                          type="button"
                          onClick={() => switchMode('login')}
                          className="font-semibold text-indigo-600 hover:text-indigo-500 transition-colors"
                        >
                          Sign in
                        </button>
                      </>
                    )}
                  </p>
                </div>
              </div>
            </div>

            {/* Features */}
            <div className="mt-8 grid grid-cols-3 gap-4 text-center">
              <div className="p-4 rounded-2xl bg-white/5 backdrop-blur-sm border border-white/10">
                <ShieldCheck className="h-6 w-6 text-indigo-400 mx-auto mb-2" />
                <p className="text-xs text-white/70">Secure</p>
              </div>
              <div className="p-4 rounded-2xl bg-white/5 backdrop-blur-sm border border-white/10">
                <Sparkles className="h-6 w-6 text-purple-400 mx-auto mb-2" />
                <p className="text-xs text-white/70">AI-Powered</p>
              </div>
              <div className="p-4 rounded-2xl bg-white/5 backdrop-blur-sm border border-white/10">
                <GraduationCap className="h-6 w-6 text-pink-400 mx-auto mb-2" />
                <p className="text-xs text-white/70">Educational</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}