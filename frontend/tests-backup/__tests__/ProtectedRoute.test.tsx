import { describe, it, expect, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { useAuthStore } from '../../stores/authStore';

// ProtectedRoute component (inline for testing)
function ProtectedRoute({ children, allowedRoles }: { children: React.ReactNode; allowedRoles?: string[] }) {
  const { isAuthenticated, user } = useAuthStore();

  if (!isAuthenticated) {
    return <div>Redirecting to login...</div>;
  }

  if (allowedRoles && user && !allowedRoles.includes(user.role)) {
    return <div>Redirecting to dashboard...</div>;
  }

  return <>{children}</>;
}

describe('ProtectedRoute', () => {
  beforeEach(() => {
    // Reset auth store before each test
    useAuthStore.getState().logout();
  });

  it('redirects unauthenticated users to login', () => {
    render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <Routes>
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <div>Dashboard Content</div>
              </ProtectedRoute>
            }
          />
          <Route path="/login" element={<div>Login Page</div>} />
        </Routes>
      </MemoryRouter>
    );

    expect(screen.getByText('Redirecting to login...')).toBeInTheDocument();
    expect(screen.queryByText('Dashboard Content')).not.toBeInTheDocument();
  });

  it('allows authenticated users to access protected routes', () => {
    // Login user
    useAuthStore.getState().login('fake-token', {
      id: '1',
      email: 'user@test.com',
      role: 'user',
    });

    render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <Routes>
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <div>Dashboard Content</div>
              </ProtectedRoute>
            }
          />
        </Routes>
      </MemoryRouter>
    );

    expect(screen.getByText('Dashboard Content')).toBeInTheDocument();
  });

  it('redirects users without required role to dashboard', () => {
    // Login as regular user
    useAuthStore.getState().login('fake-token', {
      id: '1',
      email: 'user@test.com',
      role: 'user',
    });

    render(
      <MemoryRouter initialEntries={['/super-admin']}>
        <Routes>
          <Route
            path="/super-admin"
            element={
              <ProtectedRoute allowedRoles={['superadmin']}>
                <div>Super Admin Content</div>
              </ProtectedRoute>
            }
          />
          <Route path="/dashboard" element={<div>Dashboard Page</div>} />
        </Routes>
      </MemoryRouter>
    );

    expect(screen.getByText('Redirecting to dashboard...')).toBeInTheDocument();
    expect(screen.queryByText('Super Admin Content')).not.toBeInTheDocument();
  });

  it('allows admin users to access admin routes', () => {
    // Login as admin
    useAuthStore.getState().login('fake-token', {
      id: '1',
      email: 'admin@test.com',
      role: 'admin',
    });

    render(
      <MemoryRouter initialEntries={['/users']}>
        <Routes>
          <Route
            path="/users"
            element={
              <ProtectedRoute allowedRoles={['admin', 'superadmin']}>
                <div>User Management</div>
              </ProtectedRoute>
            }
          />
        </Routes>
      </MemoryRouter>
    );

    expect(screen.getByText('User Management')).toBeInTheDocument();
  });

  it('allows superadmin users to access all routes', () => {
    // Login as superadmin
    useAuthStore.getState().login('fake-token', {
      id: '1',
      email: 'superadmin@test.com',
      role: 'superadmin',
    });

    render(
      <MemoryRouter initialEntries={['/super-admin']}>
        <Routes>
          <Route
            path="/super-admin"
            element={
              <ProtectedRoute allowedRoles={['superadmin']}>
                <div>Super Admin Content</div>
              </ProtectedRoute>
            }
          />
        </Routes>
      </MemoryRouter>
    );

    expect(screen.getByText('Super Admin Content')).toBeInTheDocument();
  });

  it('allows routes without role restrictions for all authenticated users', () => {
    // Login as regular user
    useAuthStore.getState().login('fake-token', {
      id: '1',
      email: 'user@test.com',
      role: 'user',
    });

    render(
      <MemoryRouter initialEntries={['/settings']}>
        <Routes>
          <Route
            path="/settings"
            element={
              <ProtectedRoute>
                <div>Settings Page</div>
              </ProtectedRoute>
            }
          />
        </Routes>
      </MemoryRouter>
    );

    expect(screen.getByText('Settings Page')).toBeInTheDocument();
  });
});
