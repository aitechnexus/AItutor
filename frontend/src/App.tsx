import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useAuthStore } from './stores/authStore';
import ToastContainer from './components/Toast';
import { useTokenRefresh } from './hooks/useTokenRefresh';
import { useRoleChangeDetection } from './hooks/useRoleChangeDetection';

// Auth & Core Pages
import LoginPage from './pages/LoginPage';
import ForgotPasswordPage from './pages/ForgotPasswordPage';
import ResetPasswordPage from './pages/ResetPasswordPage';
import StudentRegistrationPage from './pages/StudentRegistrationPage';

// Dashboard & Admin Pages
import DashboardPage from './pages/DashboardPage';
import TenantManagementPage from './pages/TenantManagementPage';
import UserManagementPage from './pages/UserManagementPage';
import SuperAdminPage from './pages/SuperAdminPage';
import AIUsageDashboardPage from './pages/AIUsageDashboardPage';
import AdminStudentManagementPage from './pages/AdminStudentManagementPage';

// Course & Tutorial Pages
import CourseCreationPage from './pages/CourseCreationPage';
import CoursesPage from './pages/CoursesPage';
import TutorialPage from './pages/TutorialPage';
import InteractiveTutoringPage from './pages/InteractiveTutoringPage';
import TutoringSessionsPage from './pages/TutoringSessionsPage';
import AvatarStudioPage from './pages/AvatarStudioPage';

// Account & Settings Pages
import AccountSettingsPage from './pages/AccountSettingsPage';
import BillingPage from './pages/BillingPage';

// Public Pages
import HelpCenterPage from './pages/HelpCenterPage';
import ContactPage from './pages/ContactPage';
import TermsOfServicePage from './pages/TermsOfServicePage';
import PrivacyPolicyPage from './pages/PrivacyPolicyPage';
import LandingPage from './pages/LandingPage';

// Layout
import Layout from './components/Layout';

const queryClient = new QueryClient();

// 404 Page component
function NotFoundPage() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="text-center">
        <h1 className="text-6xl font-bold text-gray-900">404</h1>
        <p className="mt-4 text-xl text-gray-400">Page not found</p>
        <a href="/dashboard" className="mt-6 inline-block text-indigo-400 hover:text-indigo-300">
          Go to Dashboard
        </a>
      </div>
    </div>
  );
}

// Protected Route wrapper
function ProtectedRoute({ children, allowedRoles }: { children: React.ReactNode; allowedRoles?: string[] }) {
  const { isAuthenticated, user } = useAuthStore();

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && user && !allowedRoles.includes(user.role)) {
    return <Navigate to="/dashboard" replace />;
  }

  return <>{children}</>;
}

function App() {
  const { isAuthenticated } = useAuthStore();
  
  // Enable automatic token refresh and role change detection
  useTokenRefresh();
  useRoleChangeDetection();

  return (
    <QueryClientProvider client={queryClient}>
      <Router>
        <ToastContainer />
        <div className="min-h-screen bg-gray-50">
          <Routes>
            {/* Public Pages (No Auth Required) */}
            <Route path="/terms" element={<TermsOfServicePage />} />
            <Route path="/privacy" element={<PrivacyPolicyPage />} />
            <Route path="/help" element={<HelpCenterPage />} />
            <Route path="/contact" element={<ContactPage />} />

            {/* Auth Pages */}
            <Route
              path="/login"
              element={
                isAuthenticated ? <Navigate to="/dashboard" replace /> : <LoginPage />
              }
            />
            <Route
              path="/register/student"
              element={
                isAuthenticated ? <Navigate to="/dashboard" replace /> : <StudentRegistrationPage />
              }
            />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password" element={<ResetPasswordPage />} />

            {/* Redirect root to dashboard or login */}
            <Route
              path="/"
              element={
                isAuthenticated ? <Navigate to="/dashboard" replace /> : <LandingPage />
              }
            />

            {/* Protected Routes (Inside Layout) */}
            <Route element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }>
              <Route path="/dashboard" element={<DashboardPage />} />

              <Route path="/avatars" element={<AvatarStudioPage />} />
              
              <Route path="/sessions" element={<TutoringSessionsPage />} />
              <Route path="/tutorial" element={<TutorialPage />} />
              <Route path="/tutoring" element={<InteractiveTutoringPage />} />

              <Route path="/courses" element={
                <ProtectedRoute allowedRoles={['admin', 'superadmin']}>
                  <CoursesPage />
                </ProtectedRoute>
              } />
              <Route path="/courses/new" element={
                <ProtectedRoute allowedRoles={['admin', 'superadmin']}>
                  <CourseCreationPage />
                </ProtectedRoute>
              } />

              <Route path="/settings" element={<AccountSettingsPage />} />

              <Route path="/billing" element={
                <ProtectedRoute allowedRoles={['admin', 'superadmin']}>
                  <BillingPage />
                </ProtectedRoute>
              } />

              <Route path="/tenant" element={
                <ProtectedRoute allowedRoles={['admin', 'superadmin']}>
                  <TenantManagementPage />
                </ProtectedRoute>
              } />

              <Route path="/users" element={
                <ProtectedRoute allowedRoles={['admin', 'superadmin']}>
                  <UserManagementPage />
                </ProtectedRoute>
              } />

              <Route path="/students" element={
                <ProtectedRoute allowedRoles={['admin', 'superadmin']}>
                  <AdminStudentManagementPage />
                </ProtectedRoute>
              } />

              <Route path="/super-admin" element={
                <ProtectedRoute allowedRoles={['admin', 'superadmin']}>
                  <SuperAdminPage />
                </ProtectedRoute>
              } />

              <Route path="/ai-usage" element={
                <ProtectedRoute allowedRoles={['admin', 'superadmin']}>
                  <AIUsageDashboardPage />
                </ProtectedRoute>
              } />
            </Route>

            {/* Catch-all */}
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </div>
      </Router>
    </QueryClientProvider>
  );
}

export default App;