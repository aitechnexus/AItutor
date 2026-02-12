# MomTeach AI Platform - UI/UX Requirements
## Enterprise-Grade Multi-Tenant Educational Platform

**Design System**: Enterprise clean (Datadog/Stripe-like)  
**Compliance**: GDPR, COPPA, FERPA visual indicators  
**Tenant Isolation**: Always visible tenant context  
**Accessibility**: WCAG 2.1 AA compliant

---

## Design Principles

### 1. Trust & Transparency
- Always show tenant name and role in header
- Display quota/credits remaining prominently
- Make compliance badges visible (GDPR, COPPA, FERPA)
- Show audit trail for sensitive actions

### 2. Fail-Safe UX
- Disable actions when quota exceeded (with upgrade prompt)
- Show loading states for async operations (MCP workflows)
- Provide clear error messages without exposing system details
- Always offer "undo" or "cancel" for destructive actions

### 3. Progressive Disclosure
- Don't overwhelm on first login
- Guide users through onboarding
- Hide advanced features until needed
- Provide contextual help and tooltips

### 4. Performance Perception
- Optimistic UI updates where safe
- Show progress for long-running operations (video generation)
- Cache frequently accessed data
- Lazy load heavy components

---

## Color Palette (Enterprise Clean)

### Primary Colors
- **Brand Primary**: `#2563EB` (Blue 600) - CTAs, links, active states
- **Brand Secondary**: `#7C3AED` (Purple 600) - Accents, highlights
- **Success**: `#10B981` (Green 500) - Confirmations, success states
- **Warning**: `#F59E0B` (Amber 500) - Quota warnings, cautions
- **Error**: `#EF4444` (Red 500) - Errors, destructive actions
- **Info**: `#3B82F6` (Blue 500) - Information, tips

### Neutral Colors
- **Gray 50**: `#F9FAFB` - Background
- **Gray 100**: `#F3F4F6` - Secondary background
- **Gray 200**: `#E5E7EB` - Borders
- **Gray 400**: `#9CA3AF` - Disabled text
- **Gray 600**: `#4B5563` - Secondary text
- **Gray 900**: `#111827` - Primary text

### Semantic Colors
- **Tenant Context**: `#8B5CF6` (Purple 500) - Tenant badges
- **Admin Role**: `#DC2626` (Red 600) - Admin indicators
- **Compliance**: `#059669` (Green 600) - Compliance badges

---

## Typography

### Font Stack
```css
font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
```

### Type Scale
- **Display**: 48px / 56px line-height, font-weight 700
- **H1**: 36px / 44px, font-weight 700
- **H2**: 30px / 38px, font-weight 600
- **H3**: 24px / 32px, font-weight 600
- **H4**: 20px / 28px, font-weight 600
- **Body Large**: 18px / 28px, font-weight 400
- **Body**: 16px / 24px, font-weight 400
- **Body Small**: 14px / 20px, font-weight 400
- **Caption**: 12px / 16px, font-weight 500

---

## Component Library

### Buttons
## Page-by-Page Requirements

### 1. Landing Page (Public)

**URL**: `/`  
**Authentication**: None required  
**Goal**: Convert visitors to trial signups with trust signals

#### Layout Structure
```
┌─────────────────────────────────────────────────────────┐
│ [Logo]              [Pricing] [Docs] [Login] [Sign Up] │
├─────────────────────────────────────────────────────────┤
│                                                         │
│         AI-Native Tutoring + Course Creation           │
│         Built for Schools, Secure by Design            │
│                                                         │
│         [Start Free Trial]  [Watch Demo]               │
│                                                         │
│    🔒 GDPR Ready  ✓ COPPA/FERPA  🏢 Tenant Isolated   │
├─────────────────────────────────────────────────────────┤
│  [Course Studio]  [Avatar Studio]  [Live Tutoring]    │
│  [Analytics]      [Compliance]     [Integrations]     │
├─────────────────────────────────────────────────────────┤
│  Trusted by 500+ Schools  |  99.9% Uptime  |  SOC 2   │
├─────────────────────────────────────────────────────────┤
│  [Footer: Pricing, Docs, DPA, Status, Privacy, Terms] │
└─────────────────────────────────────────────────────────┘
```

#### Key Elements
- **Hero Section**: Clear value proposition, dual CTAs
- **Trust Badges**: GDPR, COPPA, FERPA, SOC 2 (visual badges)
- **Feature Blocks**: 6 cards with icons, titles, descriptions
- **Social Proof**: Customer logos, testimonials, stats
- **Footer**: Legal links, DPA download, status page link

#### UX Notes
- No technical jargon (S3, KMS, etc.) - focus on outcomes
- Mobile-responsive hero with stacked CTAs
- Lazy load feature blocks and testimonials
- A/B test CTA copy: "Start Free Trial" vs "Get Started"

---

### 2. Pricing & Plans Page

**URL**: `/pricing`  
**Authentication**: None required  
**Goal**: Help users choose plan that maps to entitlements

#### Layout Structure
```
┌─────────────────────────────────────────────────────────┐
│                   Choose Your Plan                      │
│         [Monthly] [Annual (Save 20%)]                   │
├───────────────┬───────────────┬───────────────┬─────────┤
│   STARTER     │      PRO      │  ENTERPRISE   │ CUSTOM  │
│   $29/mo      │    $99/mo     │   $299/mo     │ Contact │
├───────────────┼───────────────┼───────────────┼─────────┤
│ 5 avatars     │ 20 avatars    │ 100 avatars   │ Unlim.  │
│ 100 credits   │ 500 credits   │ 2000 credits  │ Custom  │
│ 10 GB storage │ 100 GB        │ 1 TB          │ Custom  │
│ 2 concurrent  │ 10 concurrent │ 50 concurrent │ Unlim.  │
│ 30 day retain │ 90 day retain │ 365 day       │ Custom  │
├───────────────┼───────────────┼───────────────┼─────────┤
│ [Start Trial] │ [Start Trial] │ [Start Trial] │[Contact]│
└───────────────┴───────────────┴───────────────┴─────────┘

Add-ons (Metered Billing):
• Extra avatar packs: $5/avatar/month
• Extra credits: $0.10/credit
• Extra storage: $0.50/GB/month
• Higher concurrency: $10/seat/month

[Usage Estimator]
Seats: [5] Expected usage: [500 credits/mo]
→ Estimated: $99/month (Pro Plan)
```

#### Key Elements
- **Plan Cards**: 4 tiers with clear limits
- **Feature Comparison**: Expandable table below cards
- **Add-ons Section**: Metered billing options
- **Usage Estimator**: Interactive calculator
- **FAQ**: Common questions about limits and overages

#### UX Notes
### 3. Stripe Checkout Flow

**URL**: Redirect to Stripe Hosted Checkout  
**Return URL**: `/onboarding/payment-success`  
**Goal**: Secure payment, activate tenant

#### Flow Diagram
```
User clicks "Start Trial" on Pricing
    ↓
Backend creates Stripe Checkout Session
    ↓
Redirect to Stripe Hosted Checkout
    ↓
User completes payment
    ↓
Stripe webhook: checkout.session.completed
    ↓
Backend: tenant status → ACTIVE, write entitlements
    ↓
Redirect to /onboarding/payment-success
    ↓
Show "Setting up your workspace..." (poll for activation)
    ↓
Redirect to /onboarding/welcome
```

#### Payment Success Page
```
┌─────────────────────────────────────────────────────────┐
│              ✓ Payment Successful!                      │
│                                                         │
│         Setting up your workspace...                    │
│         [████████░░] 80%                               │
│                                                         │
│         • Creating tenant environment                   │
│         • Provisioning storage                          │
│         • Configuring entitlements                      │
│         • Preparing workspace                           │
│                                                         │
│         This usually takes 10-30 seconds               │
└─────────────────────────────────────────────────────────┘
```

#### UX Notes
- Poll backend every 2 seconds for tenant activation
- Show progress indicators for each setup step
- Provide "Resume Setup" button if user closes tab
- Handle webhook delays gracefully (max 60s timeout)
- On timeout, show "Taking longer than expected" with support link

---

### 4. Workspace Onboarding (First-Time)

**URL**: `/onboarding/welcome`  
**Authentication**: Required (new tenant admin)  
**Goal**: Establish tenant identity and policies

#### Onboarding Steps (Multi-step wizard)

**Step 1: Organization Details**
```
┌─────────────────────────────────────────────────────────┐
│  Step 1 of 5: Tell us about your organization          │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  Organization Name: [_____________________________]    │
│  (This will be visible to all users)                   │
│                                                         │
│  Organization Type:                                     │
│  ○ K-12 School    ○ University    ○ Training Center   │
│  ○ Tutoring Service    ○ Other                         │
│                                                         │
│  Primary Language: [English ▼]                         │
│  Timezone: [America/New_York ▼]                        │
│                                                         │
│                          [Skip]  [Next →]              │
└─────────────────────────────────────────────────────────┘
```

**Step 2: Compliance Mode**
```
┌─────────────────────────────────────────────────────────┐
│  Step 2 of 5: Choose compliance settings               │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ☑ COPPA Mode (Children under 13)                      │
│    Enables additional parental consent workflows       │
│                                                         │
│  ☑ FERPA Mode (Student records)                        │
│    Enforces educational privacy requirements           │
│                                                         │
│  ☑ GDPR Mode (EU data subjects)                        │
│    Enables data export and deletion workflows          │
│                                                         │
│  Data Retention: [90 days ▼]                           │
│  (How long to keep session recordings and logs)        │
│                                                         │
│                    [← Back]  [Skip]  [Next →]          │
└─────────────────────────────────────────────────────────┘
```

**Step 3: Invite Team Members**
```
┌─────────────────────────────────────────────────────────┐
│  Step 3 of 5: Invite your team                         │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  Email Address          Role            [Action]       │
│  [_______________]  [Teacher ▼]      [+ Add]          │
│                                                         │
│  admin@school.edu      Admin           [Remove]        │
│  teacher1@school.edu   Teacher         [Remove]        │
│  teacher2@school.edu   Teacher         [Remove]        │
│                                                         │
│  Invitations will be sent after setup completes        │
│                                                         │
│                    [← Back]  [Skip]  [Next →]          │
└─────────────────────────────────────────────────────────┘
```

**Step 4: Choose Templates**
```
┌─────────────────────────────────────────────────────────┐
│  Step 4 of 5: Select course templates                  │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ☑ Math (K-12)        ☑ Science (K-12)                │
│  ☑ English/Language   ☐ History/Social Studies        │
│  ☐ Foreign Languages  ☐ STEM/Coding                   │
│  ☐ Arts & Music       ☐ Physical Education            │
│                                                         │
│  Selected: 3 template packs                            │
│  (You can add more later from the library)             │
│                                                         │
│                    [← Back]  [Skip]  [Next →]          │
└─────────────────────────────────────────────────────────┘
```

**Step 5: Create First Avatar (Optional)**
```
┌─────────────────────────────────────────────────────────┐
│  Step 5 of 5: Create your first AI tutor (optional)   │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  Avatar Name: [_____________________________]          │
│                                                         │
│  Upload Photo: [Choose File] or [Use Default]         │
│  [Preview: Default avatar image]                       │
│                                                         │
│  Voice: [○ Female  ○ Male  ○ Upload Custom]           │
│                                                         │
│  ℹ️  You can create up to 5 avatars on your plan       │
│     and customize them anytime from Avatar Studio      │
│                                                         │
│                    [← Back]  [Skip]  [Create & Finish] │
└─────────────────────────────────────────────────────────┘
```

#### UX Notes
- Allow skipping any step (except org name)
- Save progress automatically
- Show step indicator (1 of 5, 2 of 5, etc.)
- Provide "Resume Later" option
- On completion, redirect to Workspace Home with success toast

---

### 5. Workspace Home (Dashboard)

**URL**: `/workspace`  
**Authentication**: Required  
**Goal**: Central hub for all activities

#### Layout Structure
```
┌─────────────────────────────────────────────────────────┐
│ [Logo] [Workspace: Acme School ▼]  [Search]  [Profile] │
│ Tenant: acme-school-uuid | Role: Admin | Credits: 450  │
├─────────────────────────────────────────────────────────┤
│ [Home] [Courses] [Avatars] [Tutoring] [Library] [...]  │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  Today's Overview                                       │
│  ┌─────────┬─────────┬─────────┬─────────┐            │
│  │ Active  │ Pending │ Credits │ Storage │            │
│  │ Sessions│ Approvals│ Remain  │ Used    │            │
│  │   12    │    3    │  450    │  45 GB  │            │
│  └─────────┴─────────┴─────────┴─────────┘            │
│                                                         │
│  Quick Actions                                          │
│  [+ Create Course] [+ Create Avatar] [Start Tutoring]  │
│  [Upload Assets]   [View Analytics]  [Invite Users]    │
│                                                         │
│  Recent Activity                                        │
│  • Video generated: "Math Lesson 5" (2 min ago)       │
│  • Course published: "Science 101" (15 min ago)       │
│  • Avatar created: "Ms. Johnson" (1 hour ago)         │
│  • Tutoring session ended: Session #1234 (2 hours ago)│
│                                                         │
│  [View All Activity →]                                 │
└─────────────────────────────────────────────────────────┘
```

#### Key Elements
- **Header**: Always visible tenant context, role, quota
- **Navigation**: Persistent top nav with role-based items
- **Overview Cards**: Key metrics at a glance
- **Quick Actions**: Most common tasks as large buttons
- **Activity Feed**: Real-time updates of recent events
- **Notifications**: Bell icon with badge count

#### UX Notes
- Refresh activity feed every 30 seconds
- Show quota warnings when < 20% remaining
- Highlight pending approvals for admins
- Provide contextual help tooltips
- Mobile: Collapse nav to hamburger menu

---
### 6. Course Studio (MCP Controlled)

**URL**: `/workspace/courses`  
**Authentication**: Required (Teacher or Admin)  
**Goal**: Create and manage course content with MCP workflows

#### Layout Structure (3-Column)
```
┌─────────────────────────────────────────────────────────┐
│ [Header with Tenant Context]                           │
├───────────┬─────────────────────────┬───────────────────┤
│           │                         │                   │
│ COURSES   │   Math 101: Algebra     │   CONTROLS        │
│           │                         │                   │
│ Templates │   Chapter 1: Basics     │   Style: Modern   │
│ • Math    │   ├─ Lesson 1.1        │   Language: EN    │
│ • Science │   ├─ Lesson 1.2        │   Grade: 9-10     │
│ • English │   └─ Quiz 1            │                   │
│           │                         │   AI Actions:     │
│ Drafts    │   Chapter 2: Advanced   │   [Generate]      │
│ • Algebra │   ├─ Lesson 2.1        │   [Enhance]       │
│ • Biology │   └─ Lesson 2.2        │   [Translate]     │
│           │                         │   [Check PII]     │
│ Approvals │   [Lesson Editor]       │                   │
│ (3)       │   Title: Introduction   │   Compliance:     │
│           │   Content: ...          │   ✓ COPPA Safe    │
│ Published │   [Rich text editor]    │   ✓ Age Approp.   │
│ • Math 100│                         │   ⚠ Review PII    │
│           │   Attachments:          │                   │
│           │   • video.mp4           │   [Submit for     │
│           │   • worksheet.pdf       │    Approval]      │
│           │                         │                   │
├───────────┴─────────────────────────┴───────────────────┤
│ Versions: v1.0 (current) | v0.9 | v0.8 [View Diff]     │
└─────────────────────────────────────────────────────────┘
```

#### Key Features

**Left Panel: Course Navigation**
- Collapsible tree view of all courses
- Filter by: Templates, Drafts, Approvals, Published
- Badge counts for pending items
- Search courses

**Center Panel: Content Editor**
- Rich text editor with formatting toolbar
- Drag-drop for reordering lessons
- Inline media preview
- Auto-save every 30 seconds
- Version history timeline

**Right Panel: Controls & AI**
- Tenant style presets
- Language and grade level selectors
- AI action buttons (MCP workflows):
  - **Generate**: Create new content from outline
  - **Enhance**: Improve existing content
  - **Translate**: Multi-language support
  - **Check PII**: Scan for personal information
- Compliance indicators (real-time)
- Submit for approval workflow

#### MCP Workflow Integration

**Generate Course Content**:
```
User clicks [Generate] → MCP workflow starts
    ↓
Show progress modal:
"Generating content... (Step 1 of 3)"
• Analyzing outline
• Generating lessons
• Adding assessments
    ↓
Poll MCP status every 2 seconds
    ↓
On completion: Show preview, allow edit
On error: Show error, allow retry
```

**Compliance Scan**:
```
User clicks [Check PII] → MCP workflow starts
    ↓
Scan content for:
• Personal names
• Email addresses
• Phone numbers
• Addresses
    ↓
Show results in right panel:
✓ No PII detected
⚠ 2 potential issues found (highlight in editor)
```

#### UX Notes
- Disable [Generate] when quota exhausted (show upgrade prompt)
- Show estimated credit cost before generating
- Provide "Undo" for all AI actions
- Auto-save drafts to prevent data loss
- Show real-time collaboration indicators if multiple users editing

---

### 7. Avatar Studio (Photo + Voice Library)

**URL**: `/workspace/avatars`  
**Authentication**: Required (Teacher or Admin)  
**Goal**: Manage avatar assets with quota enforcement

#### Layout Structure
```
┌─────────────────────────────────────────────────────────┐
│ [Header with Tenant Context]                           │
│ Avatars: 3 of 5 used | [+ Create Avatar] (disabled)   │
├───────────────┬─────────────────────────────────────────┤
│               │                                         │
│ AVATARS       │   Ms. Johnson (Active)                 │
│               │                                         │
│ [Avatar 1]    │   Active Photo: [Dropdown ▼]           │
│ Ms. Johnson   │   ┌─────┬─────┬─────┬─────┐           │
│ ● Active      │   │ Ph1 │ Ph2 │ Ph3 │ +   │           │
│               │   └─────┴─────┴─────┴─────┘           │
│ [Avatar 2]    │   (3 of 10 photos used)                │
│ Mr. Smith     │                                         │
│ ○ Inactive    │   Active Voice: [Dropdown ▼]           │
│               │   ┌─────────────────────────┐          │
│ [Avatar 3]    │   │ Voice 1: Professional   │          │
│ Dr. Lee       │   │ Voice 2: Friendly       │          │
│ ○ Inactive    │   │ + Upload Custom Voice   │          │
│               │   └─────────────────────────┘          │
│ [+ Create]    │   (2 of 5 voices used)                 │
│ (Upgrade to   │                                         │
│  unlock)      │   [▶ Preview: "Hello, I'm Ms. Johnson"]│
│               │                                         │
│               │   Tutorial Videos:                      │
│               │   • Intro to Algebra (Generated)        │
│               │   • Science Lab Safety (Generating...)  │
│               │   [+ Generate Tutorial Video]           │
│               │                                         │
│               │   [Delete Avatar] [Duplicate]           │
└───────────────┴─────────────────────────────────────────┘
```

#### Key Features

**Avatar List (Left)**
- Visual cards with avatar photo
- Active/Inactive status indicator
- Quota usage: "3 of 5 avatars"
- [+ Create] button (disabled when quota reached)
- Upgrade prompt when at limit

**Avatar Detail (Right)**
- **Photo Management**:
  - Thumbnail grid of all photos
  - Active photo selector (dropdown)
  - Upload new photo (drag-drop or file picker)
  - Quota: "3 of 10 photos used"
  - Delete photo (with confirmation)

- **Voice Management**:
  - List of voice samples
  - Active voice selector
  - Upload custom voice (MP3, WAV)
  - Quota: "2 of 5 voices used"
  - Preview voice with sample text

- **Tutorial Videos**:
  - List of generated videos
  - Status: Generated, Generating, Failed
  - [+ Generate] button (MCP workflow)
  - Download/Share video

#### MCP Workflow: Generate Tutorial Video
```
User clicks [+ Generate Tutorial Video]
    ↓
Modal: "Generate Tutorial Video"
┌─────────────────────────────────────────┐
│ Script: [Text area]                     │
│ (Max 500 words, ~2 min video)          │
│                                         │
│ Estimated cost: 5 credits              │
│ Estimated time: 30-60 seconds          │
│                                         │
│ [Cancel] [Generate (5 credits)]        │
└─────────────────────────────────────────┘
    ↓
MCP workflow starts
    ↓
Show progress in avatar detail:
"Generating video... 45 seconds remaining"
[████████░░] 80%
    ↓
On completion: Show video player with download
On error: Show error, offer retry
```

#### Entitlement Enforcement
- **At Quota**: Disable [+ Create Avatar], show upgrade modal
- **Near Quota**: Show warning badge "1 avatar remaining"
- **Photo Limit**: Disable upload when 10 photos reached per avatar
- **Voice Limit**: Disable upload when 5 voices reached per avatar
- **Credit Check**: Show credit cost before generating video

#### UX Notes
- Drag-drop for photo/voice uploads
- Show file size and format requirements
- Provide sample voices for testing
- Auto-generate thumbnail from video
- Allow bulk delete with confirmation

---

### 8. Live Tutoring Room (LiveKit)

**URL**: `/workspace/tutoring/session/:sessionId`  
**Authentication**: Required  
**Goal**: Real-time tutoring with avatar and student

#### Layout Structure (Full Screen)
```
┌─────────────────────────────────────────────────────────┐
│ [Exit] Session #1234 | Recording: ● ON | 15:32 elapsed │
├───────┬─────────────────────────────────┬───────────────┤
│       │                                 │               │
│ PANEL │         VIDEO STAGE             │   CONTROLS    │
│       │                                 │               │
│ Part. │  ┌─────────────────────────┐   │ Avatar:       │
│ • Stu │  │                         │   │ [Ms. Johnson ▼│
│ • Tut │  │   Avatar Video Feed     │   │               │
│       │  │   (Ms. Johnson)         │   │ Voice:        │
│ Rec.  │  │                         │   │ [Professional▼│
│ ● ON  │  └─────────────────────────┘   │               │
│       │                                 │ Lesson:       │
│ Safe. │  ┌───────────┐ ┌───────────┐  │ [Algebra 1.1 ▼│
│ ✓ OK  │  │  Student  │ │ Screen    │  │               │
│       │  │  Video    │ │ Share     │  │ Script:       │
│       │  └───────────┘ └───────────┘  │ [Text area]   │
│       │                                 │               │
│       │  [🎤 Mute] [📹 Video] [🖥 Share]│ [Send to AI]  │
├───────┴─────────────────────────────────┴───────────────┤
│ Chat & Transcript                                       │
│ Student: Can you explain this problem?                  │
│ Tutor: Of course! Let's break it down step by step...  │
│ [Type message...]                      [Send]           │
└─────────────────────────────────────────────────────────┘
```

#### Key Features

**Left Panel: Session Info**
- Participant list with status indicators
- Recording status (ON/OFF toggle)
- Safety indicators (content moderation)
- Session duration timer

**Center: Video Stage**
- Large avatar video feed (primary)
- Student video (picture-in-picture)
- Screen share area
- Controls: Mute, Video, Screen Share

**Right Panel: Tutor Controls**
- Avatar selector (switch mid-session)
- Voice selector (switch mid-session)
- Lesson/script selector
- Script text area for avatar speech
- [Send to AI] button (generates avatar response)

**Bottom: Chat & Transcript**
- Real-time chat messages
- Live transcript of speech
- Export transcript button

#### Tenant Isolation (LiveKit)
- Room name: `t_{tenantId}__tutor__{sessionId}`
- Token grants: Scoped to room only
- Recording egress: Saved to tenant S3 prefix
- No cross-tenant room access possible

#### MCP Workflow: AI Tutor Response
```
User types script or student asks question
    ↓
Click [Send to AI]
    ↓
MCP workflow:
• Speech-to-text (if voice input)
• Generate tutor response (Gemini)
• Text-to-speech (Cartesia)
• Stream to avatar video
    ↓
Avatar speaks response in real-time
    ↓
Transcript updated automatically
```

#### UX Notes
- Show latency indicator (green < 100ms, yellow < 300ms, red > 300ms)
- Provide "Reconnecting..." overlay if connection drops
- Auto-save transcript every 60 seconds
- Show "Recording" badge prominently when active
- Provide emergency "End Session" button
- Log all actions to audit trail

---
### 9. Billing & Usage Dashboard

**URL**: `/workspace/billing`  
**Authentication**: Required (Admin only)  
**Goal**: Transparency for entitlements, usage, and costs

#### Layout Structure
```
┌─────────────────────────────────────────────────────────┐
│ [Header with Tenant Context]                           │
│ Billing & Usage                                         │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  Current Plan: Professional ($99/month)                │
│  ┌─────────────────────────────────────────────────┐  │
│  │ Billing Cycle: Jan 1 - Jan 31, 2026            │  │
│  │ Next Invoice: Feb 1, 2026 ($99 + usage)        │  │
│  │ Payment Method: •••• 4242 [Update]             │  │
│  └─────────────────────────────────────────────────┘  │
│                                                         │
│  Entitlements & Usage                                  │
│  ┌─────────────────────────────────────────────────┐  │
│  │ Avatars:        [███████░░░] 15 of 20 used     │  │
│  │ Credits:        [████░░░░░░] 245 of 500 remain │  │
│  │ Storage:        [██████░░░░] 62 of 100 GB used │  │
│  │ Concurrency:    [████░░░░░░] 4 of 10 active    │  │
│  │ Retention:      90 days                         │  │
│  └─────────────────────────────────────────────────┘  │
│                                                         │
│  Usage Forecast                                         │
│  ┌─────────────────────────────────────────────────┐  │
│  │ [Line chart: Credits used over time]           │  │
│  │ Projected overage: +50 credits ($5.00)         │  │
│  │ Recommendation: Upgrade to Enterprise plan     │  │
│  └─────────────────────────────────────────────────┘  │
│                                                         │
│  Usage Ledger (Last 30 Days)                           │
│  [Filter: All ▼] [Export CSV]                         │
│  ┌─────────────────────────────────────────────────┐  │
│  │ Date       Feature          Units    Cost       │  │
│  │ Jan 15     Avatar Gen       1 video  $0.50     │  │
│  │ Jan 15     Course Gen       50 cred  $5.00     │  │
│  │ Jan 14     Tutoring         30 min   $6.00     │  │
│  │ Jan 14     Storage          +5 GB    $2.50     │  │
│  │ ...                                             │  │
│  └─────────────────────────────────────────────────┘  │
│  [Load More]                                           │
│                                                         │
│  Invoices                                               │
│  • Jan 2026: $104.50 [Download PDF] [View in Stripe]  │
│  • Dec 2025: $99.00 [Download PDF] [View in Stripe]   │
│  • Nov 2025: $112.30 [Download PDF] [View in Stripe]  │
│                                                         │
│  Plan Management                                        │
│  [Upgrade Plan] [Add Add-ons] [Cancel Subscription]   │
│                                                         │
│  GDPR Data Export                                       │
│  [Request Data Export] [View Export History]           │
└─────────────────────────────────────────────────────────┘
```

#### Key Features

**Current Plan Section**
- Plan name and monthly cost
- Billing cycle dates
- Next invoice date and estimated amount
- Payment method with update link (Stripe portal)

**Entitlements & Usage**
- Visual progress bars for each quota
- Color-coded: Green (< 70%), Yellow (70-90%), Red (> 90%)
- Exact numbers: "15 of 20 used"
- Retention policy display

**Usage Forecast**
- Line chart showing credit usage trend
- Projected overage calculation
- Upgrade recommendations when approaching limits
- Cost breakdown by feature

**Usage Ledger**
- Filterable table (by date, feature, user)
- Export to CSV (tenant-scoped)
- Pagination for large datasets
- Real-time updates (refresh every 60s)

**Invoices**
- List of past invoices
- Download PDF (Stripe-generated)
- View in Stripe portal link

**Plan Management**
- [Upgrade Plan]: Opens plan selector modal
- [Add Add-ons]: Opens add-on configuration
- [Cancel Subscription]: Opens cancellation flow with confirmation

**GDPR Data Export**
- Request full data export (MCP workflow)
- View export history with download links
- Exports expire after 7 days

#### UX Notes
- Show "Approaching Limit" warnings at 80% usage
- Provide "Upgrade Now" CTAs when quota exceeded
- Make invoice downloads instant (cached)
- Show estimated next invoice in real-time
- Highlight cost-saving opportunities (e.g., annual billing)

---

### 10. Tenant Admin Console

**URL**: `/workspace/admin`  
**Authentication**: Required (Tenant Admin only)  
**Goal**: Tenant-level governance and control

#### Layout Structure (Tabbed Interface)
```
┌─────────────────────────────────────────────────────────┐
│ [Header with Tenant Context]                           │
│ Admin Console                                           │
├─────────────────────────────────────────────────────────┤
│ [Users] [Approvals] [Policies] [Moderation] [Audit]   │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  Users & Roles                                          │
│  [+ Invite User] [Bulk Import]                         │
│  ┌─────────────────────────────────────────────────┐  │
│  │ Name          Email           Role      Status  │  │
│  │ John Doe      john@school     Admin     Active  │  │
│  │ Jane Smith    jane@school     Teacher   Active  │  │
│  │ Bob Johnson   bob@school      Teacher   Pending │  │
│  │ ...                                             │  │
│  └─────────────────────────────────────────────────┘  │
│  [Actions: Edit, Deactivate, Delete]                   │
│                                                         │
│  Pending Invitations (2)                                │
│  • teacher3@school.edu (Sent 2 days ago) [Resend]     │
│  • teacher4@school.edu (Sent 5 days ago) [Revoke]     │
└─────────────────────────────────────────────────────────┘
```

#### Tab 1: Users & Roles
- User list with search and filters
- Invite new users (email + role)
- Bulk import from CSV
- Edit user roles
- Deactivate/Delete users (with confirmation)
- Pending invitations with resend/revoke

#### Tab 2: Approvals
```
┌─────────────────────────────────────────────────────────┐
│  Approval Queue (3 pending)                             │
│  [Filter: All ▼] [Sort: Newest ▼]                      │
│  ┌─────────────────────────────────────────────────┐  │
│  │ Course Publish: "Math 101"                      │  │
│  │ Submitted by: Jane Smith | 2 hours ago         │  │
│  │ [Preview] [Approve] [Reject]                    │  │
│  ├─────────────────────────────────────────────────┤  │
│  │ Voice Clone: "Custom Voice Sample"             │  │
│  │ Submitted by: Bob Johnson | 1 day ago          │  │
│  │ [Listen] [Approve] [Reject]                     │  │
│  ├─────────────────────────────────────────────────┤  │
│  │ Data Export Request: User #1234                │  │
│  │ Submitted by: John Doe | 3 days ago            │  │
│  │ [Review] [Approve] [Reject]                     │  │
│  └─────────────────────────────────────────────────┘  │
│                                                         │
│  Approval History                                       │
│  • Course "Science 101" approved by Admin (1 week ago) │
│  • Avatar "Dr. Lee" rejected by Admin (2 weeks ago)    │
└─────────────────────────────────────────────────────────┘
```

**Approval Actions**:
- One-click approve/reject
- Require comment for rejections
- Preview content before approving
- Audit log all approval decisions

#### Tab 3: Policies
```
┌─────────────────────────────────────────────────────────┐
│  Compliance Settings                                    │
│  ☑ COPPA Mode (Children under 13)                      │
│  ☑ FERPA Mode (Student records)                        │
│  ☑ GDPR Mode (EU data subjects)                        │
│                                                         │
│  Data Retention                                         │
│  Session Recordings: [90 days ▼]                       │
│  Audit Logs: [7 years ▼] (Required for compliance)    │
│  User Data: [365 days ▼]                               │
│                                                         │
│  Content Moderation                                     │
│  ☑ Enable automatic PII detection                      │
│  ☑ Require approval for course publishing              │
│  ☑ Require approval for custom voice clones            │
│  ☐ Require approval for avatar creation                │
│                                                         │
│  Export & Deletion                                      │
│  ☑ Allow users to request data exports                 │
│  ☑ Allow users to request account deletion             │
│  Admin approval required: [Yes ▼]                      │
│                                                         │
│  [Save Changes]                                         │
└─────────────────────────────────────────────────────────┘
```

#### Tab 4: Content Moderation
```
┌─────────────────────────────────────────────────────────┐
│  Flagged Content (2 items)                              │
│  ┌─────────────────────────────────────────────────┐  │
│  │ Course: "History 101" - Lesson 3                │  │
│  │ Flagged: Potential PII detected                 │  │
│  │ Details: Email address found in content         │  │
│  │ [Review] [Approve] [Request Edit]               │  │
│  ├─────────────────────────────────────────────────┤  │
│  │ Avatar Video: "Tutorial #45"                    │  │
│  │ Flagged: Inappropriate content detected         │  │
│  │ Details: Profanity in script                    │  │
│  │ [Review] [Remove] [Contact User]                │  │
│  └─────────────────────────────────────────────────┘  │
│                                                         │
│  Moderation History                                     │
│  • Course "Math 101" cleared (1 week ago)              │
│  • Avatar "Ms. Smith" removed (2 weeks ago)            │
└─────────────────────────────────────────────────────────┘
```

#### Tab 5: Audit Log
```
┌─────────────────────────────────────────────────────────┐
│  Audit Log (Tenant-Scoped)                              │
│  [Filter: All Actions ▼] [Date Range] [Export CSV]    │
│  ┌─────────────────────────────────────────────────┐  │
│  │ Timestamp       User        Action       Resource│  │
│  │ Jan 15 10:30   Admin       Approved     Course  │  │
│  │ Jan 15 10:25   Teacher1    Created      Avatar  │  │
│  │ Jan 15 10:20   Admin       Updated      Policy  │  │
│  │ Jan 15 10:15   Teacher2    Deleted      Lesson  │  │
│  │ Jan 15 10:10   Admin       Exported     Data    │  │
│  │ ...                                             │  │
│  └─────────────────────────────────────────────────┘  │
│  [Load More]                                           │
└─────────────────────────────────────────────────────────┘
```

**Audit Log Features**:
- Filter by action type, user, date range
- Export to CSV for compliance reporting
- Immutable log (no deletion allowed)
- Retention: 7 years (GDPR requirement)

#### UX Notes
- Show badge counts on tabs (e.g., "Approvals (3)")
- Make approval actions fast (one-click when possible)
- Require confirmation for destructive actions
- Provide bulk actions for user management
- Auto-refresh approval queue every 60 seconds

---

### 11. Superadmin Console (Break-Glass)

**URL**: `/superadmin`  
**Authentication**: Required (Superadmin only)  
**Goal**: Emergency access without breaking tenant isolation

#### Access Flow
```
Superadmin logs in
    ↓
Redirected to /superadmin/access-request
    ↓
┌─────────────────────────────────────────┐
│ Break-Glass Access Request              │
│                                         │
│ Reason: [Text area]                     │
│ (Required: Why do you need access?)    │
│                                         │
│ Ticket ID: [___________]                │
│ (Required: Support ticket reference)   │
│                                         │
│ Session Duration: [30 minutes ▼]       │
│                                         │
│ Access Level:                           │
│ ○ Read-Only (Default)                  │
│ ○ Read-Write (Requires approval)       │
│                                         │
│ [Cancel] [Request Access]               │
└─────────────────────────────────────────┘
    ↓
Access granted (logged to audit trail)
    ↓
Redirected to /superadmin/dashboard
```

#### Dashboard Layout
```
┌─────────────────────────────────────────────────────────┐
│ ⚠️  SUPERADMIN MODE ACTIVE                              │
│ Session: Read-Only | Expires in: 25:30 | [End Session] │
├─────────────────────────────────────────────────────────┤
│ [Tenants] [Users] [System] [Audit] [Monitoring]        │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  Tenant Overview                                        │
│  [Search: tenant name, ID, domain]                     │
│  ┌─────────────────────────────────────────────────┐  │
│  │ Tenant         Status    Plan      Users  Usage │  │
│  │ Acme School    Active    Pro       45     78%  │  │
│  │ Beta Univ      Active    Ent       120    45%  │  │
│  │ Gamma Inst     Suspended Starter   12     95%  │  │
│  │ ...                                             │  │
│  └─────────────────────────────────────────────────┘  │
│  [Actions: View Details, Impersonate (Audit), Suspend] │
│                                                         │
│  System Health                                          │
│  ┌─────────────────────────────────────────────────┐  │
│  │ API Response Time:    125ms  ✓ Healthy         │  │
│  │ Database Connections: 45/100 ✓ Healthy         │  │
│  │ S3 Operations:        1.2K/s ✓ Healthy         │  │
│  │ LiveKit Sessions:     23     ✓ Healthy         │  │
│  │ Error Rate:           0.02%  ✓ Healthy         │  │
│  └─────────────────────────────────────────────────┘  │
│                                                         │
│  Recent Alerts                                          │
│  • Tenant "Gamma Inst" approaching storage limit       │
│  • Failed login attempts from IP 192.168.1.1           │
└─────────────────────────────────────────────────────────┘
```

#### Key Features

**Session Management**
- Time-limited sessions (15, 30, 60 minutes)
- Countdown timer always visible
- Auto-logout when session expires
- Require re-authentication for elevated actions

**Tenant Management**
- View all tenants (cross-tenant visibility)
- Search by name, ID, domain
- View tenant details (read-only by default)
- Impersonate tenant (requires reason + audit log)
- Suspend/Unsuspend tenant (requires confirmation)

**System Monitoring**
- Real-time health metrics
- Error rate dashboard
- Resource utilization
- Alert management

**Global Audit Log**
- All superadmin actions logged
- Immutable audit trail
- Export for compliance
- Real-time alerts for suspicious activity

#### Hard UX Rules
1. **Always show warning banner**: "⚠️ SUPERADMIN MODE ACTIVE"
2. **Require reason for every action**: Modal with text area
3. **Default to read-only**: Elevated actions require extra confirmation
4. **Time-limited sessions**: Auto-logout after expiration
5. **Audit everything**: Every click, every view, every action

#### Elevated Action Flow
```
Superadmin clicks [Suspend Tenant]
    ↓
Modal: "Confirm Elevated Action"
┌─────────────────────────────────────────┐
│ ⚠️  This action requires justification  │
│                                         │
│ Action: Suspend Tenant "Acme School"   │
│                                         │
│ Reason: [Text area]                     │
│ (Required: Why is this necessary?)     │
│                                         │
│ Ticket ID: [___________]                │
│                                         │
│ ⚠️  This action will be audited         │
│                                         │
│ [Cancel] [Confirm & Execute]            │
└─────────────────────────────────────────┘
    ↓
Action executed and logged
    ↓
Show success toast with audit log ID
```

#### UX Notes
- Make superadmin mode visually distinct (red/orange theme)
- Show session timer prominently
- Require 2FA for superadmin login
- Log every page view, not just actions
- Provide "View as Tenant" mode (impersonation with audit)
- Send email notification to security team on superadmin login

---

## Responsive Design Requirements

### Breakpoints
- **Mobile**: < 640px
- **Tablet**: 640px - 1024px
- **Desktop**: > 1024px

### Mobile Adaptations
- Collapse navigation to hamburger menu
- Stack dashboard cards vertically
- Hide secondary panels (show as modals)
- Simplify tables (card view)
- Touch-friendly buttons (min 44x44px)

### Tablet Adaptations
- 2-column layouts where appropriate
- Collapsible side panels
- Responsive tables with horizontal scroll

---

## Accessibility Requirements (WCAG 2.1 AA)

### Keyboard Navigation
- All interactive elements accessible via Tab
- Skip navigation links
- Focus indicators visible
- Logical tab order

### Screen Reader Support
- Semantic HTML (nav, main, aside, etc.)
- ARIA labels for icons and buttons
- ARIA live regions for dynamic content
- Alt text for all images

### Color Contrast
- Text: 4.5:1 minimum contrast ratio
- Large text: 3:1 minimum
- Interactive elements: 3:1 minimum
- Don't rely on color alone for information

### Forms
- Labels for all inputs
- Error messages associated with fields
- Required fields indicated
- Validation messages clear and actionable

---

## Performance Requirements

### Page Load
- First Contentful Paint: < 1.5s
- Time to Interactive: < 3.5s
- Largest Contentful Paint: < 2.5s

### Runtime Performance
- 60 FPS animations
- Debounced search inputs (300ms)
- Lazy load images and heavy components
- Virtual scrolling for large lists

### Bundle Size
- Initial bundle: < 200 KB (gzipped)
- Code splitting by route
- Tree shaking for unused code
- Optimize images (WebP, lazy loading)

---

This completes the UI/UX requirements document. All pages follow the enterprise clean design system with tenant isolation, quota enforcement, MCP workflow integration, and GDPR compliance built into every interaction.
