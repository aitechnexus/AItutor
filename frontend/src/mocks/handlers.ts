import { http, HttpResponse } from 'msw';

const API_BASE = 'http://localhost:8000/api/v1';

// Mock data
const mockUser = {
  id: '123e4567-e89b-12d3-a456-426614174000',
  email: 'admin@momteach.com',
  full_name: 'Admin User',
  role: 'superadmin',
  tenant_id: '123e4567-e89b-12d3-a456-426614174001',
  is_active: true,
};

const mockTenant = {
  id: '123e4567-e89b-12d3-a456-426614174001',
  name: 'MomTeach Academy',
  domain: 'momteach.com',
  subscription_plan: 'professional',
  is_active: true,
  settings: {},
  stats: {
    total_users: 24,
    total_courses: 12,
    total_sessions: 156,
    active_users: 18,
  },
};

const mockCourses = [
  {
    id: '1',
    title: 'Introduction to Mathematics',
    description: 'Learn basic math concepts',
    subject: 'Mathematics',
    grade_level: '5th Grade',
    is_published: true,
    created_at: '2024-01-15T10:00:00Z',
    student_count: 24,
  },
  {
    id: '2',
    title: 'Science Fundamentals',
    description: 'Explore the world of science',
    subject: 'Science',
    grade_level: '6th Grade',
    is_published: true,
    created_at: '2024-01-20T10:00:00Z',
    student_count: 18,
  },
  {
    id: '3',
    title: 'English Literature',
    description: 'Dive into classic literature',
    subject: 'English',
    grade_level: '7th Grade',
    is_published: false,
    created_at: '2024-02-01T10:00:00Z',
    student_count: 0,
  },
];

const mockUsers = [
  {
    id: '1',
    email: 'teacher1@momteach.com',
    full_name: 'Sarah Johnson',
    role: 'teacher',
    is_active: true,
    created_at: '2024-01-10T10:00:00Z',
  },
  {
    id: '2',
    email: 'teacher2@momteach.com',
    full_name: 'Michael Chen',
    role: 'teacher',
    is_active: true,
    created_at: '2024-01-12T10:00:00Z',
  },
  {
    id: '3',
    email: 'admin@momteach.com',
    full_name: 'Admin User',
    role: 'admin',
    is_active: true,
    created_at: '2024-01-05T10:00:00Z',
  },
];

const mockAIUsage = {
  tenant_id: '123e4567-e89b-12d3-a456-426614174001',
  period: 'current_month',
  total_ai_calls: 1247,
  total_tokens_used: 456789,
  total_cost: 127.45,
  avatar_generations: 23,
  service_breakdown: {
    gemini: { calls: 856, cost: 85.60, tokens: 345678 },
    deepgram: { calls: 234, cost: 23.40, tokens: 67890 },
    cartesia: { calls: 134, cost: 13.40, tokens: 34567 },
    hedra: { calls: 23, cost: 5.05, tokens: 8654 },
  },
  budget_utilization: 63.7,
  rate_limit_hits: 3,
  trends: {
    calls: 'increasing' as const,
    tokens: 'increasing' as const,
    cost: 'stable' as const,
  },
};

const mockAIConfig = {
  tenant_id: '123e4567-e89b-12d3-a456-426614174001',
  gemini_model: 'gemini-2.0-flash',
  gemini_temperature: 0.7,
  gemini_max_tokens: 2048,
  deepgram_model: 'nova-2',
  cartesia_voice_id: 'default',
  hedra_character_id: 'default',
  max_ai_calls_per_hour: 100,
  max_tokens_per_month: 1000000,
  max_avatar_generations_per_day: 10,
  monthly_ai_budget: 200,
  fallback_enabled: true,
};

const mockServiceHealth = [
  {
    service: 'gemini',
    status: 'healthy' as const,
    response_time_ms: 234,
    last_checked: new Date().toISOString(),
  },
  {
    service: 'deepgram',
    status: 'healthy' as const,
    response_time_ms: 156,
    last_checked: new Date().toISOString(),
  },
  {
    service: 'cartesia',
    status: 'degraded' as const,
    response_time_ms: 567,
    last_checked: new Date().toISOString(),
  },
  {
    service: 'hedra',
    status: 'healthy' as const,
    response_time_ms: 345,
    last_checked: new Date().toISOString(),
  },
];

export const handlers = [
  // Auth endpoints
  http.post(`${API_BASE}/auth/login`, () => {
    return HttpResponse.json({
      access_token: 'mock-jwt-token',
      token_type: 'bearer',
      user: mockUser,
    });
  }),

  http.post(`${API_BASE}/auth/register/student`, async ({ request }) => {
    const body = (await request.json()) as Record<string, any>;
    console.log('[MSW] Student registration:', body);
    
    return HttpResponse.json({
      access_token: 'mock-jwt-token-student',
      token_type: 'bearer',
      user_id: '123e4567-e89b-12d3-a456-426614174999',
      role: 'student',
      tenant_id: '123e4567-e89b-12d3-a456-426614174001',
      subscription_plan: body.subscriptionPlan || 'basic',
      message: 'Student registration successful',
    });
  }),

  http.get(`${API_BASE}/auth/me`, () => {
    console.log('[MSW] Auth/me endpoint called');
    return HttpResponse.json({
      ...mockUser,
      user_id: mockUser.id,
      tenant_id: mockUser.tenant_id,
      subscription_plan: 'professional',
    });
  }),

  // Tenant endpoints
  http.get(`${API_BASE}/tenants/me`, () => {
    console.log('[MSW] Tenant endpoint called');
    return HttpResponse.json(mockTenant);
  }),

  http.get(`${API_BASE}/tenants/me/settings`, () => {
    return HttpResponse.json(mockTenant.settings);
  }),

  http.get(`${API_BASE}/tenants/me/settings`, () => {
    return HttpResponse.json(mockTenant.settings);
  }),

  http.put(`${API_BASE}/tenants/me`, async ({ request }) => {
    const body = (await request.json()) as Record<string, any>;
    return HttpResponse.json({ ...mockTenant, ...body });
  }),

  http.put(`${API_BASE}/tenants/me/settings`, async ({ request }) => {
    const body = (await request.json()) as Record<string, any>;
    return HttpResponse.json({ ...mockTenant.settings, ...body });
  }),

  // User endpoints
  http.get(`${API_BASE}/users`, () => {
    console.log('[MSW] Users list endpoint called');
    return HttpResponse.json(mockUsers);
  }),

  http.get(`${API_BASE}/users/me`, () => {
    console.log('[MSW] Current user endpoint called');
    return HttpResponse.json(mockUser);
  }),

  http.post(`${API_BASE}/users`, async ({ request }) => {
    const body = await request.json() as any;
    return HttpResponse.json({
      id: Math.random().toString(),
      ...body,
      is_active: true,
      created_at: new Date().toISOString(),
    });
  }),

  http.put(`${API_BASE}/users/:id`, async ({ request, params }) => {
    const body = (await request.json()) as Record<string, any>;
    const user = mockUsers.find(u => u.id === params.id);
    return HttpResponse.json({ ...user, ...body });
  }),

  http.delete(`${API_BASE}/users/:id`, () => {
    return HttpResponse.json({ message: 'User deleted successfully' });
  }),

  // Course endpoints
  http.get(`${API_BASE}/courses`, () => {
    return HttpResponse.json(mockCourses);
  }),

  http.get(`${API_BASE}/courses/:id`, ({ params }) => {
    const course = mockCourses.find(c => c.id === params.id);
    return HttpResponse.json(course || mockCourses[0]);
  }),

  http.post(`${API_BASE}/courses`, async ({ request }) => {
    const body = await request.json() as any;
    return HttpResponse.json({
      id: Math.random().toString(),
      ...body,
      is_published: false,
      created_at: new Date().toISOString(),
    });
  }),

  http.put(`${API_BASE}/courses/:id`, async ({ request, params }) => {
    const body = (await request.json()) as Record<string, any>;
    const course = mockCourses.find(c => c.id === params.id);
    return HttpResponse.json({ ...course, ...body });
  }),

  http.delete(`${API_BASE}/courses/:id`, () => {
    return HttpResponse.json({ message: 'Course deleted successfully' });
  }),

  // AI Usage endpoints
  http.get(`${API_BASE}/ai/usage-summary`, () => {
    return HttpResponse.json(mockAIUsage);
  }),

  http.get(`${API_BASE}/ai/config`, () => {
    return HttpResponse.json(mockAIConfig);
  }),

  http.put(`${API_BASE}/ai/config`, async ({ request }) => {
    const body = (await request.json()) as Record<string, any>;
    return HttpResponse.json({ ...mockAIConfig, ...body });
  }),

  http.get(`${API_BASE}/ai/health`, () => {
    return HttpResponse.json(mockServiceHealth);
  }),

  http.get(`${API_BASE}/ai/ab-tests`, () => {
    return HttpResponse.json([]);
  }),

  http.get(`${API_BASE}/ai/cost-alerts`, () => {
    return HttpResponse.json([]);
  }),

  // AWS Config endpoints
  http.get(`${API_BASE}/aws-config/credentials`, () => {
    return HttpResponse.json([
      {
        id: '1',
        tenant_id: mockTenant.id,
        description: 'Production AWS Account',
        region: 'us-east-1',
        is_active: true,
        created_at: '2024-01-01T10:00:00Z',
      },
    ]);
  }),

  http.post(`${API_BASE}/aws-config/credentials`, async ({ request }) => {
    const body = await request.json() as any;
    return HttpResponse.json({
      id: Math.random().toString(),
      tenant_id: mockTenant.id,
      ...body,
      is_active: true,
      created_at: new Date().toISOString(),
    });
  }),

  http.post(`${API_BASE}/aws-config/credentials/test`, () => {
    return HttpResponse.json({
      success: true,
      message: 'Credentials are valid',
    });
  }),

  // Audit log endpoint
  http.post(`${API_BASE}/audit-log`, () => {
    return HttpResponse.json({ success: true });
  }),

  // Billing endpoints
  http.get(`${API_BASE}/billing/subscription`, () => {
    return HttpResponse.json({
      plan: 'professional',
      status: 'active',
      current_period_end: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString(),
      cancel_at_period_end: false,
    });
  }),

  http.get(`${API_BASE}/billing/invoices`, () => {
    return HttpResponse.json([
      {
        id: 'inv_001',
        date: new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString(),
        amount: 99.00,
        status: 'paid',
        pdf_url: '#',
      },
      {
        id: 'inv_002',
        date: new Date(Date.now() - 60 * 24 * 60 * 60 * 1000).toISOString(),
        amount: 99.00,
        status: 'paid',
        pdf_url: '#',
      },
    ]);
  }),

  http.post(`${API_BASE}/billing/upgrade`, async ({ request }) => {
    const body = await request.json() as any;
    return HttpResponse.json({
      success: true,
      plan_id: body.plan_id,
    });
  }),

  http.post(`${API_BASE}/billing/portal`, () => {
    return HttpResponse.json({
      url: 'https://billing.stripe.com/session/test_session',
    });
  }),

  // Account settings endpoints
  http.put(`${API_BASE}/users/me/profile`, async ({ request }) => {
    const body = await request.json() as any;
    return HttpResponse.json({ ...mockUser, ...body });
  }),

  http.put(`${API_BASE}/users/me/password`, () => {
    return HttpResponse.json({ success: true });
  }),

  http.put(`${API_BASE}/users/me/preferences`, async ({ request }) => {
    const body = await request.json() as any;
    return HttpResponse.json(body);
  }),

  // Avatar endpoints
  http.get(`${API_BASE}/avatars`, () => {
    return HttpResponse.json([
      {
        id: '1',
        name: 'Dr. Smith - Science',
        description: 'Friendly science tutor with enthusiasm for physics and chemistry',
        character_id: 'char_123',
        voice_id: 'voice_456',
        photo_urls: [
          'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300&h=300&fit=crop',
          'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=300&h=300&fit=crop',
          'https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=300&h=300&fit=crop'
        ],
        voice_sample_urls: [
          'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3',
          'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-2.mp3'
        ],
        is_active: true,
        created_at: '2024-01-15T10:00:00Z',
        updated_at: '2024-01-15T10:00:00Z',
        // This would be an AI-generated video with photo + voice (Hedra/D-ID output)
        // In production: avatar speaking with lip-sync from voice samples
        preview_video_url: 'https://storage.googleapis.com/gtv-videos-bucket/sample/ForBiggerBlazes.mp4'
      },
      {
        id: '2',
        name: 'Ms. Johnson - Math',
        description: 'Patient math tutor specializing in algebra and geometry',
        character_id: 'char_789',
        voice_id: 'voice_012',
        photo_urls: [
          'https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=300&h=300&fit=crop',
          'https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=300&h=300&fit=crop',
          'https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=300&h=300&fit=crop'
        ],
        voice_sample_urls: [
          'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-3.mp3',
          'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-4.mp3'
        ],
        is_active: true,
        created_at: '2024-01-20T10:00:00Z',
        updated_at: '2024-01-20T10:00:00Z',
        // This would be an AI-generated video with photo + voice (Hedra/D-ID output)
        // In production: avatar speaking with lip-sync from voice samples
        preview_video_url: 'https://storage.googleapis.com/gtv-videos-bucket/sample/ForBiggerEscapes.mp4'
      }
    ]);
  }),

  http.post(`${API_BASE}/avatars`, async ({ request }) => {
    const body = await request.json() as any;
    return HttpResponse.json({
      id: Math.random().toString(),
      ...body,
      is_active: false,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    });
  }),

  http.put(`${API_BASE}/avatars/:id`, async ({ request, params }) => {
    const body = await request.json() as any;
    return HttpResponse.json({
      id: params.id,
      ...body,
      updated_at: new Date().toISOString()
    });
  }),

  http.delete(`${API_BASE}/avatars/:id`, () => {
    return HttpResponse.json({ message: 'Avatar deleted successfully' });
  }),

  // BYOB Upload endpoints
  http.post(`${API_BASE}/courses/upload`, async ({ request }) => {
    const formData = await request.formData();
    const file = formData.get('file') as File;
    
    return HttpResponse.json({
      upload_id: `upload_${Date.now()}`,
      file_name: file?.name || 'unknown',
      file_size: file?.size || 0,
      status: 'uploaded',
      estimated_processing_time_seconds: 180
    });
  }),

  http.get(`${API_BASE}/courses/upload/:id/status`, ({ params }) => {
    return HttpResponse.json({
      upload_id: params.id,
      status: 'processing',
      progress_percentage: 65,
      current_step: 'Generating exercises',
      estimated_completion_seconds: 45
    });
  }),

  http.post(`${API_BASE}/courses/upload/:id/process`, async ({ request, params }) => {
    const body = await request.json() as any;
    
    return HttpResponse.json({
      course_id: `course_${Date.now()}`,
      status: 'processing',
      estimated_cost_credits: 50,
      estimated_time_minutes: 5
    });
  }),

  // Student Management endpoints
  http.get(`${API_BASE}/admin/students`, ({ request }) => {
    const url = new URL(request.url);
    const search = url.searchParams.get('search') || '';
    
    const mockStudents = [
      {
        id: '1',
        email: 'john.doe@school.com',
        full_name: 'John Doe',
        tenant_id: mockTenant.id,
        tenant_name: mockTenant.name,
        is_active: true,
        created_at: '2024-01-15T10:00:00Z',
        last_login: '2024-02-10T14:30:00Z'
      },
      {
        id: '2',
        email: 'jane.smith@school.com',
        full_name: 'Jane Smith',
        tenant_id: mockTenant.id,
        tenant_name: mockTenant.name,
        is_active: true,
        created_at: '2024-01-20T10:00:00Z',
        last_login: '2024-02-11T09:15:00Z'
      },
      {
        id: '3',
        email: 'bob.johnson@school.com',
        full_name: 'Bob Johnson',
        tenant_id: mockTenant.id,
        tenant_name: mockTenant.name,
        is_active: false,
        created_at: '2024-02-01T10:00:00Z',
        last_login: null
      }
    ];
    
    const filtered = search 
      ? mockStudents.filter(s => 
          s.full_name.toLowerCase().includes(search.toLowerCase()) ||
          s.email.toLowerCase().includes(search.toLowerCase())
        )
      : mockStudents;
    
    return HttpResponse.json({
      students: filtered,
      pagination: {
        page: 1,
        limit: 50,
        total: filtered.length,
        pages: 1
      }
    });
  }),

  http.post(`${API_BASE}/admin/students`, async ({ request }) => {
    const body = await request.json() as any;
    
    return HttpResponse.json({
      message: 'Student created successfully',
      student_id: `student_${Date.now()}`
    });
  }),

  http.put(`${API_BASE}/admin/students/:id`, async ({ request, params }) => {
    const body = await request.json() as any;
    
    return HttpResponse.json({
      message: 'Student updated successfully'
    });
  }),

  http.delete(`${API_BASE}/admin/students/:id`, () => {
    return HttpResponse.json({
      message: 'Student deleted successfully'
    });
  }),

  http.post(`${API_BASE}/admin/students/:id/reset-password`, async ({ request }) => {
    const body = await request.json() as any;
    
    return HttpResponse.json({
      message: 'Password reset successfully'
    });
  }),

  http.get(`${API_BASE}/admin/students/:id/progress`, ({ params }) => {
    return HttpResponse.json({
      student_id: params.id,
      student_name: 'John Doe',
      courses: [
        {
          course_id: '1',
          course_title: 'Introduction to Mathematics',
          chapters: [
            {
              chapter_id: 'ch1',
              chapter_title: 'Chapter 1: Introduction to Fractions',
              completed: true,
              score: 95.5,
              completed_at: '2024-02-05T10:00:00Z'
            },
            {
              chapter_id: 'ch2',
              chapter_title: 'Chapter 2: Adding and Subtracting Fractions',
              completed: true,
              score: 88.0,
              completed_at: '2024-02-08T10:00:00Z'
            }
          ]
        }
      ]
    });
  }),

  http.post(`${API_BASE}/admin/students/:studentId/unlock-chapter/:chapterId`, () => {
    return HttpResponse.json({
      message: 'Chapter unlocked successfully'
    });
  }),

  http.post(`${API_BASE}/admin/students/:studentId/reset-progress/:courseId`, () => {
    return HttpResponse.json({
      message: 'Progress reset successfully'
    });
  }),

  http.post(`${API_BASE}/admin/students/bulk-import`, async ({ request }) => {
    const formData = await request.formData();
    
    return HttpResponse.json({
      success: 10,
      failed: 2,
      errors: [
        'Email already exists: duplicate@school.com',
        'Missing required fields for invalid@school.com'
      ]
    });
  }),

  http.post(`${API_BASE}/admin/students/bulk-activate`, async ({ request }) => {
    const body = await request.json() as any;
    
    return HttpResponse.json({
      message: `${body.student_ids.length} students ${body.is_active ? 'activated' : 'deactivated'}`,
      count: body.student_ids.length
    });
  }),

  http.post(`${API_BASE}/admin/students/bulk-assign-course`, async ({ request }) => {
    const body = await request.json() as any;
    
    return HttpResponse.json({
      message: `Course assigned to ${body.student_ids.length} students`,
      count: body.student_ids.length
    });
  }),

  // Library Management endpoints
  http.get(`${API_BASE}/library/config`, () => {
    return HttpResponse.json({
      curriculum: [
        {
          name: 'Common Core',
          source_type: 'hybrid',
          is_default: true,
          grade_levels: [
            {
              name: '5th Grade',
              source_type: 'byob_only',
              subjects: [
                {
                  name: 'Mathematics',
                  source_type: 'ai_only'
                },
                {
                  name: 'Science',
                  source_type: 'hybrid'
                }
              ]
            },
            {
              name: '6th Grade',
              source_type: 'ai_only',
              subjects: [
                {
                  name: 'Mathematics',
                  source_type: 'ai_only'
                }
              ]
            }
          ]
        }
      ]
    });
  }),

  http.put(`${API_BASE}/library/config`, async ({ request }) => {
    const body = await request.json() as any;
    
    return HttpResponse.json({
      config_id: `config_${Date.now()}`,
      updated: true
    });
  }),

  http.get(`${API_BASE}/library/analytics`, () => {
    return HttpResponse.json({
      total_courses: 150,
      ai_generated: 90,
      byob_uploaded: 45,
      hybrid: 15,
      most_popular_subjects: [
        { subject: 'Mathematics', count: 45 },
        { subject: 'Science', count: 38 }
      ],
      upload_frequency: {
        daily: 3.2,
        weekly: 22.4,
        monthly: 89.6
      }
    });
  }),
];
