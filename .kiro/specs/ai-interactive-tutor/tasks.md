# Implementation Plan: AI Interactive Tutor

## Overview

This implementation plan breaks down the AI Interactive Tutor feature into discrete, incremental coding tasks. Each task builds on previous work, with no orphaned code. The plan follows the MCP-first architecture with strict tenant isolation and quota enforcement.

**Technology Stack**:
- Backend: Python 3.12 + FastAPI
- Frontend: React 19 + TypeScript + LiveKit React SDK
- Data: Databricks Delta Lake
- Storage: AWS S3 + KMS
- Real-Time: LiveKit Cloud

---

## Tasks

### 1. MCP Control Plane Foundation

- [x] 1.1 Create MCP Gateway service
  - Implement `MCPGateway` class with JWT authentication
  - Add `authenticate()` method to extract tenant context from JWT
  - Add `route_request()` method to route tool calls
  - Add `execute_tool()` method with error handling
  - _Requirements: 3.1, 3.3_

- [ ]* 1.2 Write property test for tenant context extraction
  - **Property 9: Tenant Context Propagation**
  - **Validates: Requirements 3.1**

- [-] 1.3 Create Tenant Guard service
  - Implement `TenantGuard` class with validation logic
  - Add `validate()` method to check tenant status, entitlements, and S3 paths
  - Add `check_quota()` method to verify quota availability
  - Add `check_feature_access()` method for feature flags
  - _Requirements: 3.2, 3.3, S.3_

- [ ]* 1.4 Write property test for fail-closed validation
  - **Property 10: Fail-Closed Validation**
  - **Validates: Requirements 3.3**

- [ ] 1.5 Create Quota Service
  - Implement `QuotaService` class with atomic reservation
  - Add `reserve_quota()` method with database transaction and row locking
  - Add `commit_reservation()` method to mark quota as committed
  - Add `release_reservation()` method to clean up failed reservations
  - Add `get_current_usage()` method for usage queries
  - _Requirements: Q.1, Q.2, Q.3_

- [ ]* 1.6 Write property tests for quota service
  - **Property 4: Atomic Quota Reservation**
  - **Property 5: Reservation Commit on Success**
  - **Property 6: Reservation Release on Failure**
  - **Validates: Requirements Q.1, Q.2, Q.3**

- [ ] 1.7 Create Audit Service
  - Implement `AuditService` class for logging
  - Add `log()` method to write audit events to Databricks
  - Include all required fields: action, resource_type, resource_id, tenant_id, user_id, timestamp
  - _Requirements: 1.4, 3.4_

- [ ]* 1.8 Write property test for audit log completeness
  - **Property 17: Complete Audit Log for Tool Execution**
  - **Validates: Requirements 1.4, 3.4**

### 2. Checkpoint - MCP Foundation Complete

- [ ] 2. Ensure all MCP foundation tests pass
  - Ensure all tests pass, ask the user if questions arise.

### 3. Database Schema and Models

- [ ] 3.1 Create Databricks Delta tables
  - Create `tutoring_sessions` table with partitioning by tenant_id and date
  - Create `avatars` table with tenant_id partitioning
  - Create `session_transcripts` table with tenant_id and session_id partitioning
  - Create `tool_executions` table with tenant_id and date partitioning
  - Create `usage_ledger` table with tenant_id and date partitioning
  - Create `audit_logs` table with tenant_id and date partitioning
  - Apply RLS (Row-Level Security) filters to all tenant-scoped tables
  - _Requirements: S.3_

- [ ]* 3.2 Write property test for data query tenant isolation
  - **Property 2: Data Query Tenant Isolation**
  - **Validates: Requirements S.3**

- [ ] 3.3 Create Pydantic models
  - Create `TenantContext` model with from_jwt() class method
  - Create `SessionCreate`, `SessionResponse`, `SessionEnd` models
  - Create `ToolRequest`, `ToolResponse`, `ErrorInfo` models
  - Create `AvatarCreate`, `AvatarResponse` models
  - _Requirements: 1.1, 2.1, 5.1_

- [ ]* 3.4 Write unit tests for Pydantic models
  - Test JWT parsing and validation
  - Test model serialization/deserialization
  - Test validation errors for invalid input
  - _Requirements: 1.1_

### 4. S3 Media Storage with ABAC

- [ ] 4.1 Create Storage Service
  - Implement `StorageService` class with S3 client
  - Add `assume_role_with_tenant_context()` to get STS credentials with session tags
  - Add `upload_file()` method with tenant prefix validation
  - Add `generate_signed_url()` method with tenant validation
  - Add `delete_file()` method with tenant validation
  - _Requirements: S.1, S.2, S.4_

- [ ]* 4.2 Write property tests for S3 tenant isolation
  - **Property 1: S3 Path Tenant Isolation**
  - **Property 18: Signed URL Validation Before Minting**
  - **Validates: Requirements S.1, S.2**

- [ ] 4.3 Configure KMS encryption
  - Create KMS key for production environment
  - Configure S3 bucket to use SSE-KMS
  - Set up key rotation policy
  - _Requirements: S.4_

- [ ]* 4.4 Write property test for encryption at rest
  - **Property 13: Encryption at Rest**
  - **Validates: Requirements S.4**

### 5. LiveKit Integration - Backend

- [ ] 5.1 Create LiveKit token generation service
  - Implement `LiveKitService` class
  - Add `generate_token()` method with room name format: `t_{tenant_id}__tutor__{session_id}`
  - Add grants for room join, publish, subscribe
  - Set token TTL to 2 hours
  - _Requirements: S.3_

- [ ]* 5.2 Write property test for LiveKit room tenant isolation
  - **Property 3: LiveKit Room Tenant Isolation**
  - **Validates: Requirements S.3**

- [ ] 5.3 Create LiveKit Agent base class
  - Implement `TutorAgent` class with LiveKit Server SDK
  - Add `entrypoint()` method to handle participant connection
  - Add `voice_interaction_loop()` method for main interaction flow
  - Add state management (IDLE, LISTENING, THINKING, ACTING, SPEAKING, WAITING)
  - Add `emit_state_change()` method to send state updates via data channel
  - _Requirements: 1.1, 6.1_

- [ ]* 5.4 Write property test for agent state accuracy
  - **Property 24: Agent State Accuracy**
  - **Validates: Requirements 6.1**

- [ ] 5.5 Integrate Deepgram STT
  - Create `DeepgramSTT` class
  - Add `transcribe()` method using Deepgram Nova-3 model
  - Configure for real-time streaming
  - Add error handling and retry logic
  - _Requirements: 1.2_

- [ ]* 5.6 Write property test for STT transcription
  - **Property 29: STT Transcription Completeness**
  - **Validates: Requirements 1.2**

- [ ] 5.7 Integrate Cartesia TTS
  - Create `CartesiaTTS` class
  - Add `generate()` method to create audio with phoneme timestamps
  - Add `stream()` method to stream audio to LiveKit room
  - Add `emit_phoneme_event()` for lip-sync synchronization
  - _Requirements: 1.3, 5.1_

- [ ]* 5.8 Write property test for lip-sync phoneme matching
  - **Property 21: Avatar Lip-Sync Phoneme Matching**
  - **Validates: Requirements 5.1**

### 6. Checkpoint - LiveKit Backend Complete

- [ ] 6. Ensure all LiveKit backend tests pass
  - Ensure all tests pass, ask the user if questions arise.

### 7. MCP Tools Implementation

- [ ] 7.1 Create base MCPTool class
  - Implement abstract `MCPTool` class
  - Define `name`, `description`, `quota_cost`, `role_required` attributes
  - Define abstract `execute()` method
  - Define `validate_params()` method
  - _Requirements: 3.1, 3.2_

- [ ] 7.2 Implement open_lesson tool
  - Create `OpenLessonTool` class extending `MCPTool`
  - Verify lesson belongs to tenant
  - Emit event to frontend with slide_id and transition
  - _Requirements: 3.1_

- [ ] 7.3 Implement play_animation tool
  - Create `PlayAnimationTool` class extending `MCPTool`
  - Verify animation belongs to tenant
  - Emit event to frontend with animation_id, speed, loop
  - _Requirements: 3.1_

- [ ] 7.4 Implement start_quiz tool
  - Create `StartQuizTool` class extending `MCPTool`
  - Set quota_cost to 1 credit
  - Verify quiz belongs to tenant
  - Emit event to frontend with quiz_id, difficulty, time_limit
  - _Requirements: 3.1, 3.2_

- [ ]* 7.5 Write property test for quota check before execution
  - **Property 7: Quota Check Before Execution**
  - **Validates: Requirements 3.2**

- [ ] 7.6 Implement generate_practice tool
  - Create `GeneratePracticeTool` class extending `MCPTool`
  - Set quota_cost to 5 credits
  - Build prompt from params (level, topic, count, style)
  - Call Gemini 2.0 Flash to generate problems
  - Store problems in database
  - Return problems to agent
  - _Requirements: 3.1, 3.2_

- [ ] 7.7 Implement hint tool
  - Create `HintTool` class extending `MCPTool`
  - Retrieve problem context from database
  - Generate hint via Gemini without revealing answer
  - Return hint to agent
  - _Requirements: 3.1_

- [ ] 7.8 Implement evaluate_answer tool
  - Create `EvaluateAnswerTool` class extending `MCPTool`
  - Set quota_cost to 1 credit
  - Retrieve rubric from database
  - Evaluate student response via Gemini
  - Provide feedback if requested
  - Store evaluation result
  - _Requirements: 3.1, 3.2_

- [ ] 7.9 Implement summarize_session tool
  - Create `SummarizeSessionTool` class extending `MCPTool`
  - Set quota_cost to 2 credits
  - Retrieve session transcript and activities
  - Generate summary via Gemini based on audience (student/parent/teacher)
  - Apply PII redaction to summary
  - Store summary in database
  - _Requirements: 4.1, 4.2_

- [ ]* 7.10 Write property tests for session tools
  - **Property 19: Session Summary Generation**
  - **Property 12: PII Redaction in Summaries**
  - **Validates: Requirements 4.1, 4.2**

- [ ] 7.11 Implement create_homework_pack tool
  - Create `CreateHomeworkPackTool` class extending `MCPTool`
  - Set quota_cost to 10 credits
  - Restrict to teacher/admin roles
  - Generate practice worksheet via Gemini
  - Upload to S3 with tenant prefix
  - Generate signed URL with expiration
  - _Requirements: 4.3_

- [ ]* 7.12 Write property test for summary link expiration
  - **Property 20: Summary Link Expiration**
  - **Validates: Requirements 4.3**

- [ ] 7.13 Implement schedule_next_session tool
  - Create `ScheduleNextSessionTool` class extending `MCPTool`
  - Validate preferred_time is in future
  - Create session record with status='scheduled'
  - Send notification to user
  - _Requirements: 3.1_

- [ ] 7.14 Register all tools in Tool Registry
  - Create `ToolRegistry` class
  - Register all implemented tools
  - Add `get()` method to retrieve tool by name
  - Add `list()` method to list available tools
  - _Requirements: 3.1_

### 8. Checkpoint - MCP Tools Complete

- [ ] 8. Ensure all MCP tool tests pass
  - Ensure all tests pass, ask the user if questions arise.

### 9. PII Detection and Redaction

- [ ] 9.1 Create PII Redactor service
  - Implement `PIIRedactor` class
  - Define regex patterns for email, phone, SSN, credit card
  - Add `redact()` method to replace PII with `[REDACTED_<TYPE>]`
  - Add `detect()` method to find PII without redacting
  - _Requirements: S.5, 4.2_

- [ ]* 9.2 Write property tests for PII redaction
  - **Property 11: PII Redaction in Transcripts**
  - **Property 12: PII Redaction in Summaries**
  - **Validates: Requirements S.5, 4.2**

- [ ] 9.3 Integrate PII redaction in transcript storage
  - Apply redaction before storing transcripts in database
  - Log PII detection events to audit log
  - _Requirements: S.5_

- [ ] 9.4 Integrate PII redaction in summary generation
  - Apply redaction to summary email body
  - Ensure secure links don't contain PII
  - _Requirements: 4.2_

### 10. Session Management API

- [ ] 10.1 Create session endpoints
  - Implement `POST /api/v1/sessions` to create new session
  - Generate LiveKit token with tenant-scoped room name
  - Return session details with livekit_token, livekit_url, livekit_room_name
  - Implement `POST /api/v1/sessions/{session_id}/end` to end session
  - Optionally generate summary based on request params
  - _Requirements: 1.1, 4.1_

- [ ]* 10.2 Write unit tests for session endpoints
  - Test session creation with valid input
  - Test session creation with invalid avatar_id
  - Test session end with summary generation
  - Test session end without summary
  - _Requirements: 1.1_

- [ ] 10.3 Create session state management
  - Implement session state tracking in Redis
  - Store current state, state_entered_at, tool_in_progress
  - Add state transition validation
  - _Requirements: 6.1_

### 11. Frontend - Project Setup

- [ ] 11.1 Set up React project structure
  - Create `src/pages/TutorSessionPage.tsx` main container
  - Create `src/components/tutor/` directory for tutor components
  - Create `src/hooks/` directory for custom hooks
  - Create `src/services/` directory for API clients
  - Install dependencies: livekit-client, livekit-react, xstate
  - _Requirements: 1.1_

- [ ] 11.2 Create API client service
  - Implement `TutorAPIClient` class
  - Add `createSession()` method
  - Add `endSession()` method
  - Add `executeTool()` method
  - Add JWT token management
  - _Requirements: 1.1_

### 12. Frontend - LiveKit Integration

- [ ] 12.1 Create LiveKitManager service
  - Implement `LiveKitManager` class
  - Add `connect()` method to join room
  - Add event handlers for TrackSubscribed, DataReceived, Disconnected
  - Add `handleTrackSubscribed()` to attach audio/video tracks
  - Add `handleDataReceived()` to process agent events
  - _Requirements: 1.1_

- [ ] 12.2 Create useLiveKit hook
  - Implement `useLiveKit()` custom hook
  - Manage room connection state
  - Expose audio/video tracks
  - Expose data channel for events
  - Handle reconnection logic
  - _Requirements: 1.1_

- [ ] 12.3 Create useAgentState hook
  - Implement `useAgentState()` custom hook
  - Subscribe to agent state change events
  - Manage state machine (IDLE, LISTENING, THINKING, ACTING, SPEAKING, WAITING)
  - Expose current state and metadata
  - _Requirements: 6.1_

### 13. Frontend - Avatar Panel (Left Panel)

- [ ] 13.1 Create AvatarPanel component
  - Implement `AvatarPanel` component
  - Render avatar video track using LiveKit VideoTrack component
  - Display agent state indicator
  - Display transcript with auto-scroll
  - Add microphone controls (mute/unmute, push-to-talk)
  - _Requirements: 1.1, 6.1_

- [ ] 13.2 Create AgentStateIndicator component
  - Implement `AgentStateIndicator` component
  - Show different UI for each state (IDLE, LISTENING, THINKING, ACTING, SPEAKING, WAITING)
  - Display progress messages for ACTING state
  - Show spinner for THINKING state
  - Show microphone pulse for LISTENING state
  - _Requirements: 6.1_

- [ ]* 13.3 Write unit tests for AgentStateIndicator
  - Test rendering for each state
  - Test progress message display
  - Test state transitions
  - _Requirements: 6.1_

- [ ] 13.4 Create TranscriptDisplay component
  - Implement `TranscriptDisplay` component
  - Show student and tutor messages
  - Auto-scroll to latest message
  - Highlight current speaking segment
  - _Requirements: 1.1_

- [ ] 13.5 Create MicrophoneControls component
  - Implement `MicrophoneControls` component
  - Add mute/unmute button
  - Add push-to-talk button
  - Show audio level indicator
  - Handle microphone permissions
  - _Requirements: 1.1_

### 14. Frontend - Learning Panel (Right Panel)

- [ ] 14.1 Create LearningPanel component
  - Implement `LearningPanel` component
  - Support multiple modes: slides, animation, whiteboard, quiz
  - Render appropriate sub-component based on mode
  - Handle mode switching
  - _Requirements: 7.1, 7.2_

- [ ] 14.2 Create SlideViewer component
  - Implement `SlideViewer` component
  - Render slide content
  - Apply highlights based on tutor speech
  - Show pointer/arrow animations
  - Support zoom controls
  - _Requirements: 7.1, 7.2_

- [ ]* 14.3 Write property tests for tutor pointing synchronization
  - **Property 22: Tutor Pointing Speech Synchronization**
  - **Property 23: Highlight Application**
  - **Validates: Requirements 7.1, 7.2**

- [ ] 14.3 Create AnimationPlayer component
  - Implement `AnimationPlayer` component
  - Support Lottie animations
  - Control playback speed
  - Support loop option
  - _Requirements: 7.1_

- [ ] 14.4 Create WhiteboardCanvas component
  - Implement `WhiteboardCanvas` component
  - Support tutor drawing layer
  - Support student drawing layer
  - Support AI highlights layer
  - Add save snapshot functionality
  - _Requirements: 7.1_

- [ ] 14.5 Create QuizInterface component
  - Implement `QuizInterface` component
  - Support multiple choice questions
  - Support fill-in-blank questions
  - Show immediate feedback
  - Track answers and score
  - _Requirements: 7.1_

### 15. Frontend - Screen Sharing with Privacy

- [ ] 15.1 Create ScreenShareManager service
  - Implement `ScreenShareManager` class
  - Add `startScreenShare()` method to request screen capture
  - Add `stopScreenShare()` method to end sharing
  - Add `pauseScreenShare()` method for temporary pause
  - Add privacy monitoring with `detectSensitiveContent()`
  - _Requirements: 2.1, 2.3_

- [ ]* 15.2 Write property tests for screen sharing privacy
  - **Property 14: Screen Share Privacy Indicator**
  - **Property 16: Client-Side PII Redaction**
  - **Validates: Requirements 2.1, 2.3**

- [ ] 15.3 Create ScreenShareControls component
  - Implement `ScreenShareControls` component
  - Add start/stop button
  - Add pause/resume button
  - Show privacy indicator when active
  - Show "Tutor can see your screen" message
  - _Requirements: 2.1_

- [ ] 15.4 Create ScreenShareIndicator component
  - Implement `ScreenShareIndicator` component
  - Always visible when screen sharing is active
  - Show eye icon and message
  - Large, accessible pause button
  - _Requirements: 2.1_

- [ ]* 15.5 Write unit test for screen share indicator visibility
  - Test indicator is visible when sharing is active
  - Test indicator is hidden when sharing is inactive
  - Test pause button is clickable
  - _Requirements: 2.1_

- [ ] 15.6 Implement client-side PII redaction
  - Add OCR to extract text from screen frames
  - Detect PII patterns (email, phone, SSN)
  - Blur regions containing PII
  - Log PII detection events
  - _Requirements: 2.3_

### 16. Frontend - Session Controls

- [ ] 16.1 Create SessionControls component
  - Implement `SessionControls` component
  - Add pause/resume button
  - Add end session button
  - Add speed control slider
  - Add volume control slider
  - Add "Need a Hint?" button
  - _Requirements: 1.1_

- [ ]* 16.2 Write unit tests for SessionControls
  - Test pause/resume functionality
  - Test end session confirmation dialog
  - Test speed and volume controls
  - _Requirements: 1.1_

### 17. Frontend - Main Session Page

- [ ] 17.1 Create TutorSessionPage component
  - Implement `TutorSessionPage` main container
  - Integrate AvatarPanel (left) and LearningPanel (right)
  - Add SessionControls at bottom
  - Manage session lifecycle (create, active, ended)
  - Handle LiveKit connection
  - Manage state machine
  - _Requirements: 1.1_

- [ ] 17.2 Add error handling and loading states
  - Show loading spinner during connection
  - Show error messages for connection failures
  - Show quota exceeded prompts
  - Show upgrade prompts when needed
  - _Requirements: 1.1_

- [ ]* 17.3 Write integration test for complete session flow
  - Test session creation
  - Test LiveKit connection
  - Test voice interaction
  - Test tool execution
  - Test session end
  - _Requirements: 1.1_

### 18. Checkpoint - Frontend Complete

- [ ] 18. Ensure all frontend tests pass
  - Ensure all tests pass, ask the user if questions arise.

### 19. Entitlements and Quota Enforcement

- [ ] 19.1 Create entitlements sync service
  - Implement `EntitlementsService` class
  - Add `sync_from_stripe()` method to sync subscription to entitlements
  - Add `get_entitlements()` method with caching
  - Add `check_feature_access()` method
  - _Requirements: 2.4_

- [ ]* 19.2 Write property test for screen share tenant policy
  - **Property 15: Screen Share Tenant Policy Enforcement**
  - **Validates: Requirements 2.4**

- [ ] 19.3 Implement Stripe webhook handler
  - Create endpoint `POST /webhooks/stripe`
  - Handle `customer.subscription.created` event
  - Handle `customer.subscription.updated` event
  - Handle `customer.subscription.deleted` event
  - Sync entitlements on each event
  - _Requirements: 2.4_

- [ ] 19.4 Add quota warning alerts
  - Implement quota monitoring job
  - Check usage at 80%, 90%, 100% thresholds
  - Send notifications to tenant admins
  - Log quota warning events
  - _Requirements: Q.4_

- [ ]* 19.5 Write property test for quota warnings
  - **Property 8: Quota Warning at 80%**
  - **Validates: Requirements Q.4**

### 20. Avatar Management

- [ ] 20.1 Create avatar endpoints
  - Implement `POST /api/v1/avatars` to create avatar
  - Upload photos and voice samples to S3 with tenant prefix
  - Call Hedra API to create character
  - Call Cartesia API to clone voice
  - Store avatar metadata in database
  - Implement `GET /api/v1/avatars/{avatar_id}` to retrieve avatar
  - _Requirements: 5.3_

- [ ]* 20.2 Write property test for avatar S3 path isolation
  - **Property 1: S3 Path Tenant Isolation** (already tested, but verify for avatars)
  - **Validates: Requirements 5.3**

- [ ] 20.3 Create avatar management UI
  - Create `AvatarManagementPage` component
  - Add avatar creation form with photo/voice upload
  - Add avatar list with preview
  - Add avatar activation/deactivation
  - Add avatar deletion
  - _Requirements: 5.1_

### 21. Performance Optimization

- [ ] 21.1 Add Redis caching
  - Cache entitlements (TTL: 5 minutes)
  - Cache user profiles (TTL: 10 minutes)
  - Cache avatar metadata (TTL: 1 hour)
  - Implement cache invalidation on updates
  - _Requirements: P.1_

- [ ] 21.2 Optimize database queries
  - Add indexes on tenant_id, status, started_at
  - Use partition pruning in queries
  - Use covering indexes where possible
  - Implement connection pooling
  - _Requirements: P.2_

- [ ] 21.3 Configure CloudFront CDN
  - Set up CloudFront distribution for S3 media
  - Configure signed URLs with 1-hour expiration
  - Enable gzip/brotli compression
  - Set up cache invalidation
  - _Requirements: P.1_

- [ ]* 21.4 Write property tests for performance
  - **Property 26: Voice Interaction Latency**
  - **Property 27: Simple Tool Execution Time**
  - **Property 28: Avatar Rendering Frame Rate**
  - **Validates: Requirements P.1, P.2, P.3**

### 22. Monitoring and Observability

- [ ] 22.1 Add Prometheus metrics
  - Instrument session metrics (created, duration, ended)
  - Instrument tool metrics (execution count, duration, errors)
  - Instrument voice metrics (latency, quality)
  - Instrument quota metrics (usage ratio, exceeded count)
  - Instrument security metrics (tenant guard blocked, PII detected)
  - _Requirements: 1.1_

- [ ] 22.2 Configure structured logging
  - Set up structlog for JSON logging
  - Log all important events (session created, tool executed, errors)
  - Include tenant_id, user_id, session_id in all logs
  - Configure log levels (INFO, WARNING, ERROR, CRITICAL)
  - _Requirements: 1.4_

- [ ] 22.3 Set up distributed tracing
  - Integrate OpenTelemetry
  - Trace tool execution flow
  - Trace database queries
  - Trace external API calls
  - _Requirements: 1.1_

- [ ] 22.4 Configure alerting
  - Set up PagerDuty for critical alerts
  - Set up Slack for warning alerts
  - Configure alert rules (error rate, latency, quota sync failures)
  - _Requirements: 1.1_

### 23. Security Hardening

- [ ] 23.1 Add rate limiting
  - Implement rate limiting per tenant
  - Implement rate limiting per IP
  - Configure limits: 100 requests/minute per tenant, 1000 requests/minute per IP
  - Return 429 status code when exceeded
  - _Requirements: S.3_

- [ ] 23.2 Add input validation
  - Validate all API request parameters
  - Sanitize user input to prevent XSS
  - Validate S3 paths to prevent path traversal
  - Validate JWT tokens on every request
  - _Requirements: S.3_

- [ ] 23.3 Configure CORS
  - Set allowed origins to frontend domain only
  - Set allowed methods: GET, POST, PUT, DELETE
  - Set allowed headers: Authorization, Content-Type
  - Enable credentials
  - _Requirements: S.3_

- [ ] 23.4 Add security headers
  - Set Content-Security-Policy
  - Set X-Frame-Options: DENY
  - Set X-Content-Type-Options: nosniff
  - Set Strict-Transport-Security
  - _Requirements: S.3_

### 24. Final Integration and Testing

- [ ] 24.1 End-to-end integration test
  - Test complete flow: create session → voice interaction → tool execution → end session
  - Test screen sharing with privacy controls
  - Test quota enforcement and warnings
  - Test error handling and recovery
  - _Requirements: 1.1_

- [ ] 24.2 Security testing
  - Test cross-tenant access attempts (should be blocked)
  - Test quota bypass attempts (should be blocked)
  - Test S3 path traversal attempts (should be blocked)
  - Test JWT token manipulation (should be rejected)
  - _Requirements: S.3_

- [ ] 24.3 Performance testing
  - Load test with 100 concurrent sessions
  - Measure voice interaction latency (target: <500ms p95)
  - Measure tool execution time (target: <2s for simple tools)
  - Measure avatar rendering frame rate (target: 30-60 FPS)
  - _Requirements: P.1, P.2, P.3_

- [ ] 24.4 User acceptance testing
  - Test with real students and tutors
  - Gather feedback on UX and performance
  - Identify and fix usability issues
  - _Requirements: 1.1_

### 25. Final Checkpoint - All Tests Pass

- [ ] 25. Ensure all tests pass and system is production-ready
  - Ensure all tests pass, ask the user if questions arise.

---

## Notes

- Tasks marked with `*` are optional property-based tests and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties
- Unit tests validate specific examples and edge cases
- Integration tests validate end-to-end flows
- Security tests validate tenant isolation and access controls
- Performance tests validate latency and throughput requirements

