# MomTeach AI Platform - Requirements
## Production-Ready Multi-Tenant Educational Platform

**Version**: 2.0  
**Status**: Active Development  
**Architecture**: MCP Control Plane + ABAC + KMS + Databricks + Stripe

---

## 1. Executive Summary

MomTeach AI Platform is an enterprise-grade, multi-tenant SaaS platform that combines AI-powered course generation with real-time interactive tutoring through photorealistic avatars. The platform is designed for K-12 schools, universities, and training organizations with strict compliance requirements (GDPR, COPPA, FERPA).

### Key Differentiators
- **MCP-First Architecture**: All AI workflows controlled through Model Context Protocol
- **Complete Tenant Isolation**: ABAC + KMS + RLS at every layer
- **Subscription-Based**: Stripe integration with usage-based metering
- **GDPR-Ready**: Data export, deletion, and audit trails built-in
- **Real-Time Tutoring**: LiveKit-powered sessions with AI avatars

---

## 2. User Personas

### 2.1 School Administrator (Tenant Admin)
**Goals**:
- Manage organization subscription and billing
- Invite and manage teachers/staff
- Monitor usage and costs
- Ensure compliance with educational regulations
- Review and approve content

**Pain Points**:
- Complex pricing models
- Lack of visibility into AI costs
- Compliance concerns with student data
- Need for content moderation

### 2.2 Teacher (Content Creator)
**Goals**:
- Create engaging course content quickly
- Customize AI tutors for different subjects
- Monitor student progress
- Ensure age-appropriate content

**Pain Points**:
- Time-consuming content creation
- Limited technical skills
- Need for curriculum alignment
- Difficulty personalizing at scale

### 2.3 Student (End User)
**Goals**:
- Learn at own pace
- Get instant help from AI tutor
- Engage with interactive content
- Track progress

**Pain Points**:
- Intimidated by traditional tutoring
- Need for 24/7 availability
- Prefer visual/interactive learning
- Language barriers

### 2.4 Platform Superadmin
**Goals**:
- Monitor system health
- Manage tenant lifecycle
- Investigate issues
- Ensure security and compliance

**Pain Points**:
- Need emergency access without breaking isolation
- Audit trail requirements
- Balancing access with security

---

## 3. Functional Requirements

### 3.1 Authentication & Authorization

**FR-3.1.1**: Multi-tenant authentication with JWT
- Users must authenticate with email/password
- JWT tokens must include tenant_id, user_id, and role
- Session tags must propagate to AWS STS for ABAC
- Support SSO (SAML 2.0, OAuth 2.0) for enterprise tenants

**FR-3.1.2**: Role-based access control
- Roles: Student, Teacher, Tenant Admin, Superadmin
- Permissions enforced at API and UI level
- Role changes require admin approval and audit logging

**FR-3.1.3**: Break-glass superadmin access
- Time-limited sessions (15, 30, 60 minutes)
- Require reason + ticket ID for access
- Default to read-only mode
- All actions logged to immutable audit trail

### 3.2 Tenant Management

**FR-3.2.1**: Tenant lifecycle
- States: pending_payment, active, suspended, cancelled
- Automatic provisioning after payment
- Graceful suspension (read-only access)
- Complete deletion with GDPR compliance

**FR-3.2.2**: Tenant isolation
- All database queries filtered by tenant_id
- S3 paths prefixed with tenant_id
- LiveKit rooms scoped to tenant
- No cross-tenant data access possible

**FR-3.2.3**: Tenant configuration
- Custom branding (logo, colors)
- Compliance mode toggles (COPPA, FERPA, GDPR)
- Data retention policies
- Content moderation settings

### 3.3 Subscription & Billing (Stripe)

**FR-3.3.1**: Plan tiers
- Starter: $29/mo (5 avatars, 100 credits, 10 GB)
- Professional: $99/mo (20 avatars, 500 credits, 100 GB)
- Enterprise: $299/mo (100 avatars, 2000 credits, 1 TB)
- Custom: Contact sales (unlimited)

**FR-3.3.2**: Usage-based metering
- Track: avatar generations, course credits, storage, tutoring minutes
- Record in append-only usage_ledger
- Sync to Stripe for invoicing
- Show real-time usage in dashboard

**FR-3.3.3**: Entitlement enforcement
- Check quota before expensive operations
- Disable actions when quota exceeded
- Show upgrade prompts inline
- Soft caps (block) vs hard caps (overage billing)

**FR-3.3.4**: Billing transparency
- Real-time usage dashboard
- Forecast overage costs
- Downloadable usage CSV (tenant-scoped)
- Stripe-hosted invoice downloads

### 3.4 Course Management (Super Admin)

**FR-3.4.1**: Course management access control
- Course creation moved to Super Admin section
- "Manage Courses" button in Super Admin dashboard
- Links to `/courses` page (admin/superadmin only)
- Information panel explaining course features
- Route protection enforced at API and UI level

**FR-3.4.2**: Hierarchical course structure
- Organize courses by Grade Level → Subject → Chapters
- Collapsible folder navigation with open/closed icons
- Visual hierarchy with indentation and icons
- Course metadata: title, description, subject, grade level
- Chapter metadata: title, description, duration, order

**FR-3.4.3**: Sequential chapter unlocking
- First chapter always unlocked by default
- Subsequent chapters locked until previous completed
- Visual indicators: ✅ completed (green), ▶️ unlocked (blue), 🔒 locked (gray)
- Progress tracking: "X/Y chapters completed"
- Completion status persisted per student

### 3.5 Course Creation Methods

**FR-3.5.1**: AI-powered course creation (MCP)
- Generate: Create new content from outline
- Enhance: Improve existing content
- Translate: Multi-language support
- Check PII: Scan for personal information
- Show estimated credit cost before generating
- Auto-generate: Tutorial, Exercises, Activities, Quiz per chapter

**FR-3.5.2**: BYOB (Bring Your Own Book) manual upload
- Upload existing course materials (PDF, DOCX, PPT, TXT)
- Supported formats: PDF (max 50MB), DOCX (max 25MB), PPT (max 50MB), TXT (max 10MB)
- Drag-and-drop or file browser upload
- Upload progress indicator with percentage
- Preview uploaded content before processing

**FR-3.5.3**: AI content fine-tuning for BYOB (MCP)
- Automatic content extraction from uploaded files
- OCR for scanned PDFs and images
- AI-powered content structuring:
  - Extract chapters and sections
  - Identify key concepts and learning objectives
  - Generate chapter summaries
- Auto-generate supplementary materials:
  - Tutorial scripts for AI tutor videos
  - Practice exercises (5-10 per chapter)
  - Gamified activities (mini-games, challenges)
  - Quiz questions (10-15 per chapter)
- Content quality scoring and recommendations
- Curriculum alignment suggestions

**FR-3.5.4**: Library management (Super Admin)
- Toggle between AI-generated and BYOB libraries
- Granular control at multiple levels:
  - Curriculum level (e.g., "Common Core", "IB", "State Standards")
  - Grade level (e.g., "5th Grade", "6th Grade")
  - Subject level (e.g., "Mathematics", "Science")
  - Chapter level (individual chapter override)
- Library source indicators:
  - 🤖 AI-generated content
  - 📚 BYOB uploaded content
  - 🔀 Hybrid (AI + BYOB)
- Bulk operations: Enable/disable libraries by curriculum
- Library usage analytics and reporting

**FR-3.5.5**: Course creation workflow
- Create from templates or blank
- Rich text editor with media support
- Drag-drop lesson reordering
- Auto-save every 30 seconds
- Version history with diff view

**FR-3.5.6**: Compliance scanning
- Automatic PII detection
- Age-appropriateness check
- Curriculum alignment validation
- Real-time compliance indicators

**FR-3.5.7**: Approval workflow
- Submit for admin review
- One-click approve/reject
- Comment on rejections
- Audit all approval decisions

**FR-3.5.8**: Gamified chapter content
- Each chapter contains 4 content types:
  1. Tutorial: AI tutor video session with interactive Q&A (15-30 min)
  2. Exercises: 5-10 practice problems with hints and feedback
  3. Gamified Activities: Mini-games, challenges, badges, leaderboards
  4. Quiz: 10-15 questions, must pass (70%) to unlock next chapter
- Points system: 50-500 points per activity
- Badges: First Steps, Quick Learner, Perfect Score, etc.
- Leaderboards: daily, weekly, monthly rankings
- Chapter completion flow: Tutorial → Exercises → Activity → Quiz → Unlock Next

### 3.5 Avatar Studio

**FR-3.5.1**: Avatar management
- Create up to plan limit
- Upload custom photos (max 10 per avatar)
- Upload custom voices (max 5 per avatar)
- Active photo/voice selectors
- Preview with sample text

**FR-3.5.2**: Tutorial video generation (MCP)
- Generate from script (max 500 words)
- Estimated time: 30-60 seconds
- Cost: 5 credits per video
- Download/share generated videos
- Status tracking: Generating, Generated, Failed

**FR-3.5.3**: Quota enforcement
- Disable [+ Create] when at limit
- Show "X of Y used" for all quotas
- Upgrade prompts when quota exceeded
- Bulk delete with confirmation

### 3.6 Live Tutoring (LiveKit)

**FR-3.6.1**: Chapter-based tutoring sessions
- Start tutoring from specific course chapters
- Show only unlocked chapters for students
- Chapter unlocking controlled exclusively by admins through Student Management page
- Navigate to tutorial page with course and chapter context
- Chapter progress tracked and persisted

**FR-3.6.2**: Admin-controlled chapter unlocking
- Chapter unlocking managed through Admin Student Management page
- Admins can unlock specific chapters for individual students or groups
- Students see only chapters unlocked by admins
- No student-facing override controls
- All unlock actions logged for audit trail

**FR-3.6.3**: Session management
- Create tenant-isolated rooms
- Room naming: `t_{tenantId}__tutor__{sessionId}`
- Token-based access control
- Recording with tenant-scoped storage

**FR-3.6.4**: Real-time features
- Avatar video feed (primary)
- Student video (picture-in-picture)
- Screen sharing
- Live chat and transcript
- Speech-to-text and text-to-speech

**FR-3.6.5**: AI tutor integration (MCP)
- Switch avatar mid-session
- Switch voice mid-session
- Generate tutor responses from student questions
- Stream responses in real-time

**FR-3.6.6**: Safety and moderation
- Content moderation (profanity filter)
- Session recording for review
- Emergency end session button
- Audit all session actions

### 3.7 Analytics & Reporting

**FR-3.7.1**: Usage analytics
- Dashboard with key metrics
- Usage trends over time
- Cost breakdown by feature
- Forecast overage

**FR-3.7.2**: Content analytics
- Course completion rates
- Student engagement metrics
- Avatar usage statistics
- Popular content identification

**FR-3.7.3**: Compliance reporting
- Audit log exports
- Data access reports
- Retention policy compliance
- GDPR request tracking

### 3.7 Student Management

**FR-3.7.1**: Student self-registration with subscription
- Multi-step registration flow (4 steps):
  - Step 1: Basic information (name, email, password)
  - Step 2: Academic information (class/grade, curriculum, subjects)
  - Step 3: Learning mode selection (BYOD vs Curriculum-based)
  - Step 4: Subscription plan selection
- Supported curriculums: CBSE, ICSE, Cambridge, IB, State Board
- Class/grade selection: 1st through 12th grade
- Subject selection: Multiple subjects per student
- Learning modes:
  - Curriculum-based: Pre-designed courses aligned with board exams
  - BYOD (Bring Your Own Documents): Upload custom study materials
- Subscription plans with different features and pricing
- Email verification required before account activation
- JWT tokens include tenant_id, subscription_plan, learning_mode

**FR-3.7.2**: Student authentication
- Students login with email + password
- JWT tokens include tenant_id for isolation
- Students can only access their tenant's content
- Session management with token refresh
- Password reset via email

**FR-3.7.3**: Admin student management
- Admins can list all students in their tenant
- Admins can create/update/delete students
- Admins can reset student passwords
- Admins can activate/deactivate student accounts
- All admin actions logged to audit trail

**FR-3.7.4**: Superadmin student management
- Superadmins can view students across all tenants
- Superadmins can create students in any tenant
- Superadmins can manage students in any tenant
- Superadmins can view cross-tenant analytics
- Tenant filter required for bulk operations

**FR-3.7.5**: Student progress management
- Admins can view individual student progress
- Admins can unlock chapters for students (override)
- Admins can reset student progress for courses
- Progress data isolated by tenant_id
- All progress changes logged to audit trail

**FR-3.7.6**: Bulk student operations
- CSV import for bulk student creation
- Bulk activate/deactivate students
- Bulk assign courses to students
- Bulk operations respect tenant boundaries
- Import results show success/failure counts

**FR-3.7.7**: Student analytics
- View student engagement metrics per tenant
- Track course completion rates
- Monitor tutoring session participation
- Identify at-risk students
- Export student reports (tenant-scoped)

### 3.8 Tenant Administration

**FR-3.8.1**: Tenant-level controls (Superadmin)
- List all tenants with student counts
- Suspend/reactivate tenants
- View tenant-level analytics
- Manage tenant subscriptions
- Emergency tenant access

**FR-3.8.2**: Tenant suspension
- Suspend tenant (all users lose access)
- Require suspension reason
- Send notification emails to tenant admins
- Graceful suspension (read-only mode optional)
- Audit log suspension actions

**FR-3.8.3**: Tenant analytics
- Student count per tenant
- Course count per tenant
- Usage metrics per tenant
- Cost breakdown per tenant
- Engagement metrics per tenant

### 3.9 GDPR Compliance

**FR-3.9.1**: Data export (Right of Access)
- User-initiated or admin-initiated
- Export metadata from Databricks
- Export media from S3
- Secure download bundle (24-hour expiry)
- Email notification with download link

**FR-3.9.2**: Data deletion (Right to Erasure)
- User-initiated or admin-initiated
- Delete from Databricks (soft delete)
- Delete from S3 (permanent)
- Delete from backups (within 30 days)
- Audit all deletion requests

**FR-3.9.3**: Audit trail
- Log all sensitive actions
- Immutable audit log (7-year retention)
- Tenant-scoped queries
- Export for compliance reporting

---

## 4. Non-Functional Requirements

### 4.1 Performance

**NFR-4.1.1**: Page load times
- First Contentful Paint: < 1.5s
- Time to Interactive: < 3.5s
- Largest Contentful Paint: < 2.5s

**NFR-4.1.2**: API response times
- 95th percentile: < 200ms
- 99th percentile: < 500ms
- Database queries: < 100ms

**NFR-4.1.3**: Real-time latency
- LiveKit audio/video: < 100ms
- Chat messages: < 50ms
- Transcript updates: < 200ms

### 4.2 Scalability

**NFR-4.2.1**: Tenant capacity
- Support 1000+ concurrent tenants
- Handle 10,000+ API requests per minute
- Process 100+ simultaneous tutoring sessions

**NFR-4.2.2**: Storage capacity
- 1TB+ per tenant (Enterprise plan)
- Auto-scaling S3 storage
- Intelligent tiering for cost optimization

**NFR-4.2.3**: Database performance
- Databricks Delta Lake partitioning by tenant_id
- Query optimization with partition pruning
- Connection pooling for multi-tenant workloads

### 4.3 Security

**NFR-4.3.1**: Encryption
- TLS 1.3 for all API communication
- SSE-KMS for S3 objects
- KMS key rotation (annual)
- Secrets in AWS Secrets Manager

**NFR-4.3.2**: Access control
- ABAC with IAM session tags
- RLS on all Databricks tables
- Deny-by-default policies
- Least privilege principle

**NFR-4.3.3**: Audit logging
- CloudTrail for KMS operations
- Databricks query logging
- Application audit logs (7-year retention)
- Real-time security alerts

### 4.4 Availability

**NFR-4.4.1**: Uptime
- 99.9% uptime SLA
- Planned maintenance windows
- Graceful degradation
- Status page for transparency

**NFR-4.4.2**: Disaster recovery
- RTO: 4 hours
- RPO: 1 hour
- Multi-region backups
- Automated failover

### 4.5 Compliance

**NFR-4.5.1**: GDPR
- Data minimization
- Encryption at rest and in transit
- Right of access and erasure
- Data processing agreements

**NFR-4.5.2**: COPPA
- Parental consent workflows
- Age verification
- Limited data collection
- No behavioral advertising

**NFR-4.5.3**: FERPA
- Student record protection
- Access controls
- Audit trails
- Data retention policies

### 4.6 Accessibility

**NFR-4.6.1**: WCAG 2.1 AA compliance
- Keyboard navigation
- Screen reader support
- Color contrast (4.5:1 minimum)
- Focus indicators

**NFR-4.6.2**: Internationalization
- Multi-language support
- RTL language support
- Locale-specific formatting
- Translation management

---

## 5. User Stories

### 5.1 Tenant Onboarding

**US-5.1.1**: As a school administrator, I want to sign up for a free trial so that I can evaluate the platform before committing.

**Acceptance Criteria**:
- Can select plan on pricing page
- Redirected to Stripe Checkout
- Tenant created in pending_payment state
- After payment, tenant activated within 30 seconds
- Redirected to onboarding wizard

**US-5.1.2**: As a school administrator, I want to configure compliance settings during onboarding so that the platform meets our regulatory requirements.

**Acceptance Criteria**:
- Can toggle COPPA, FERPA, GDPR modes
- Can set data retention policies
- Can configure content moderation settings
- Settings saved and enforced immediately

**US-5.1.3**: As a superadmin, I want to access the Super Admin panel so that I can manage platform-wide settings.

**Acceptance Criteria**:
- Super Admin link visible only to superadmin role
- Can manage API keys for all services (Gemini, Stripe, Deepgram, Cartesia, Hedra, LiveKit)
- Can access Course Management section
- Can view and manage all tenants
- All actions logged to audit trail

### 5.2 Course Creation

**US-5.2.1**: As a super admin, I want to access course management from the Super Admin panel so that I can control course creation.

**Acceptance Criteria**:
- "Course Management" section visible in Super Admin dashboard
- "Manage Courses" button links to `/courses` page
- Information panel explains course features
- Only admin/superadmin roles can access
- Route protection enforced

**US-5.2.2**: As a teacher, I want to organize courses hierarchically by grade level and subject so that content is easy to navigate.

**Acceptance Criteria**:
- Can create grade level folders (e.g., "5th Grade", "6th Grade")
- Can create subject folders within grade levels (e.g., "Mathematics", "Science")
- Can create chapters within subjects
- Folders show/hide with expand/collapse icons
- Progress bars show completion status (e.g., "2/5 chapters completed")

**US-5.2.3**: As a teacher, I want chapters to unlock sequentially so that students progress in order.

**Acceptance Criteria**:
- First chapter always unlocked
- Subsequent chapters locked until previous completed
- Visual indicators: ✅ completed, ▶️ unlocked, 🔒 locked
- Students cannot access locked chapters
- Completion status persisted per student

**US-5.2.4**: As a teacher, I want to generate course content from an outline using AI so that I can save time on content creation.

**Acceptance Criteria**:
- Can input course outline (text)
- Can select grade level and subject
- Shows estimated credit cost before generating
- Generates content within 60 seconds
- Auto-generates: Tutorial, Exercises, Activities, Quiz
- Can preview and edit generated content
- Can save as draft or publish

**US-5.2.5**: As a teacher, I want to upload my existing course materials (BYOB) so that I can digitize my content.

**Acceptance Criteria**:
- Can upload PDF, DOCX, PPT, TXT files
- Drag-and-drop or file browser upload
- Shows upload progress with percentage
- Can preview uploaded content
- File size limits enforced (PDF: 50MB, DOCX: 25MB, PPT: 50MB, TXT: 10MB)
- Upload logged to audit trail

**US-5.2.6**: As a teacher, I want AI to fine-tune my uploaded content so that it becomes interactive course material.

**Acceptance Criteria**:
- AI extracts content from uploaded files (OCR for scanned PDFs)
- AI structures content into chapters and sections
- AI generates supplementary materials:
  - Tutorial scripts for AI tutor videos
  - Practice exercises (5-10 per chapter)
  - Gamified activities
  - Quiz questions (10-15 per chapter)
- Shows content quality score
- Provides curriculum alignment suggestions
- Processing completes within 2-5 minutes
- Can review and edit AI-generated materials

**US-5.2.7**: As a super admin, I want to manage course libraries by curriculum, grade, subject, and chapter so that I can control content sources.

**Acceptance Criteria**:
- Can toggle between AI-generated and BYOB libraries
- Can configure at multiple levels:
  - Curriculum (Common Core, IB, State Standards)
  - Grade level (5th Grade, 6th Grade)
  - Subject (Mathematics, Science)
  - Chapter (individual override)
- Visual indicators show library source: 🤖 AI, 📚 BYOB, 🔀 Hybrid
- Can perform bulk operations (enable/disable by curriculum)
- Can view library usage analytics
- Changes logged to audit trail

**US-5.2.8**: As a teacher, I want to check my course content for PII so that I ensure student privacy.

**Acceptance Criteria**:
- Can click "Check PII" button
- Scans content for personal information
- Highlights potential issues in editor
- Shows summary of findings
- Can fix issues and re-scan

### 5.3 Avatar Management

**US-5.3.1**: As a teacher, I want to create a custom avatar with my photo and voice so that students feel more connected.

**Acceptance Criteria**:
- Can upload photo (JPG, PNG, max 10MB)
- Can upload voice sample (MP3, WAV, max 5MB)
- Can preview avatar with sample text
- Avatar created within 10 seconds
- Can generate tutorial videos with avatar

**US-5.3.2**: As a teacher, I want to see my avatar quota usage so that I know when I need to upgrade.

**Acceptance Criteria**:
- Shows "X of Y avatars used"
- Shows progress bar with color coding
- Disables [+ Create] when at limit
- Shows upgrade prompt when at limit

### 5.4 Live Tutoring

**US-5.4.1**: As a student, I want to start tutoring from a specific chapter so that I can get help with that topic.

**Acceptance Criteria**:
- Can browse courses and see available chapters
- Can click "Start" on unlocked chapters
- Redirected to tutorial page with chapter context
- Cannot access locked chapters (shows lock icon)
- Chapter completion tracked after session

**US-5.4.2**: As an admin, I want to override chapter locks so that I can access any chapter for testing.

**Acceptance Criteria**:
- Admin Override toggle visible in top right
- Toggle shows shield icon and label
- When enabled, all chapters become accessible
- Purple notice banner shows "Admin Override Active"
- Chapter count updates to show all chapters available
- Override state persists during session

**US-5.4.3**: As a student, I want to join a tutoring session with an AI avatar so that I can get help with my homework.

**Acceptance Criteria**:
- Can click "Start Tutoring" from chapter list
- Joins room within 5 seconds
- Sees avatar video feed
- Can ask questions via voice or text
- Receives responses within 3 seconds
- Session recorded for review

**US-5.4.4**: As a teacher, I want to switch avatars mid-session so that I can match the subject matter.

**Acceptance Criteria**:
- Can select different avatar from dropdown
- Avatar switches within 2 seconds
- No interruption to student experience
- Change logged to audit trail

### 5.5 Billing & Usage

**US-5.5.1**: As a school administrator, I want to see real-time usage so that I can monitor costs.

**Acceptance Criteria**:
- Dashboard shows current usage for all quotas
- Shows progress bars with color coding
- Shows estimated next invoice
- Can filter usage ledger by date/feature
- Can export usage CSV

**US-5.5.2**: As a school administrator, I want to receive alerts when approaching quota limits so that I can upgrade before service interruption.

**Acceptance Criteria**:
- Email alert at 80% usage
- Dashboard warning at 90% usage
- Blocking at 100% usage (with upgrade prompt)
- Can configure alert thresholds

### 5.7 Student Management

**US-5.7.1**: As an admin, I want to view all students in my organization so that I can manage them.

**Acceptance Criteria**:
- Can see list of all students in tenant
- Shows student name, email, status, last login
- Can search by name or email
- Can filter by active/inactive status
- Pagination for large student lists

**US-5.7.2**: As an admin, I want to create student accounts so that I can onboard new students.

**Acceptance Criteria**:
- Can create student with email, name, password
- Email must be unique within tenant
- Can set initial password or auto-generate
- Welcome email sent to student
- Student appears in student list immediately

**US-5.7.3**: As an admin, I want to bulk import students from CSV so that I can onboard many students at once.

**Acceptance Criteria**:
- Can upload CSV file with student data
- CSV format: email, full_name, password (optional)
- Shows import progress
- Shows success/failure counts
- Failed imports show error messages
- Welcome emails sent to all imported students

**US-5.7.4**: As an admin, I want to view a student's progress so that I can monitor their learning.

**Acceptance Criteria**:
- Can click on student to view progress
- Shows all courses student is enrolled in
- Shows chapter completion status per course
- Shows scores and completion dates
- Can export progress report

**US-5.7.5**: As an admin, I want to unlock chapters for a student so that I can help them progress.

**Acceptance Criteria**:
- Can view student's locked chapters
- Can click "Unlock" on any chapter
- Chapter immediately becomes accessible to student
- Unlock action logged to audit trail
- Student notified of unlock

**US-5.7.6**: As an admin, I want to reset a student's password so that I can help them regain access.

**Acceptance Criteria**:
- Can click "Reset Password" on student
- Can set new password or auto-generate
- Password reset email sent to student
- Reset action logged to audit trail
- Student can login with new password immediately

**US-5.7.7**: As an admin, I want to deactivate a student account so that I can remove access.

**Acceptance Criteria**:
- Can toggle student active/inactive status
- Inactive students cannot login
- Inactive students' data preserved
- Can reactivate later
- Status change logged to audit trail

**US-5.7.8**: As a superadmin, I want to view students across all tenants so that I can provide platform support.

**Acceptance Criteria**:
- Can see students from all tenants
- Tenant name shown for each student
- Can filter by tenant
- Can search across all tenants
- Can manage students in any tenant

**US-5.7.9**: As a superadmin, I want to suspend a tenant so that I can handle policy violations.

**Acceptance Criteria**:
- Can click "Suspend Tenant" button
- Must provide suspension reason
- All users in tenant lose access immediately
- Tenant admins receive notification email
- Suspension logged to audit trail
- Can reactivate tenant later

### 5.8 GDPR Compliance

**US-5.8.1**: As a user, I want to export all my personal data so that I can comply with GDPR.

**Acceptance Criteria**:
- Can request export from billing page
- Export includes metadata and media
- Secure download link sent via email
- Link expires after 24 hours
- Request logged to audit trail

**US-5.8.2**: As a user, I want to delete my account so that I can exercise my right to erasure.

**Acceptance Criteria**:
- Can request deletion from settings
- Requires admin approval (if tenant admin)
- Deletes from Databricks and S3
- Deletes from backups within 30 days
- Confirmation email sent

---

## 6. Acceptance Criteria Summary

### 6.1 Tenant Isolation
- ✅ All database queries include tenant_id filter
- ✅ All S3 paths prefixed with tenant_id
- ✅ All LiveKit rooms scoped to tenant
- ✅ No cross-tenant data access possible
- ✅ Property tests validate isolation

### 6.2 Subscription Management
- ✅ Stripe webhook activates tenant
- ✅ Entitlements written to Databricks
- ✅ Quota checked before expensive operations
- ✅ Usage recorded in append-only ledger
- ✅ Invoices generated from usage data

### 6.3 MCP Workflows
- ✅ All AI operations go through MCP
- ✅ Tenant Guard enforces isolation
- ✅ Progress indicators for long-running tasks
- ✅ Cost estimation before execution
- ✅ Audit logging for all workflows

### 6.8 Student Management
- ✅ Student registration with tenant domain
- ✅ Admin can list/create/update/delete students
- ✅ Admin can view student progress
- ✅ Admin can unlock chapters (override)
- ✅ Admin can reset passwords
- ✅ Bulk student import from CSV
- ✅ Bulk activate/deactivate students
- ✅ Superadmin cross-tenant access
- ✅ Tenant suspension/reactivation
- ✅ Student analytics per tenant

### 6.9 GDPR Compliance
- ✅ Data export within 30 days
- ✅ Data deletion within 30 days
- ✅ Audit logs retained 7 years
- ✅ Encryption at rest and in transit
- ✅ DPA signed with all processors

### 6.5 UI/UX
- ✅ Tenant context always visible
- ✅ Quota usage prominently displayed
- ✅ Upgrade prompts when at limit
- ✅ WCAG 2.1 AA compliant
- ✅ Mobile responsive

### 6.6 Course Management
- ✅ Hierarchical course structure (Grade → Subject → Chapter)
- ✅ Sequential chapter unlocking
- ✅ Visual progress indicators
- ✅ Collapsible folder navigation
- ✅ Chapter completion tracking
- ✅ Super Admin access control
- ⏳ AI-powered course generation (MCP)
- ⏳ BYOB manual upload (PDF, DOCX, PPT, TXT)
- ⏳ AI content fine-tuning for BYOB
- ⏳ Library management (AI vs BYOB toggle)
- ⏳ Multi-level library control (Curriculum/Grade/Subject/Chapter)
- ⏳ Auto-generate supplementary materials (Tutorial, Exercises, Activities, Quiz)

### 6.7 Tutoring Sessions
- ✅ Chapter-based session initiation
- ✅ Admin override for chapter access
- ✅ Visual lock/unlock indicators
- ✅ Role-based feature visibility
- ✅ Session context preservation

---

## 7. Out of Scope (v2.0)

- Mobile native apps (iOS, Android)
- Offline mode for students
- Parent portal
- Gradebook integration
- LMS integration (Canvas, Blackboard)
- White-label reseller program
- API for third-party developers
- Gamified learning content (Tutorial, Exercises, Activities, Quizzes) - Planned for v2.1

---

## 8. Dependencies

### 8.1 External Services
- **Stripe**: Payment processing and subscription management
- **AWS**: S3, KMS, CloudTrail, Secrets Manager
- **Databricks**: Unity Catalog, Delta Lake, SQL Serverless
- **LiveKit Cloud**: Real-time communication
- **Gemini AI**: Course generation and tutoring
- **Deepgram**: Speech-to-text
- **Cartesia**: Text-to-speech
- **Hedra**: Avatar video generation
- **OCR Service**: Document text extraction (AWS Textract or Google Document AI)
- **Document Parser**: PDF, DOCX, PPT parsing libraries
- **Hedra**: Avatar video generation

### 8.2 Internal Dependencies
- MCP server implementation
- Databricks Unity Catalog setup
- S3 ABAC policies
- KMS key provisioning
- Stripe webhook handlers

---

## 9. Success Metrics

### 9.1 Business Metrics
- Monthly Recurring Revenue (MRR): $50K by Q2 2026
- Customer Acquisition Cost (CAC): < $500
- Customer Lifetime Value (LTV): > $5,000
- Churn Rate: < 5% monthly

### 9.2 Product Metrics
- Daily Active Users (DAU): 1,000+
- Course Creation Rate: 100+ per week
- Tutoring Sessions: 500+ per week
- Avatar Generations: 200+ per week

### 9.3 Technical Metrics
- API Response Time (p95): < 200ms
- Uptime: 99.9%
- Error Rate: < 0.1%
- Test Coverage: > 80%

---

## 10. Risks & Mitigations

### 10.1 Technical Risks
- **Risk**: AI service outages (Gemini, Hedra)
  - **Mitigation**: Fallback providers, graceful degradation
- **Risk**: LiveKit scaling issues
  - **Mitigation**: Load testing, auto-scaling, monitoring
- **Risk**: Databricks query performance
  - **Mitigation**: Partition optimization, caching, query tuning

### 10.2 Business Risks
- **Risk**: High AI costs erode margins
  - **Mitigation**: Usage-based pricing, cost monitoring, optimization
- **Risk**: Compliance violations
  - **Mitigation**: Regular audits, automated scanning, legal review
- **Risk**: Customer churn due to complexity
  - **Mitigation**: Onboarding improvements, documentation, support

---

**Status**: Requirements approved and ready for design phase ✅
