# AI Interactive Tutor - Requirements Specification

## 1. Overview

### 1.1 Feature Description
Production-grade AI interactive tutoring system with real-time voice interaction, photorealistic avatars, and synchronized learning materials. The tutor operates as a LiveKit agent with MCP-orchestrated tools, running inside strict tenant boundaries with comprehensive privacy controls.

### 1.2 User Experience
**Split UI Design:**
- **Left Panel**: Photorealistic AI avatar video with lip-sync and emotion
- **Right Panel**: Dynamic learning surface (slides, animations, whiteboard, quizzes)
- **Voice-First Interaction**: Natural conversation with the AI tutor
- **Synchronized Teaching**: Avatar speech triggers visual highlights and animations

### 1.3 Core Capabilities
1. **Voice-Enabled Interaction**: Natural speech conversation with STT/TTS
2. **Screen Sharing (Privacy-Safe)**: Optional student screen visibility with controls
3. **Tool Integration**: MCP-orchestrated teaching actions (slides, quizzes, hints)
4. **Session Summaries**: Automated reports and practice packs
5. **3D AI Avatar**: Lifelike tutor with lip-sync and emotion
6. **Thinking Cues**: Visual indicators for agent reasoning states
7. **Customizable Learning Surface**: Tenant-configurable right panel modes

---

## 2. User Stories

### 2.1 Student Experience

**US-2.1.1: Natural Voice Conversation**
```
As a student
I want to talk naturally to my AI tutor
So that I can ask questions and get help without typing
```

**Acceptance Criteria:**
- Student can speak freely using microphone
- Tutor responds verbally with helpful tone and pacing
- Student can request "repeat slower", "give hint", "quiz me"
- Voice interaction works with <500ms latency
- Conversation context maintained throughout session

**US-2.1.2: Visual Learning Synchronization**
```
As a student
I want the tutor's explanations to be synchronized with visual aids
So that I can see what the tutor is talking about
```

**Acceptance Criteria:**
- Tutor speech triggers highlights on slides/diagrams
- Pointer/arrow animations follow tutor's explanation
- Step-by-step reveals synchronized with voice
- Student can request "zoom in", "show previous step"
- Visual cues persist until next teaching action

**US-2.1.3: Safe Screen Sharing**
```
As a student
I want to optionally share my screen with the tutor
So that I can get help with my work while maintaining privacy
```

**Acceptance Criteria:**
- Explicit "Tutor can see your screen" indicator always visible
- One-click pause/resume screen sharing
- Option to share: full screen, app-specific, or snapshot mode
- Client-side blur/redact for sensitive regions
- Tenant policy can disable screen share for younger learners

**US-2.1.4: Interactive Practice**
```
As a student
I want the tutor to generate practice problems for me
So that I can reinforce what I've learned
```

**Acceptance Criteria:**
- Tutor can generate practice problems on-demand
- Difficulty adapts to student performance
- Immediate feedback on answers
- Hints available without revealing full solution
- Progress tracked per topic/skill

### 2.2 Parent/Teacher Experience

**US-2.2.1: Session Summaries**
```
As a parent/teacher
I want to receive summaries of tutoring sessions
So that I can track student progress
```

**Acceptance Criteria:**
- End-of-session recap available for download
- Summary includes: topics covered, skill gaps, next steps
- Practice worksheet links included
- No student PII in email body (secure links only)
- Summaries only sent if enabled by tenant admin + consent

**US-2.2.2: Progress Monitoring**
```
As a parent/teacher
I want to see student learning trends over time
So that I can identify areas needing attention
```

**Acceptance Criteria:**
- Dashboard shows session history
- Skill mastery levels visualized
- Time spent per topic tracked
- Engagement metrics (questions asked, practice completed)
- Exportable reports for school records

### 2.3 Tenant Admin Experience

**US-2.3.1: Avatar Management**
```
As a tenant admin
I want to configure AI tutor avatars for my organization
So that students have appropriate, branded tutors
```

**Acceptance Criteria:**
- Upload multiple avatar photos per tenant
- Upload voice samples for voice cloning
- Set active avatar per user or course
- Preview avatar before activation
- Entitlements enforce max_avatars_per_user limits

**US-2.3.2: Privacy Controls**
```
As a tenant admin
I want to configure privacy settings for tutoring sessions
So that I can comply with COPPA/FERPA requirements
```

**Acceptance Criteria:**
- Enable/disable screen sharing per tenant
- Configure age-appropriate vocabulary filters
- Set data retention policies
- Require parental consent for certain features
- Audit log of all privacy-related actions

**US-2.3.3: Content Customization**
```
As a tenant admin
I want to customize the learning surface (right panel)
So that tutoring aligns with our curriculum
```

**Acceptance Criteria:**
- Choose panel modes: slides, animations, whiteboard, quizzes
- Upload custom course materials
- Configure teaching style preferences
- Set difficulty ranges per grade level
- Preview tutor behavior before student access

### 2.4 Superadmin Experience

**US-2.4.1: Cross-Tenant Media Maintenance**
```
As a superadmin
I want to access tenant media for maintenance purposes
So that I can resolve technical issues
```

**Acceptance Criteria:**
- Break-glass access with reason + ticket ID
- Short TTL (1 hour maximum)
- Full audit log of all access
- Cannot modify tenant data without explicit approval
- Access automatically revoked after TTL

---

## 3. Functional Requirements

### 3.1 Voice Interaction Loop

**FR-3.1.1: Speech-to-Text Processing**
- Live audio stream captured from student microphone
- Real-time STT using Deepgram Nova-3
- Tenant-specific vocabulary customization
- Language detection and multi-language support
- Noise cancellation and echo suppression

**FR-3.1.2: Agent Reasoning (MCP Orchestration)**
- Student utterance → MCP Gateway with tenant context
- Tenant Guard validates entitlements and quotas
- Agent selects appropriate teaching action
- Tool calls executed with full audit trail
- Response generated with context awareness

**FR-3.1.3: Text-to-Speech Output**
- Response text → Cartesia Sonic TTS
- Voice cloning using tenant-uploaded samples
- Emotion tags: calm, excited, encouraging
- Phoneme-level lip-sync data generated
- Audio stream synchronized with avatar video

**FR-3.1.4: Visual Synchronization**
- TTS triggers highlight events on right panel
- Slide pointer follows speech timing
- Animations play at appropriate moments
- Whiteboard annotations appear in sync
- Student can pause/replay explanations

### 3.2 Screen Sharing (Privacy-Safe)

**FR-3.2.1: Sharing Modes**
- **Full Screen**: Entire student screen (requires explicit consent)
- **App-Specific**: Only lesson panel/code editor/worksheet
- **Snapshot Mode**: Periodic still frames (lower bandwidth)
- **Structured Events**: Prefer events over pixels when possible

**FR-3.2.2: Privacy Controls**
- Explicit indicator: "Tutor can see your screen" always visible
- One-click pause button (large, accessible)
- Client-side blur/redact for sensitive regions
- Automatic redaction of: email addresses, names, chat windows
- Tenant policy enforcement (can disable entirely)

**FR-3.2.3: AI Vision Processing**
- Prefer structured events: "student clicked Run", "compiler error"
- Use pixel/frame analysis only when needed (diagrams, drawings)
- Extract text from screenshots for context
- Detect student confusion signals (long pauses, repeated errors)
- Privacy-preserving: process locally when possible

### 3.3 MCP Tool Integration

**FR-3.3.1: Learning Tools**
```yaml
open_lesson:
  description: Open a specific lesson slide
  parameters:
    slide_id: string
    transition: fade|slide|zoom
  tenant_scoped: true
  audit: true

play_animation:
  description: Play an interactive animation
  parameters:
    animation_id: string
    speed: 0.5-2.0
    loop: boolean
  tenant_scoped: true
  audit: true

start_quiz:
  description: Start an interactive quiz
  parameters:
    quiz_id: string
    difficulty: easy|medium|hard
    time_limit: integer (seconds)
  tenant_scoped: true
  audit: true
  quota_cost: 1 credit

generate_practice:
  description: Generate practice problems
  parameters:
    level: 1-12 (grade level)
    topic: string
    count: 1-10
    style: multiple_choice|fill_blank|short_answer
  tenant_scoped: true
  audit: true
  quota_cost: 5 credits

hint:
  description: Provide a hint without revealing answer
  parameters:
    step: integer
    style: leading_question|example|visual
  tenant_scoped: true
  audit: true

evaluate_answer:
  description: Evaluate student's answer
  parameters:
    rubric_id: string
    student_response: string
    provide_feedback: boolean
  tenant_scoped: true
  audit: true
```

**FR-3.3.2: Session Support Tools**
```yaml
summarize_session:
  description: Generate session summary
  parameters:
    audience: student|parent|teacher
    include_practice: boolean
  tenant_scoped: true
  audit: true
  quota_cost: 2 credits

create_homework_pack:
  description: Create practice worksheet
  parameters:
    difficulty: easy|medium|hard
    time_budget: integer (minutes)
    topics: array[string]
  tenant_scoped: true
  audit: true
  quota_cost: 10 credits

schedule_next_session:
  description: Schedule follow-up session
  parameters:
    preferred_time: datetime
    duration: integer (minutes)
    focus_topics: array[string]
  tenant_scoped: true
  audit: true
```

**FR-3.3.3: Content Authoring Tools (Admin/Teacher Only)**
```yaml
create_course_module:
  description: Create new course module
  parameters:
    title: string
    grade_level: 1-12
    subject: string
    learning_objectives: array[string]
  role_required: teacher|admin
  tenant_scoped: true
  audit: true

upload_assets:
  description: Upload course assets
  parameters:
    asset_type: photo|voice|video|document
    file_data: binary
    metadata: object
  role_required: teacher|admin
  tenant_scoped: true
  audit: true
  storage_quota: true

approve_publish:
  description: Approve content for publication
  parameters:
    version_id: string
    review_notes: string
  role_required: admin
  tenant_scoped: true
  audit: true
```

**FR-3.3.4: Tool Guardrails**
- **Role-Gated**: Student cannot call admin tools
- **Tenant-Scoped**: Every tool call carries {tenant_id, user_id, session_id}
- **Quota-Enforced**: Tools with quota_cost check entitlements first
- **Audit Everything**: Tool name + args + outcome + request_id logged
- **Fail-Closed**: Any validation failure blocks tool execution

### 3.4 Session Summaries and Reports

**FR-3.4.1: End-of-Session Recap**
- Automatic generation at session end
- Student-facing: topics covered, achievements, next steps
- Parent-facing: progress summary, skill gaps, recommendations
- Teacher-facing: detailed analytics, intervention suggestions
- Download as PDF or view in-app

**FR-3.4.2: Practice Pack Generation**
- Auto-generated based on session content
- Difficulty matched to student performance
- Includes: problems, hints, answer key (teacher only)
- Delivered via secure link with expiring token
- Tracks completion and scores

**FR-3.4.3: Compliance and Privacy**
- No student PII in email body by default
- Secure links with expiring tokens (24-48 hours)
- Opt-in for email delivery (default: download only)
- Tenant policy controls report generation
- FERPA/COPPA compliant data handling

### 3.5 3D AI Avatar

**FR-3.5.1: Avatar Rendering**
- Photorealistic video stream (WebRTC)
- Lip-sync driven from TTS phonemes
- Emotion tags: calm, excited, encouraging, thoughtful
- Smooth transitions between emotional states
- 30 FPS minimum, 60 FPS preferred

**FR-3.5.2: Avatar Customization**
- Multiple avatars per tenant
- Student can select preferred tutor persona
- Avatar appearance: age, gender, ethnicity, style
- Voice characteristics: pitch, speed, accent
- Personality traits: patient, energetic, formal, casual

**FR-3.5.3: Entitlements**
```yaml
max_avatars_per_user: integer (default: 3)
max_photos_per_avatar: integer (default: 5)
max_voices_per_avatar: integer (default: 2)
video_minutes_quota: integer (default: 100/month)
```

**FR-3.5.4: Avatar Studio Integration**
- Upload multiple photos per avatar
- Upload voice samples for cloning
- Preview avatar before activation
- Switch active avatar mid-session
- Tenant-isolated storage: `tenants/{tenant_id}/users/{user_id}/avatars/{avatar_id}/`

### 3.6 Thinking Cues and Visual Indicators

**FR-3.6.1: Agent State Indicators**
- **Listening**: Microphone icon pulsing
- **Thinking**: "Analyzing..." with spinner
- **Tool Execution**: "Building an example..." with progress
- **Speaking**: Avatar active, transcript scrolling
- **Waiting**: "Your turn" prompt

**FR-3.6.2: Progress States**
```yaml
states:
  - analyzing_screen: "Looking at your work..."
  - generating_content: "Creating practice problems..."
  - evaluating_answer: "Checking your answer..."
  - loading_lesson: "Opening lesson materials..."
  - processing_voice: "Listening..."
```

**FR-3.6.3: Audio Cues**
- Subtle "thinking" sound (optional, tenant-configurable)
- Typing sound for text generation (optional)
- Success chime for correct answers
- Gentle error tone for mistakes
- Session start/end sounds

**FR-3.6.4: Never Fake Progress**
- Show real states from tool pipeline
- Accurate time estimates when available
- Cancel button for long operations
- Timeout handling with user notification

### 3.7 Customizable Learning Surface (Right Panel)

**FR-3.7.1: Panel Modes**
```yaml
slides:
  description: PPT-like viewer with pointer and highlights
  features:
    - step_reveal: boolean
    - pointer_sync: boolean
    - zoom_controls: boolean
    - annotation_layer: boolean

animations:
  description: Interactive widgets (Lottie/WebGL/canvas)
  features:
    - tutor_controlled: boolean
    - student_interactive: boolean
    - playback_speed: 0.5-2.0
    - loop_option: boolean

whiteboard:
  description: Draw/annotate with AI highlight layer
  features:
    - tutor_draw: boolean
    - student_draw: boolean
    - ai_highlights: boolean
    - save_snapshot: boolean

quiz:
  description: Interactive assessment interface
  features:
    - multiple_choice: boolean
    - fill_in_blank: boolean
    - drag_and_drop: boolean
    - immediate_feedback: boolean
```

**FR-3.7.2: Tutor Pointing Synchronization**
- "Tutor is pointing here" indicator synced to speech
- Highlight regions on slides/diagrams
- Arrow animations following explanation flow
- Zoom/pan to focus areas
- Persistent until next teaching action

**FR-3.7.3: Student Controls**
```yaml
student_requests:
  - zoom_in: "Zoom in on this part"
  - zoom_out: "Show the whole thing"
  - previous_step: "Go back to the previous step"
  - another_example: "Give me another example"
  - quiz_me: "Quiz me on this topic"
  - slow_down: "Explain that slower"
  - repeat: "Say that again"
```

---

## 4. Non-Functional Requirements

### 4.1 Performance

**NFR-4.1.1: Latency**
- Voice interaction: <500ms end-to-end
- Tool execution: <2s for simple tools, <10s for complex
- Avatar rendering: 30-60 FPS
- Screen sharing: <100ms frame delay
- UI responsiveness: <100ms for all interactions

**NFR-4.1.2: Scalability**
- Support 1000+ concurrent tutoring sessions
- Handle 10,000+ students per tenant
- Process 1M+ tool calls per day
- Store 100TB+ of session recordings

**NFR-4.1.3: Reliability**
- 99.9% uptime for tutoring sessions
- Automatic failover for LiveKit agents
- Graceful degradation (voice-only if video fails)
- Session recovery after network interruption

### 4.2 Security and Privacy

**NFR-4.2.1: Tenant Isolation**
- All media stored with tenant prefix: `tenants/{tenant_id}/`
- Signed URLs minted after: JWT validation + tenant_id match + entitlement check
- No cross-tenant access ever
- Superadmin break-glass with full audit trail

**NFR-4.2.2: Data Protection**
- All PII encrypted at rest (AES-256)
- TLS 1.3 for all network communication
- Screen share data never stored without explicit consent
- Automatic PII redaction in transcripts

**NFR-4.2.3: Compliance**
- COPPA compliant for users under 13
- FERPA compliant for educational records
- GDPR compliant for EU users
- SOC 2 Type II certified infrastructure

**NFR-4.2.4: Access Controls**
- Role-based access control (RBAC)
- Least privilege principle
- Multi-factor authentication for admins
- Session timeout after 2 hours of inactivity

### 4.3 Observability

**NFR-4.3.1: Monitoring**
- Real-time session health metrics
- Tool execution success rates
- Voice interaction latency tracking
- Avatar rendering performance
- Quota usage per tenant

**NFR-4.3.2: Audit Logging**
- All tool calls logged with full context
- Screen sharing events logged
- Privacy control changes logged
- Superadmin access logged
- Retention: 7 years for compliance

**NFR-4.3.3: Alerting**
- Session failures > 1% trigger alert
- Quota exhaustion warnings at 80%
- Privacy violation attempts logged and alerted
- Performance degradation alerts

---

## 5. Technical Constraints

### 5.1 Technology Stack
- **Frontend**: React 19 + TypeScript + LiveKit React SDK
- **Backend**: Python FastAPI + LiveKit Server SDK
- **AI Services**: Gemini 2.0, Deepgram Nova-3, Cartesia Sonic, Hedra
- **Data Storage**: Databricks Delta Lake (NOT PostgreSQL)
- **Media Storage**: S3 with tenant prefixes
- **Real-Time**: LiveKit for WebRTC

### 5.2 MCP Orchestration
- All AI operations MUST go through MCP Control Plane
- Direct API calls to AI services are prohibited
- Tenant Guard validates every request
- Atomic quota reservation before expensive operations
- Fail-closed on any security violation

### 5.3 Entitlements (Stripe-Synced)
```yaml
free_tier:
  max_avatars_per_user: 1
  max_voices_per_avatar: 1
  video_minutes_quota: 30/month
  max_sessions_per_month: 10
  screen_sharing: false

basic_tier:
  max_avatars_per_user: 3
  max_voices_per_avatar: 2
  video_minutes_quota: 100/month
  max_sessions_per_month: 50
  screen_sharing: true

premium_tier:
  max_avatars_per_user: 10
  max_voices_per_avatar: 5
  video_minutes_quota: 500/month
  max_sessions_per_month: unlimited
  screen_sharing: true
  custom_content: true
```

---

## 6. Acceptance Criteria Summary

### 6.1 Core Functionality
- [ ] Student can have natural voice conversation with AI tutor
- [ ] Tutor speech synchronized with visual highlights on right panel
- [ ] Screen sharing works with privacy controls (pause, blur, redact)
- [ ] All MCP tools execute with tenant isolation and audit logging
- [ ] Session summaries generated and delivered securely
- [ ] Multiple avatars per user with voice cloning
- [ ] Thinking cues show real agent states (never fake progress)
- [ ] Right panel supports slides, animations, whiteboard, quizzes

### 6.2 Security and Privacy
- [ ] No cross-tenant media access
- [ ] Superadmin break-glass access fully audited
- [ ] PII automatically redacted in transcripts
- [ ] COPPA/FERPA compliance verified
- [ ] Screen sharing requires explicit consent
- [ ] All tool calls include {tenant_id, user_id, session_id}

### 6.3 Performance
- [ ] Voice interaction latency <500ms
- [ ] Avatar rendering at 30-60 FPS
- [ ] Support 1000+ concurrent sessions
- [ ] 99.9% uptime for tutoring sessions

### 6.4 Entitlements
- [ ] Quota enforcement before tool execution
- [ ] Stripe subscription synced to entitlements
- [ ] Upgrade prompts when quota exceeded
- [ ] Usage tracking per tenant and user

---

## 7. Out of Scope (Future Phases)

- Multi-student group tutoring sessions
- Parent/teacher live observation mode
- AI tutor training on custom datasets
- Offline mode with cached lessons
- Mobile native apps (iOS/Android)
- VR/AR tutoring experiences
- Gamification and achievement badges
- Peer-to-peer student collaboration

---

## 8. Dependencies

### 8.1 External Services
- LiveKit Cloud (or self-hosted)
- Google Gemini API
- Deepgram API
- Cartesia API
- Hedra API
- Stripe API
- AWS S3 + KMS

### 8.2 Internal Services
- MCP Control Plane (to be built)
- Tenant Guard (to be built)
- Avatar Studio (existing)
- Course Generation (existing)
- Databricks Analytics (existing)

### 8.3 Infrastructure
- AWS ECS Fargate
- Databricks Workspace
- Redis Cluster
- CloudFront CDN
- Route53 DNS

---

## 9. Success Metrics

### 9.1 User Engagement
- Average session duration: >20 minutes
- Student return rate: >70% within 7 days
- Questions asked per session: >5
- Practice problems completed: >80%

### 9.2 Learning Outcomes
- Skill mastery improvement: >30% after 5 sessions
- Student satisfaction score: >4.5/5
- Parent satisfaction score: >4.3/5
- Teacher recommendation rate: >85%

### 9.3 Technical Performance
- Session success rate: >99%
- Voice interaction latency: <500ms (p95)
- Tool execution success rate: >99.5%
- Zero cross-tenant data leaks

### 9.4 Business Metrics
- Conversion rate (free → paid): >15%
- Monthly active users: >10,000
- Revenue per user: >$50/month
- Churn rate: <5%/month

---

## 10. Risks and Mitigations

### 10.1 Technical Risks
| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| LiveKit agent crashes | High | Medium | Auto-restart + session recovery |
| Voice latency >1s | High | Low | Multi-region deployment + CDN |
| Screen share privacy leak | Critical | Low | Client-side redaction + audit |
| Quota bypass | High | Low | Atomic reservation + fail-closed |

### 10.2 Compliance Risks
| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| COPPA violation | Critical | Low | Age verification + parental consent |
| FERPA violation | Critical | Low | Data encryption + access controls |
| PII exposure | Critical | Low | Automatic redaction + audit logs |

### 10.3 Business Risks
| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| High AI costs | High | Medium | Quota limits + cost monitoring |
| Low user adoption | High | Medium | User testing + iterative design |
| Competitor feature parity | Medium | High | Continuous innovation + patents |

---

## 11. Next Steps

1. **Design Phase**: Create detailed tool schema (OpenAPI spec)
2. **State Machine**: Define session state transitions
3. **Entitlements Model**: Sync Stripe subscriptions to quotas
4. **Prototype**: Build minimal viable tutor with 3 core tools
5. **User Testing**: Validate UX with 10 students
6. **Production**: Full implementation with all tools and features
