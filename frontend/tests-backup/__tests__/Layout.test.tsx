import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import Layout from '../Layout';
import { useAuthStore } from '../../stores/authStore';

// Mock the API
vi.mock('../../services/api', () => ({
  tenantApi: {
    getCurrentTenant: vi.fn().mockResolvedValue({
      id: 'tenant-1',
      name: 'Test Tenant',
      domain: 'test.com',
    }),
  },
}));

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: false,
    },
  },
});

function renderLayout() {
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>
        <Layout />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe('Layout - Role-based Navigation', () => {
  beforeEach(() => {
    useAuthStore.getState().logout();
  });

  it('shows only basic nav items for user role', async () => {
    useAuthStore.getState().login('fake-token', {
      id: '1',
      email: 'user@test.com',
      role: 'user',
      tenant_id: 'tenant-1',
    });

    renderLayout();

    // Should show basic navigation
    expect(screen.getByText('Dashboard')).toBeInTheDocument();
    expect(screen.getByText('Settings')).toBeInTheDocument();
    expect(screen.getByText('Help')).toBeInTheDocument();

    // Should NOT show admin navigation
    expect(screen.queryByText('AI Usage')).not.toBeInTheDocument();
    expect(screen.queryByText('Users')).not.toBeInTheDocument();
    expect(screen.queryByText('Account')).not.toBeInTheDocument();
    expect(screen.queryByText('Billing')).not.toBeInTheDocument();
    expect(screen.queryByText('Super Admin')).not.toBeInTheDocument();
  });

  it('shows admin nav items for admin role', async () => {
    useAuthStore.getState().login('fake-token', {
      id: '1',
      email: 'admin@test.com',
      role: 'admin',
      tenant_id: 'tenant-1',
    });

    renderLayout();

    // Should show basic navigation
    expect(screen.getByText('Dashboard')).toBeInTheDocument();
    expect(screen.getByText('Settings')).toBeInTheDocument();

    // Should show admin navigation
    expect(screen.getByText('AI Usage')).toBeInTheDocument();
    expect(screen.getByText('Users')).toBeInTheDocument();
    expect(screen.getByText('Account')).toBeInTheDocument();
    expect(screen.getByText('Billing')).toBeInTheDocument();

    // Should NOT show superadmin navigation
    expect(screen.queryByText('Super Admin')).not.toBeInTheDocument();
  });

  it('shows all nav items for superadmin role', async () => {
    useAuthStore.getState().login('fake-token', {
      id: '1',
      email: 'superadmin@test.com',
      role: 'superadmin',
      tenant_id: 'tenant-1',
    });

    renderLayout();

    // Should show basic navigation
    expect(screen.getByText('Dashboard')).toBeInTheDocument();
    expect(screen.getByText('Settings')).toBeInTheDocument();

    // Should show admin navigation
    expect(screen.getByText('AI Usage')).toBeInTheDocument();
    expect(screen.getByText('Users')).toBeInTheDocument();
    expect(screen.getByText('Account')).toBeInTheDocument();
    expect(screen.getByText('Billing')).toBeInTheDocument();

    // Should show superadmin navigation
    expect(screen.getByText('Super Admin')).toBeInTheDocument();
  });

  it('displays user email and role', async () => {
    useAuthStore.getState().login('fake-token', {
      id: '1',
      email: 'test@example.com',
      full_name: 'Test User',
      role: 'admin',
      tenant_id: 'tenant-1',
    });

    renderLayout();

    expect(screen.getByText('Test User')).toBeInTheDocument();
    expect(screen.getByText('Admin')).toBeInTheDocument();
  });

  it('displays role badge for each role', async () => {
    const roles = [
      { role: 'user', expected: 'User' },
      { role: 'teacher', expected: 'Teacher' },
      { role: 'admin', expected: 'Admin' },
      { role: 'superadmin', expected: 'Superadmin' },
    ];

    for (const { role, expected } of roles) {
      useAuthStore.getState().logout();
      useAuthStore.getState().login('fake-token', {
        id: '1',
        email: 'test@example.com',
        role,
        tenant_id: 'tenant-1',
      });

      const { unmount } = renderLayout();

      // Check if role is displayed (case-insensitive)
      const roleText = screen.getByText(expected, { exact: false });
      expect(roleText).toBeInTheDocument();

      unmount();
    }
  });
});
