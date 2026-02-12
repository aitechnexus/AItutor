# AI Interactive Tutor - Design Document

## 1. Overview

### 1.1 System Purpose

The AI Interactive Tutor is a production-grade, real-time voice-enabled tutoring system that combines photorealistic AI avatars with synchronized learning materials. The system operates as a LiveKit agent with MCP-orchestrated tools, running within strict tenant boundaries with comprehensive privacy controls.

### 1.2 Key Design Principles

1. **MCP-First Architecture**: All AI operations flow through the MCP Control Plane
2. **Tenant Isolation**: Hard boundaries enforced at every layer (data, media, compute)
3. **Fail-Closed Security**: Any validation failure blocks execution
4. **Real-Time Performance**: <500ms voice interaction latency
5. **Privacy by Design**: Explicit consent, client-side redaction, audit everything
6. **Quota Enforcement**: Atomic reservation before expensive operations

### 1.3 Technology Stack

**Frontend**:
- React 19 + TypeScript
- LiveKit React SDK for WebRTC
- TailwindCSS for styling
- XState for state machine management

**Backend**:
- Python 3.12 + FastAPI
- LiveKit Server SDK
- Pydantic for validation
- SQLAlchemy for ORM (Databricks connector)

**AI Services** (via MCP):
- Google Gemini 2.0 Flash (reasoning)
- Deepgram Nova-3 (STT)
- Cartesia Sonic (TTS with lip-sync)
- Hedra (avatar video generation)

**Data & Storage**:
- Databricks Delta Lake (metadata, analytics)
- AWS S3 + KMS (media storage)
- Redis (session state, caching)

**Real-Time Communication**:
- LiveKit Cloud (WebRTC infrastructure)
- WebSocket (state synchronization)

---

## 2. Architecture

### 2.1 System Architecture Diagram

```mermaid
graph TB
    subgraph "Client Layer"
        Browser[Browser/React App]
        LKClient[LiveKit Client SDK]
    end
    
    subgraph "API Gateway Layer"
        FastAPI[FastAPI Server]
        Auth[JWT Auth Middleware]
        TenantMW[Tenant Context Middleware]
    end
    
    subgraph "MCP Control Plane"
        MCPGateway[MCP Gateway]
        TenantGuard[Tenant Guard]
        QuotaService[Quota Service]
        ToolRegistry[Tool Registry]
    end
    
    subgraph "LiveKit Layer"
        LKServer[LiveKit Server]
        LKAgent[LiveKit Agent<br/>Python]
        AgentOrchestrator[Agent Orchestrator]
    end
    
    subgraph "MCP Tools"
        LearningTools[Learning Tools<br/>open_lesson, play_animation<br/>start_quiz, generate_practice]
        SessionTools[Session Tools<br/>summarize_session<br/>create_homework_pack]
        ContentTools[Content Authoring<br/>create_course_module<br/>upload_assets]
    end
    
    subgraph "AI Services"
        Gemini[Google Gemini 2.0]
        Deepgram[Deepgram Nova-3<br/>STT]
        Cartesia[Cartesia Sonic<br/>TTS + Lip-Sync]
        Hedra[Hedra<br/>Avatar Video Gen]
    end
    
    subgraph "Data Layer"
        Databricks[(Databricks<br/>Delta Lake)]
        S3[(AWS S3<br/>+ KMS)]
        Redis[(Redis<br/>Cache)]
    end
    
    Browser -->|HTTPS| FastAPI
    Browser <-->|WebRTC| LKClient
    LKClient <-->|Media Streams| LKServer
    
    FastAPI --> Auth
    Auth --> TenantMW
    TenantMW --> MCPGateway
    
    MCPGateway --> TenantGuard
    TenantGuard --> QuotaService
    TenantGuard --> ToolRegistry
    
    LKServer <--> LKAgent
    LKAgent --> AgentOrchestrator
    AgentOrchestrator --> MCPGateway
    
    ToolRegistry --> LearningTools
    ToolRegistry --> SessionTools
    ToolRegistry --> ContentTools
    
    LearningTools --> Gemini
    LearningTools --> Databricks
    
    SessionTools --> Gemini
    SessionTools --> S3
    
    LKAgent --> Deepgram
    LKAgent --> Cartesia
    
    ContentTools --> Hedra
    ContentTools --> S3
    
    MCPGateway --> Databricks
    MCPGateway --> Redis
    QuotaService --> Databricks
```

### 2.2 Request Flow: Voice Interaction

```mermaid
sequenceDiagram
    participant Student
    participant Browser
    participant LiveKit
    participant Agent
    participant MCP
    participant TenantGuard
    participant Tool
    participant Gemini
    participant TTS
    
    Student->>Browser: Speaks into microphone
    Browser->>LiveKit: Audio stream (WebRTC)
    LiveKit->>Agent: Audio data
    Agent->>Agent: STT (Deepgram)
    Agent->>MCP: Request with tenant context
    MCP->>TenantGuard: Validate tenant + entitlements
    TenantGuard->>TenantGuard: Check quota
    TenantGuard-->>MCP: Approved
    MCP->>Tool: Execute tool (e.g., generate_practice)
    Tool->>Gemini: Generate content
    Gemini-->>Tool: Practice problems
    Tool-->>MCP: Tool result
    MCP->>MCP: Reserve quota
    MCP-->>Agent: Response + tool result
    Agent->>TTS: Generate speech (Cartesia)
    TTS-->>Agent: Audio + phonemes
    Agent->>LiveKit: Audio stream + metadata
    LiveKit->>Browser: Audio + sync events
    Browser->>Student: Hears tutor + sees highlights
```

### 2.3 Component Interaction: Session Lifecycle

```mermaid
stateDiagram-v2
    [*] --> SessionCreated: Student clicks "Start Session"
    SessionCreated --> LiveKitConnecting: Generate LiveKit token
    LiveKitConnecting --> AgentJoining: WebRTC connected
    AgentJoining --> Idle: Agent ready
    
    Idle --> Listening: Voice activity detected
    Listening --> Thinking: Speech ends
    Thinking --> Acting: Tool selected
    Acting --> Speaking: Tool complete
    Speaking --> Waiting: Speech ends
    Waiting --> Listening: Student speaks
    Waiting --> Idle: Timeout (60s)
    
    Idle --> SessionEnding: Student clicks "End"
    Listening --> SessionEnding: Student clicks "End"
    Thinking --> SessionEnding: Student clicks "End"
    Acting --> SessionEnding: Student clicks "End"
    Speaking --> SessionEnding: Student clicks "End"
    Waiting --> SessionEnding: Student clicks "End"
    
    SessionEnding --> [*]: Cleanup complete
```

---

## 3. Components and Interfaces

### 3.1 Frontend Components

#### 3.1.1 TutorSessionPage (Main Container)

**Responsibilities**:
- Manage session lifecycle
- Coordinate left/right panel communication
- Handle LiveKit connection
- Manage state machine

**Props**:
```typescript
interface TutorSessionPageProps {
  sessionId: string;
  courseId?: string;
  initialTopic?: string;
}
```

**State**:
```typescript
interface SessionState {
  status: 'connecting' | 'active' | 'paused' | 'ended';
  agentState: AgentState;
  liveKitRoom: Room | null;
  transcript: TranscriptEntry[];
  rightPanelMode: 'slides' | 'animation' | 'whiteboard' | 'quiz';
  rightPanelContent: any;
}
```

#### 3.1.2 AvatarPanel (Left Panel)

**Responsibilities**:
- Render avatar video stream
- Display agent state indicators
- Show transcript
- Handle microphone controls

**Components**:
```typescript
<AvatarPanel>
  <VideoTrack track={avatarVideoTrack} />
  <AgentStateIndicator state={agentState} />
  <TranscriptDisplay entries={transcript} />
  <MicrophoneControls 
    onStartSpeaking={handleStartSpeaking}
    onStopSpeaking={handleStopSpeaking}
    isMuted={isMuted}
  />
  <ScreenShareControls
    isSharing={isScreenSharing}
    onToggle={handleToggleScreenShare}
  />
</AvatarPanel>
```

#### 3.1.3 LearningPanel (Right Panel)

**Responsibilities**:
- Render dynamic learning content
- Handle synchronized highlights
- Support multiple modes (slides, animation, whiteboard, quiz)
- Process tutor pointing events

**Mode Components**:
```typescript
<LearningPanel mode={rightPanelMode}>
  {mode === 'slides' && (
    <SlideViewer
      slideId={currentSlideId}
      highlights={currentHighlights}
      pointerPosition={pointerPosition}
    />
  )}
  {mode === 'animation' && (
    <AnimationPlayer
      animationId={currentAnimationId}
      speed={playbackSpeed}
      loop={shouldLoop}
    />
  )}
  {mode === 'whiteboard' && (
    <WhiteboardCanvas
      tutorDrawing={tutorDrawing}
      studentDrawing={studentDrawing}
      aiHighlights={aiHighlights}
    />
  )}
  {mode === 'quiz' && (
    <QuizInterface
      questions={quizQuestions}
      onAnswer={handleAnswer}
      showFeedback={showFeedback}
    />
  )}
</LearningPanel>
```

#### 3.1.4 SessionControls

**Responsibilities**:
- Pause/resume session
- End session
- Adjust settings (speed, volume)
- Request help/hints

**Interface**:
```typescript
<SessionControls>
  <Button onClick={handlePause}>Pause</Button>
  <Button onClick={handleEnd}>End Session</Button>
  <SpeedControl value={speed} onChange={setSpeed} />
  <VolumeControl value={volume} onChange={setVolume} />
  <Button onClick={handleRequestHint}>Need a Hint?</Button>
</SessionControls>
```

### 3.2 Backend Components

#### 3.2.1 MCP Gateway

**Responsibilities**:
- Authenticate requests (JWT validation)
- Extract tenant context
- Route to Tenant Guard
- Execute tools
- Audit log all operations

**Interface**:
```python
class MCPGateway:
    async def authenticate(self, request: Request) -> TenantContext:
        """Extract and validate tenant context from JWT"""
        
    async def route_request(
        self,
        context: TenantContext,
        tool_name: str,
        params: dict
    ) -> ToolResponse:
        """Route request through Tenant Guard to tool execution"""
        
    async def execute_tool(
        self,
        context: TenantContext,
        tool: MCPTool,
        params: dict
    ) -> ToolResponse:
        """Execute tool with quota enforcement and audit logging"""
```

#### 3.2.2 Tenant Guard

**Responsibilities**:
- Verify tenant exists and is active
- Check entitlements
- Enforce S3 path restrictions
- Validate role-based access
- Audit security events

**Interface**:
```python
class TenantGuard:
    async def validate(
        self,
        context: TenantContext,
        tool_name: str,
        params: dict
    ) -> ValidationResult:
        """Enforce tenant isolation and entitlements"""
        
    async def check_quota(
        self,
        tenant_id: UUID,
        resource_type: str,
        amount: int
    ) -> bool:
        """Check if tenant has sufficient quota"""
        
    async def check_feature_access(
        self,
        tenant_id: UUID,
        feature: str
    ) -> bool:
        """Check if tenant has access to feature"""
```

#### 3.2.3 LiveKit Agent

**Responsibilities**:
- Handle WebRTC media streams
- Process STT (Deepgram)
- Generate TTS (Cartesia)
- Orchestrate tool calls via MCP
- Manage session state

**Interface**:
```python
class TutorAgent:
    async def on_participant_connected(self, participant: Participant):
        """Handle student joining session"""
        
    async def on_audio_received(self, audio_frame: AudioFrame):
        """Process student speech"""
        
    async def process_utterance(self, text: str) -> AgentResponse:
        """Process student utterance and decide action"""
        
    async def execute_teaching_action(
        self,
        action: TeachingAction
    ) -> ActionResult:
        """Execute teaching action via MCP tools"""
        
    async def speak(self, text: str, emotion: str = "calm"):
        """Generate and stream TTS audio"""
```

#### 3.2.4 Quota Service

**Responsibilities**:
- Atomic quota reservation
- Commit/release reservations
- Track usage
- Calculate remaining quota

**Interface**:
```python
class QuotaService:
    async def reserve_quota(
        self,
        tenant_id: UUID,
        resource_type: str,
        amount: int
    ) -> Optional[UUID]:
        """Atomically reserve quota (race-safe)"""
        
    async def commit_reservation(self, reservation_id: UUID):
        """Commit reserved quota after successful operation"""
        
    async def release_reservation(self, reservation_id: UUID):
        """Release reserved quota after failed operation"""
        
    async def get_current_usage(
        self,
        tenant_id: UUID,
        resource_type: str
    ) -> int:
        """Get current usage for billing period"""
```

### 3.3 MCP Tools

#### 3.3.1 Learning Tools

**open_lesson**:
```python
class OpenLessonTool(MCPTool):
    name = "open_lesson"
    description = "Open a specific lesson slide"
    
    async def execute(
        self,
        context: TenantContext,
        params: OpenLessonParams
    ) -> ToolResult:
        # Verify lesson belongs to tenant
        lesson = await self.db.query("""
            SELECT * FROM lessons
            WHERE id = ? AND tenant_id = ?
        """, [params.slide_id, str(context.tenant_id)])
        
        if not lesson:
            raise PermissionDenied("Lesson not found")
        
        # Emit event to frontend
        await self.emit_event({
            "type": "open_lesson",
            "slide_id": params.slide_id,
            "transition": params.transition
        })
        
        return ToolResult(success=True)
```

**generate_practice**:
```python
class GeneratePracticeTool(MCPTool):
    name = "generate_practice"
    description = "Generate practice problems"
    quota_cost = {"credits": 5}
    
    async def execute(
        self,
        context: TenantContext,
        params: GeneratePracticeParams
    ) -> ToolResult:
        # Reserve quota
        reservation_id = await self.quota_service.reserve_quota(
            context.tenant_id, "credits", 5
        )
        if not reservation_id:
            raise QuotaExceededError("Insufficient credits")
        
        try:
            # Generate problems via Gemini
            problems = await self.gemini_client.generate(
                prompt=self.build_prompt(params),
                model="gemini-2.0-flash"
            )
            
            # Store in database
            await self.db.execute("""
                INSERT INTO practice_problems
                (id, tenant_id, user_id, session_id, level, topic, problems)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, [
                str(uuid4()),
                str(context.tenant_id),
                str(context.user_id),
                str(context.session_id),
                params.level,
                params.topic,
                json.dumps(problems)
            ])
            
            # Commit reservation
            await self.quota_service.commit_reservation(reservation_id)
            
            return ToolResult(success=True, data=problems)
            
        except Exception as e:
            # Release reservation on failure
            await self.quota_service.release_reservation(reservation_id)
            raise
```

#### 3.3.2 Session Tools

**summarize_session**:
```python
class SummarizeSessionTool(MCPTool):
    name = "summarize_session"
    description = "Generate session summary"
    quota_cost = {"credits": 2}
    
    async def execute(
        self,
        context: TenantContext,
        params: SummarizeSessionParams
    ) -> ToolResult:
        # Get session transcript and activities
        session_data = await self.get_session_data(context.session_id)
        
        # Generate summary via Gemini
        summary = await self.gemini_client.generate(
            prompt=self.build_summary_prompt(
                session_data,
                params.audience
            ),
            model="gemini-2.0-flash"
        )
        
        # Store summary
        await self.db.execute("""
            INSERT INTO session_summaries
            (id, session_id, tenant_id, audience, content, created_at)
            VALUES (?, ?, ?, ?, ?, current_timestamp())
        """, [
            str(uuid4()),
            str(context.session_id),
            str(context.tenant_id),
            params.audience,
            summary
        ])
        
        return ToolResult(success=True, data=summary)
```

---

## 4. Data Models

### 4.1 Database Schema (Databricks Delta Lake)

#### 4.1.1 Sessions Table

```sql
CREATE TABLE momteach_platform.production.tutoring_sessions (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    user_id STRING NOT NULL,
    course_id STRING,
    status STRING NOT NULL, -- active, paused, ended
    started_at TIMESTAMP NOT NULL,
    ended_at TIMESTAMP,
    duration_minutes INT,
    livekit_room_name STRING,
    livekit_session_id STRING,
    metadata JSON,
    created_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id, DATE(started_at));

-- RLS enforcement
ALTER TABLE momteach_platform.production.tutoring_sessions
SET ROW FILTER tenant_filter(tenant_id);
```

#### 4.1.2 Avatars Table

```sql
CREATE TABLE momteach_platform.production.avatars (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    user_id STRING NOT NULL,
    name STRING NOT NULL,
    character_id STRING, -- Hedra character ID
    voice_id STRING, -- Cartesia voice ID
    is_active BOOLEAN DEFAULT true,
    metadata JSON,
    created_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id);

ALTER TABLE momteach_platform.production.avatars
SET ROW FILTER tenant_filter(tenant_id);
```

#### 4.1.3 Session Transcripts Table

```sql
CREATE TABLE momteach_platform.production.session_transcripts (
    id STRING PRIMARY KEY,
    session_id STRING NOT NULL,
    tenant_id STRING NOT NULL,
    speaker STRING NOT NULL, -- student, tutor
    text STRING NOT NULL,
    timestamp_ms BIGINT NOT NULL,
    confidence DOUBLE,
    metadata JSON,
    recorded_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id, session_id);

ALTER TABLE momteach_platform.production.session_transcripts
SET ROW FILTER tenant_filter(tenant_id);
```

#### 4.1.4 Tool Executions Table

```sql
CREATE TABLE momteach_platform.production.tool_executions (
    id STRING PRIMARY KEY,
    session_id STRING NOT NULL,
    tenant_id STRING NOT NULL,
    user_id STRING NOT NULL,
    tool_name STRING NOT NULL,
    params JSON NOT NULL,
    result JSON,
    status STRING NOT NULL, -- success, error
    error_message STRING,
    duration_ms INT,
    quota_cost JSON,
    executed_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id, DATE(executed_at));

ALTER TABLE momteach_platform.production.tool_executions
SET ROW FILTER tenant_filter(tenant_id);
```

#### 4.1.5 Usage Ledger Table

```sql
CREATE TABLE momteach_platform.production.usage_ledger (
    id STRING PRIMARY KEY,
    tenant_id STRING NOT NULL,
    user_id STRING,
    session_id STRING,
    feature STRING NOT NULL, -- credits, video_minutes, storage_gb
    units DOUBLE NOT NULL,
    status STRING NOT NULL, -- reserved, committed, refunded
    metadata JSON,
    recorded_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id, DATE(recorded_at));

CREATE INDEX idx_usage_tenant_feature 
ON momteach_platform.production.usage_ledger (tenant_id, feature, recorded_at);
```

### 4.2 API Models (Pydantic)

#### 4.2.1 Session Models

```python
class SessionCreate(BaseModel):
    course_id: Optional[UUID] = None
    initial_topic: Optional[str] = None
    avatar_id: UUID

class SessionResponse(BaseModel):
    id: UUID
    tenant_id: UUID
    user_id: UUID
    status: str
    livekit_token: str
    livekit_url: str
    livekit_room_name: str
    avatar: AvatarResponse
    started_at: datetime

class SessionEnd(BaseModel):
    session_id: UUID
    generate_summary: bool = True
    summary_audience: str = "student"
```

#### 4.2.2 Tool Models

```python
class ToolRequest(BaseModel):
    tool_name: str
    params: dict
    session_id: UUID

class ToolResponse(BaseModel):
    status: str  # success, error
    request_id: UUID
    result: Optional[dict] = None
    error: Optional[ErrorInfo] = None

class ErrorInfo(BaseModel):
    code: str
    message: str
    retry_allowed: bool
```

#### 4.2.3 Tenant Context

```python
class TenantContext(BaseModel):
    tenant_id: UUID
    user_id: UUID
    session_id: Optional[UUID] = None
    role: str  # student, teacher, admin, superadmin
    session_tags: dict = Field(default_factory=dict)
    
    @classmethod
    def from_jwt(cls, token: str) -> "TenantContext":
        """Extract tenant context from JWT token"""
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return cls(
            tenant_id=UUID(payload["tenant_id"]),
            user_id=UUID(payload["user_id"]),
            role=payload["role"],
            session_tags={"TenantId": payload["tenant_id"]}
        )
```

---

## 5. API Specifications

### 5.1 Session Management API

#### POST /api/v1/sessions

**Create new tutoring session**

Request:
```json
{
  "course_id": "uuid",
  "initial_topic": "Fractions",
  "avatar_id": "uuid"
}
```

Response:
```json
{
  "id": "uuid",
  "tenant_id": "uuid",
  "user_id": "uuid",
  "status": "active",
  "livekit_token": "jwt_token",
  "livekit_url": "wss://livekit.momteach.ai",
  "livekit_room_name": "t_<tenant_id>__tutor__<session_id>",
  "avatar": {
    "id": "uuid",
    "name": "Ms. Johnson",
    "character_id": "hedra_char_id",
    "voice_id": "cartesia_voice_id"
  },
  "started_at": "2024-01-15T10:30:00Z"
}
```

#### POST /api/v1/sessions/{session_id}/end

**End tutoring session**

Request:
```json
{
  "generate_summary": true,
  "summary_audience": "student"
}
```

Response:
```json
{
  "session_id": "uuid",
  "status": "ended",
  "duration_minutes": 45,
  "summary_url": "https://api.momteach.ai/summaries/<uuid>",
  "ended_at": "2024-01-15T11:15:00Z"
}
```

### 5.2 MCP Tools API

#### POST /api/v1/mcp/tools/execute

**Execute MCP tool**

Request:
```json
{
  "tool_name": "generate_practice",
  "params": {
    "level": 5,
    "topic": "fractions",
    "count": 5,
    "style": "multiple_choice"
  },
  "session_id": "uuid"
}
```

Response:
```json
{
  "status": "success",
  "request_id": "uuid",
  "result": {
    "problems": [
      {
        "id": "uuid",
        "question": "What is 1/2 + 1/4?",
        "options": ["1/6", "3/4", "2/6", "1/8"],
        "correct_answer": "3/4"
      }
    ]
  }
}
```

### 5.3 Avatar Management API

#### POST /api/v1/avatars

**Create new avatar**

Request (multipart/form-data):
```
name: "Ms. Johnson"
photos: [file1.jpg, file2.jpg, file3.jpg]
voice_sample: voice.mp3
```

Response:
```json
{
  "id": "uuid",
  "tenant_id": "uuid",
  "user_id": "uuid",
  "name": "Ms. Johnson",
  "status": "processing",
  "estimated_completion": "2024-01-15T10:45:00Z"
}
```

#### GET /api/v1/avatars/{avatar_id}

**Get avatar details**

Response:
```json
{
  "id": "uuid",
  "name": "Ms. Johnson",
  "status": "active",
  "character_id": "hedra_char_id",
  "voice_id": "cartesia_voice_id",
  "preview_video_url": "https://cdn.momteach.ai/...",
  "created_at": "2024-01-15T10:00:00Z"
}
```

---

## 6. Security Architecture

### 6.1 Tenant Isolation

#### 6.1.1 Data Layer Isolation

**Databricks Unity Catalog RLS**:
```sql
-- Row-level security function
CREATE OR REPLACE FUNCTION tenant_filter(tenant_id STRING)
RETURNS BOOLEAN
RETURN current_user() = 'superadmin' OR 
       session_user_tenant_id() = tenant_id;

-- Applied to all tenant-scoped tables
ALTER TABLE tutoring_sessions SET ROW FILTER tenant_filter(tenant_id);
ALTER TABLE avatars SET ROW FILTER tenant_filter(tenant_id);
ALTER TABLE session_transcripts SET ROW FILTER tenant_filter(tenant_id);
```

**Query Enforcement**:
- Every query MUST include `WHERE tenant_id = ?`
- RLS provides defense-in-depth
- Superadmin access requires explicit role

#### 6.1.2 Media Layer Isolation (S3 + ABAC)

**S3 Path Structure**:
```
momteach-platform-media/
└── tenants/{tenant_id}/
    ├── users/{user_id}/
    │   └── avatars/{avatar_id}/
    │       ├── photos/
    │       ├── voices/
    │       └── videos/
    └── sessions/{session_id}/
        ├── recordings/
        └── summaries/
```

**IAM Policy (ABAC)**:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject"],
      "Resource": "arn:aws:s3:::momteach-platform-media/tenants/${aws:PrincipalTag/TenantId}/*",
      "Condition": {
        "StringEquals": {
          "s3:ExistingObjectTag/TenantId": "${aws:PrincipalTag/TenantId}"
        }
      }
    }
  ]
}
```

**STS Session Tags**:
```python
async def assume_role_with_tenant_context(context: TenantContext):
    """Assume role with tenant session tags"""
    sts_session = await sts_client.assume_role(
        RoleArn=APP_ROLE_ARN,
        RoleSessionName=f"tenant_{context.tenant_id}",
        Tags=[
            {"Key": "TenantId", "Value": str(context.tenant_id)},
            {"Key": "UserId", "Value": str(context.user_id)}
        ]
    )
    return sts_session["Credentials"]
```

#### 6.1.3 Compute Layer Isolation (LiveKit)

**Room Naming Convention**:
```
t_{tenant_id}__tutor__{session_id}
```

**LiveKit Token Generation**:
```python
async def generate_livekit_token(context: TenantContext, session_id: UUID):
    """Generate LiveKit token with room locking"""
    room_name = f"t_{context.tenant_id}__tutor__{session_id}"
    
    token = AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
    token.with_identity(f"tenant_{context.tenant_id}_user_{context.user_id}")
    token.with_name(f"User {context.user_id}")
    token.with_grants(VideoGrants(
        room_join=True,
        room=room_name,  # Locked to this room only
        can_publish=True,
        can_subscribe=True
    ))
    token.with_ttl(timedelta(hours=2))
    
    return {
        "token": token.to_jwt(),
        "room_name": room_name,
        "livekit_url": LIVEKIT_URL
    }
```

### 6.2 Authentication & Authorization

#### 6.2.1 JWT Token Structure

```json
{
  "tenant_id": "uuid",
  "user_id": "uuid",
  "role": "student|teacher|admin|superadmin",
  "session_tags": {
    "TenantId": "uuid"
  },
  "exp": 1705329600,
  "iat": 1705326000
}
```

#### 6.2.2 Role-Based Access Control

**Role Hierarchy**:
```
superadmin > admin > teacher > student
```

**Tool Access Matrix**:
```yaml
Learning Tools:
  - open_lesson: [student, teacher, admin]
  - play_animation: [student, teacher, admin]
  - start_quiz: [student, teacher, admin]
  - generate_practice: [student, teacher, admin]
  - hint: [student, teacher, admin]
  - evaluate_answer: [student, teacher, admin]

Session Tools:
  - summarize_session: [student, teacher, admin]
  - create_homework_pack: [teacher, admin]
  - schedule_next_session: [student, teacher, admin]

Content Authoring:
  - create_course_module: [teacher, admin]
  - upload_assets: [teacher, admin]
  - approve_publish: [admin]

Admin Tools:
  - manage_avatars: [admin]
  - configure_privacy: [admin]
  - view_audit_logs: [admin, superadmin]
```

#### 6.2.3 Middleware Stack

```python
@app.middleware("http")
async def tenant_context_middleware(request: Request, call_next):
    """Extract and validate tenant context"""
    
    # Extract JWT from Authorization header
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(401, "Missing authorization token")
    
    try:
        # Validate and extract tenant context
        context = TenantContext.from_jwt(token)
        
        # Attach to request state
        request.state.tenant_context = context
        
        # Set session context for Databricks RLS
        await set_session_context(context)
        
        response = await call_next(request)
        return response
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid token")
```

### 6.3 Privacy Controls

#### 6.3.1 Screen Sharing Privacy

**Client-Side Redaction**:
```typescript
class ScreenShareManager {
  private redactionRules = [
    { type: 'email', pattern: /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b/ },
    { type: 'phone', pattern: /\b\d{3}[-.]?\d{3}[-.]?\d{4}\b/ },
    { type: 'ssn', pattern: /\b\d{3}-\d{2}-\d{4}\b/ }
  ];
  
  async captureFrame(): Promise<ImageData> {
    const frame = await this.screenTrack.captureFrame();
    return this.applyRedaction(frame);
  }
  
  private applyRedaction(frame: ImageData): ImageData {
    // OCR to extract text
    const text = await this.ocr.recognize(frame);
    
    // Find sensitive patterns
    const matches = this.findSensitiveData(text);
    
    // Blur regions
    for (const match of matches) {
      this.blurRegion(frame, match.bounds);
    }
    
    return frame;
  }
}
```

**Privacy Indicator**:
```typescript
<ScreenShareIndicator isActive={isScreenSharing}>
  <Icon name="eye" />
  <Text>Tutor can see your screen</Text>
  <Button onClick={handlePause}>Pause Sharing</Button>
</ScreenShareIndicator>
```

#### 6.3.2 PII Redaction in Transcripts

```python
class PIIRedactor:
    def __init__(self):
        self.patterns = {
            'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            'phone': r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
            'credit_card': r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b'
        }
    
    def redact(self, text: str) -> str:
        """Redact PII from text"""
        redacted = text
        for pii_type, pattern in self.patterns.items():
            redacted = re.sub(pattern, f'[REDACTED_{pii_type.upper()}]', redacted)
        return redacted
```

#### 6.3.3 Consent Management

```python
class ConsentService:
    async def check_consent(
        self,
        tenant_id: UUID,
        user_id: UUID,
        feature: str
    ) -> bool:
        """Check if user has consented to feature"""
        
        consent = await self.db.query("""
            SELECT * FROM user_consents
            WHERE tenant_id = ? AND user_id = ? AND feature = ?
            AND is_active = true
        """, [str(tenant_id), str(user_id), feature])
        
        return consent is not None
    
    async def record_consent(
        self,
        tenant_id: UUID,
        user_id: UUID,
        feature: str,
        granted: bool
    ):
        """Record user consent"""
        
        await self.db.execute("""
            INSERT INTO user_consents
            (id, tenant_id, user_id, feature, granted, recorded_at)
            VALUES (?, ?, ?, ?, ?, current_timestamp())
        """, [str(uuid4()), str(tenant_id), str(user_id), feature, granted])
        
        # Audit log
        await self.audit_log({
            "event": "consent_recorded",
            "tenant_id": str(tenant_id),
            "user_id": str(user_id),
            "feature": feature,
            "granted": granted
        })
```

### 6.4 Audit Logging

#### 6.4.1 Audit Log Schema

```sql
CREATE TABLE momteach_platform.production.audit_logs (
    id STRING PRIMARY KEY,
    tenant_id STRING,
    user_id STRING,
    session_id STRING,
    action STRING NOT NULL,
    resource_type STRING,
    resource_id STRING,
    ip_address STRING,
    user_agent STRING,
    success BOOLEAN,
    error_message STRING,
    metadata JSON,
    recorded_at TIMESTAMP DEFAULT current_timestamp()
) USING DELTA
PARTITIONED BY (tenant_id, DATE(recorded_at));
```

#### 6.4.2 Audit Events

```yaml
Authentication:
  - user_login
  - user_logout
  - token_refresh
  - authentication_failed

Session Management:
  - session_created
  - session_ended
  - session_paused
  - session_resumed

Tool Execution:
  - tool_executed
  - tool_failed
  - quota_exceeded

Privacy:
  - screen_sharing_started
  - screen_sharing_stopped
  - consent_granted
  - consent_revoked
  - pii_detected
  - pii_redacted

Security:
  - tenant_guard_blocked
  - unauthorized_access_attempt
  - superadmin_access
  - break_glass_access
```

#### 6.4.3 Audit Service

```python
class AuditService:
    async def log(
        self,
        context: TenantContext,
        action: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        success: bool = True,
        error_message: Optional[str] = None,
        metadata: Optional[dict] = None
    ):
        """Log audit event"""
        
        await self.db.execute("""
            INSERT INTO audit_logs
            (id, tenant_id, user_id, session_id, action, resource_type,
             resource_id, ip_address, user_agent, success, error_message,
             metadata, recorded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, current_timestamp())
        """, [
            str(uuid4()),
            str(context.tenant_id),
            str(context.user_id),
            str(context.session_id) if context.session_id else None,
            action,
            resource_type,
            resource_id,
            context.ip_address,
            context.user_agent,
            success,
            error_message,
            json.dumps(metadata) if metadata else None
        ])
```

---

## 7. LiveKit Integration

### 7.1 LiveKit Architecture

```mermaid
graph TB
    subgraph "Client"
        Browser[Browser]
        LKReactSDK[LiveKit React SDK]
    end
    
    subgraph "LiveKit Cloud"
        LKServer[LiveKit Server]
        LKRoom[Room: t_<tenant>__tutor__<session>]
    end
    
    subgraph "Agent Process"
        LKAgent[LiveKit Agent]
        STT[Deepgram STT]
        TTS[Cartesia TTS]
        AgentLogic[Agent Logic]
    end
    
    Browser --> LKReactSDK
    LKReactSDK <-->|WebRTC| LKServer
    LKServer <--> LKRoom
    LKRoom <--> LKAgent
    
    LKAgent --> STT
    LKAgent --> TTS
    LKAgent --> AgentLogic
    AgentLogic -->|MCP Tools| MCPGateway[MCP Gateway]
```

### 7.2 Agent Implementation

#### 7.2.1 Agent Initialization

```python
from livekit import rtc
from livekit.agents import AutoSubscribe, JobContext, WorkerOptions, cli

class TutorAgent:
    def __init__(self, context: TenantContext):
        self.context = context
        self.stt_client = DeepgramSTT()
        self.tts_client = CartesiaTTS()
        self.mcp_gateway = MCPGateway()
        self.state = AgentState.IDLE
        
    async def entrypoint(self, ctx: JobContext):
        """Agent entry point when participant joins"""
        
        # Connect to room
        await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)
        
        # Wait for participant
        participant = await ctx.wait_for_participant()
        
        # Start voice interaction loop
        await self.voice_interaction_loop(ctx, participant)
```

#### 7.2.2 Voice Interaction Loop

```python
async def voice_interaction_loop(
    self,
    ctx: JobContext,
    participant: rtc.Participant
):
    """Main voice interaction loop"""
    
    # Subscribe to participant audio
    audio_stream = rtc.AudioStream(participant.tracks[0])
    
    while True:
        # State: LISTENING
        self.state = AgentState.LISTENING
        await self.emit_state_change("listening")
        
        # Capture audio until silence
        audio_buffer = await self.capture_until_silence(audio_stream)
        
        # State: THINKING
        self.state = AgentState.THINKING
        await self.emit_state_change("thinking")
        
        # Transcribe
        text = await self.stt_client.transcribe(audio_buffer)
        
        # Process utterance
        response = await self.process_utterance(text)
        
        if response.requires_tool:
            # State: ACTING
            self.state = AgentState.ACTING
            await self.emit_state_change("acting", {
                "tool": response.tool_name
            })
            
            # Execute tool via MCP
            tool_result = await self.mcp_gateway.execute_tool(
                self.context,
                response.tool_name,
                response.tool_params
            )
            
            # Generate response incorporating tool result
            response_text = await self.generate_response(text, tool_result)
        else:
            response_text = response.text
        
        # State: SPEAKING
        self.state = AgentState.SPEAKING
        await self.emit_state_change("speaking")
        
        # Generate and stream TTS
        await self.speak(response_text, emotion=response.emotion)
        
        # State: WAITING
        self.state = AgentState.WAITING
        await self.emit_state_change("waiting")
```

#### 7.2.3 STT Integration (Deepgram)

```python
class DeepgramSTT:
    def __init__(self):
        self.client = Deepgram(DEEPGRAM_API_KEY)
        
    async def transcribe(self, audio_buffer: bytes) -> str:
        """Transcribe audio to text"""
        
        response = await self.client.transcription.prerecorded({
            'buffer': audio_buffer,
            'mimetype': 'audio/wav'
        }, {
            'model': 'nova-3',
            'language': 'en',
            'punctuate': True,
            'diarize': False,
            'smart_format': True
        })
        
        transcript = response['results']['channels'][0]['alternatives'][0]['transcript']
        confidence = response['results']['channels'][0]['alternatives'][0]['confidence']
        
        return transcript
```

#### 7.2.4 TTS Integration (Cartesia)

```python
class CartesiaTTS:
    def __init__(self):
        self.client = Cartesia(api_key=CARTESIA_API_KEY)
        
    async def generate(
        self,
        text: str,
        voice_id: str,
        emotion: str = "calm"
    ) -> tuple[bytes, list[Phoneme]]:
        """Generate TTS audio with phoneme timestamps"""
        
        response = await self.client.tts.generate(
            text=text,
            voice_id=voice_id,
            model="sonic-english",
            output_format={
                "container": "wav",
                "encoding": "pcm_s16le",
                "sample_rate": 24000
            },
            emotion=emotion,
            return_phonemes=True
        )
        
        audio_data = response['audio']
        phonemes = response['phonemes']
        
        return audio_data, phonemes
    
    async def stream(
        self,
        ctx: JobContext,
        text: str,
        voice_id: str,
        emotion: str = "calm"
    ):
        """Stream TTS audio to LiveKit room"""
        
        audio_data, phonemes = await self.generate(text, voice_id, emotion)
        
        # Create audio source
        audio_source = rtc.AudioSource(24000, 1)
        track = rtc.LocalAudioTrack.create_audio_track("tutor_voice", audio_source)
        
        # Publish track
        await ctx.room.local_participant.publish_track(track)
        
        # Stream audio
        await audio_source.capture_frame(audio_data)
        
        # Emit phoneme events for lip-sync
        for phoneme in phonemes:
            await self.emit_phoneme_event(phoneme)
```

### 7.3 Frontend LiveKit Integration

#### 7.3.1 Room Connection

```typescript
import { Room, RoomEvent, Track } from 'livekit-client';

class LiveKitManager {
  private room: Room;
  
  async connect(token: string, url: string): Promise<void> {
    this.room = new Room({
      adaptiveStream: true,
      dynacast: true,
      videoCaptureDefaults: {
        resolution: VideoPresets.h720.resolution
      }
    });
    
    // Set up event listeners
    this.room.on(RoomEvent.TrackSubscribed, this.handleTrackSubscribed);
    this.room.on(RoomEvent.DataReceived, this.handleDataReceived);
    this.room.on(RoomEvent.Disconnected, this.handleDisconnected);
    
    // Connect to room
    await this.room.connect(url, token);
  }
  
  private handleTrackSubscribed = (
    track: RemoteTrack,
    publication: RemoteTrackPublication,
    participant: RemoteParticipant
  ) => {
    if (track.kind === Track.Kind.Audio && participant.identity.startsWith('agent_')) {
      // This is the tutor's voice
      this.attachAudioTrack(track);
    }
    
    if (track.kind === Track.Kind.Video && participant.identity.startsWith('agent_')) {
      // This is the avatar video
      this.attachVideoTrack(track);
    }
  };
  
  private handleDataReceived = (
    payload: Uint8Array,
    participant: RemoteParticipant
  ) => {
    const data = JSON.parse(new TextDecoder().decode(payload));
    
    // Handle agent state changes
    if (data.type === 'state_change') {
      this.handleStateChange(data.state, data.metadata);
    }
    
    // Handle tool execution events
    if (data.type === 'tool_event') {
      this.handleToolEvent(data.tool, data.result);
    }
    
    // Handle phoneme events for lip-sync
    if (data.type === 'phoneme') {
      this.handlePhonemeEvent(data.phoneme, data.timestamp);
    }
  };
}
```

#### 7.3.2 Screen Sharing

```typescript
class ScreenShareManager {
  private screenTrack: LocalVideoTrack | null = null;
  
  async startScreenShare(): Promise<void> {
    // Request screen share permission
    const stream = await navigator.mediaDevices.getDisplayMedia({
      video: {
        cursor: 'always'
      },
      audio: false
    });
    
    // Create track
    this.screenTrack = new LocalVideoTrack(stream.getVideoTracks()[0]);
    
    // Publish to room
    await this.room.localParticipant.publishTrack(this.screenTrack, {
      name: 'screen_share',
      source: Track.Source.ScreenShare
    });
    
    // Start privacy monitoring
    this.startPrivacyMonitoring();
  }
  
  async stopScreenShare(): Promise<void> {
    if (this.screenTrack) {
      await this.room.localParticipant.unpublishTrack(this.screenTrack);
      this.screenTrack.stop();
      this.screenTrack = null;
    }
  }
  
  private startPrivacyMonitoring(): void {
    // Monitor for sensitive content
    setInterval(async () => {
      if (this.screenTrack) {
        const frame = await this.captureFrame();
        const hasSensitiveContent = await this.detectSensitiveContent(frame);
        
        if (hasSensitiveContent) {
          // Pause sharing and notify user
          await this.pauseScreenShare();
          this.notifyUser('Sensitive content detected. Screen sharing paused.');
        }
      }
    }, 1000);
  }
}
```

---

## 8. Tool Execution Flow with Quota Enforcement

### 8.1 Tool Execution Sequence

```mermaid
sequenceDiagram
    participant Agent
    participant MCPGateway
    participant TenantGuard
    participant QuotaService
    participant Tool
    participant Databricks
    participant AuditLog
    
    Agent->>MCPGateway: execute_tool(context, tool_name, params)
    MCPGateway->>TenantGuard: validate(context, tool_name, params)
    
    TenantGuard->>Databricks: Check tenant status
    Databricks-->>TenantGuard: Tenant active
    
    TenantGuard->>Databricks: Check entitlements
    Databricks-->>TenantGuard: Has feature access
    
    TenantGuard->>QuotaService: Check quota availability
    QuotaService->>Databricks: Get current usage
    Databricks-->>QuotaService: Usage data
    QuotaService-->>TenantGuard: Quota available
    
    TenantGuard-->>MCPGateway: Validation passed
    
    MCPGateway->>QuotaService: reserve_quota(tenant_id, credits, amount)
    QuotaService->>Databricks: INSERT reservation (status=reserved)
    Databricks-->>QuotaService: Reservation ID
    QuotaService-->>MCPGateway: Reservation ID
    
    MCPGateway->>Tool: execute(context, params)
    Tool->>Tool: Perform operation
    Tool-->>MCPGateway: Result
    
    MCPGateway->>QuotaService: commit_reservation(reservation_id)
    QuotaService->>Databricks: UPDATE status=committed
    
    MCPGateway->>AuditLog: Log tool execution
    AuditLog->>Databricks: INSERT audit_log
    
    MCPGateway-->>Agent: Tool result
    
    Note over QuotaService,Databricks: On failure: release_reservation()
```

### 8.2 Quota Reservation Implementation

```python
class QuotaService:
    async def reserve_quota(
        self,
        tenant_id: UUID,
        resource_type: str,
        amount: int
    ) -> Optional[UUID]:
        """Atomically reserve quota (race-safe)"""
        
        async with self.db.transaction():
            # 1. Get current usage for billing period (with row lock)
            usage = await self.db.query("""
                SELECT SUM(units) as used
                FROM usage_ledger
                WHERE tenant_id = ?
                AND feature = ?
                AND recorded_at >= date_trunc('month', current_date())
                AND status IN ('reserved', 'committed')
                FOR UPDATE
            """, [str(tenant_id), resource_type])
            
            # 2. Get entitlement limit (with row lock)
            entitlement = await self.db.query("""
                SELECT 
                    CASE 
                        WHEN ? = 'credits' THEN credits_per_month
                        WHEN ? = 'video_minutes' THEN video_minutes_quota
                        WHEN ? = 'storage_gb' THEN storage_gb
                    END as limit
                FROM entitlements
                WHERE tenant_id = ?
                FOR UPDATE
            """, [resource_type, resource_type, resource_type, str(tenant_id)])
            
            # 3. Check if reservation possible
            current_used = usage["used"] or 0
            limit = entitlement["limit"]
            
            if limit == -1:  # Unlimited
                pass
            elif current_used + amount > limit:
                # Log quota exceeded event
                await self.audit_log({
                    "event": "quota_exceeded",
                    "tenant_id": str(tenant_id),
                    "resource_type": resource_type,
                    "requested": amount,
                    "available": limit - current_used
                })
                return None
            
            # 4. Create reservation
            reservation_id = uuid4()
            await self.db.execute("""
                INSERT INTO usage_ledger
                (id, tenant_id, feature, units, status, recorded_at)
                VALUES (?, ?, ?, ?, 'reserved', current_timestamp())
            """, [str(reservation_id), str(tenant_id), resource_type, amount])
            
            return reservation_id
    
    async def commit_reservation(self, reservation_id: UUID):
        """Commit reserved quota after successful operation"""
        
        result = await self.db.execute("""
            UPDATE usage_ledger
            SET status = 'committed'
            WHERE id = ? AND status = 'reserved'
        """, [str(reservation_id)])
        
        if result.rowcount == 0:
            raise ValueError(f"Reservation {reservation_id} not found or already committed")
    
    async def release_reservation(self, reservation_id: UUID):
        """Release reserved quota after failed operation"""
        
        await self.db.execute("""
            DELETE FROM usage_ledger
            WHERE id = ? AND status = 'reserved'
        """, [str(reservation_id)])
```

### 8.3 Tool Implementation Pattern

```python
class MCPTool(ABC):
    name: str
    description: str
    quota_cost: dict = {}
    role_required: list[str] = ["student", "teacher", "admin"]
    
    @abstractmethod
    async def execute(
        self,
        context: TenantContext,
        params: dict
    ) -> ToolResult:
        """Execute tool logic"""
        pass
    
    async def validate_params(self, params: dict) -> bool:
        """Validate tool parameters"""
        pass

class GeneratePracticeTool(MCPTool):
    name = "generate_practice"
    description = "Generate practice problems"
    quota_cost = {"credits": 5}
    
    async def execute(
        self,
        context: TenantContext,
        params: GeneratePracticeParams
    ) -> ToolResult:
        # Validation already done by MCP Gateway
        
        # Generate problems via Gemini
        prompt = self.build_prompt(params)
        problems = await self.gemini_client.generate(
            prompt=prompt,
            model="gemini-2.0-flash",
            temperature=0.7
        )
        
        # Store in database
        problem_id = uuid4()
        await self.db.execute("""
            INSERT INTO practice_problems
            (id, tenant_id, user_id, session_id, level, topic, problems, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, current_timestamp())
        """, [
            str(problem_id),
            str(context.tenant_id),
            str(context.user_id),
            str(context.session_id),
            params.level,
            params.topic,
            json.dumps(problems)
        ])
        
        return ToolResult(
            success=True,
            data={
                "problem_id": str(problem_id),
                "problems": problems
            }
        )
```

---

## 9. Error Handling

### 9.1 Error Types

```python
class TutorError(Exception):
    """Base exception for tutor system"""
    pass

class QuotaExceededError(TutorError):
    """Raised when tenant quota is exceeded"""
    def __init__(self, resource_type: str, required: int, available: int):
        self.resource_type = resource_type
        self.required = required
        self.available = available
        super().__init__(
            f"Insufficient {resource_type}. Required: {required}, Available: {available}"
        )

class TenantGuardError(TutorError):
    """Raised when Tenant Guard blocks request"""
    pass

class PermissionDenied(TutorError):
    """Raised when user lacks permission"""
    pass

class ToolExecutionError(TutorError):
    """Raised when tool execution fails"""
    pass

class LiveKitConnectionError(TutorError):
    """Raised when LiveKit connection fails"""
    pass
```

### 9.2 Error Handling Strategy

```python
class MCPGateway:
    async def execute_tool(
        self,
        context: TenantContext,
        tool_name: str,
        params: dict
    ) -> ToolResponse:
        """Execute tool with comprehensive error handling"""
        
        request_id = uuid4()
        reservation_id = None
        
        try:
            # Validate tenant context
            if not context.tenant_id:
                raise ValueError("Missing tenant_id")
            
            # Get tool
            tool = self.tool_registry.get(tool_name)
            if not tool:
                raise ValueError(f"Unknown tool: {tool_name}")
            
            # Tenant Guard validation
            await self.tenant_guard.validate(context, tool_name, params)
            
            # Reserve quota if needed
            if tool.quota_cost:
                for resource_type, amount in tool.quota_cost.items():
                    reservation_id = await self.quota_service.reserve_quota(
                        context.tenant_id,
                        resource_type,
                        amount
                    )
                    if not reservation_id:
                        raise QuotaExceededError(
                            resource_type,
                            amount,
                            await self.quota_service.get_available(
                                context.tenant_id,
                                resource_type
                            )
                        )
            
            # Execute tool
            result = await tool.execute(context, params)
            
            # Commit reservation
            if reservation_id:
                await self.quota_service.commit_reservation(reservation_id)
            
            # Audit log success
            await self.audit_service.log(
                context,
                "tool_executed",
                resource_type="tool",
                resource_id=tool_name,
                success=True,
                metadata={
                    "request_id": str(request_id),
                    "params": params,
                    "result": result.data
                }
            )
            
            return ToolResponse(
                status="success",
                request_id=request_id,
                result=result.data
            )
            
        except QuotaExceededError as e:
            # Release reservation
            if reservation_id:
                await self.quota_service.release_reservation(reservation_id)
            
            # Audit log
            await self.audit_service.log(
                context,
                "quota_exceeded",
                resource_type="tool",
                resource_id=tool_name,
                success=False,
                error_message=str(e)
            )
            
            return ToolResponse(
                status="error",
                request_id=request_id,
                error=ErrorInfo(
                    code="QUOTA_EXCEEDED",
                    message=f"Insufficient {e.resource_type}. Please upgrade your plan.",
                    retry_allowed=False
                )
            )
            
        except TenantGuardError as e:
            # Security violation
            await self.audit_service.log(
                context,
                "tenant_guard_blocked",
                resource_type="tool",
                resource_id=tool_name,
                success=False,
                error_message=str(e)
            )
            
            return ToolResponse(
                status="error",
                request_id=request_id,
                error=ErrorInfo(
                    code="ACCESS_DENIED",
                    message="Access denied",
                    retry_allowed=False
                )
            )
            
        except PermissionDenied as e:
            await self.audit_service.log(
                context,
                "permission_denied",
                resource_type="tool",
                resource_id=tool_name,
                success=False,
                error_message=str(e)
            )
            
            return ToolResponse(
                status="error",
                request_id=request_id,
                error=ErrorInfo(
                    code="PERMISSION_DENIED",
                    message="You don't have permission to use this tool",
                    retry_allowed=False
                )
            )
            
        except Exception as e:
            # Unexpected error - release reservation
            if reservation_id:
                await self.quota_service.release_reservation(reservation_id)
            
            # Log error
            logger.error(f"Tool execution error: {e}", exc_info=True)
            await self.audit_service.log(
                context,
                "tool_execution_error",
                resource_type="tool",
                resource_id=tool_name,
                success=False,
                error_message=str(e)
            )
            
            return ToolResponse(
                status="error",
                request_id=request_id,
                error=ErrorInfo(
                    code="INTERNAL_ERROR",
                    message="An error occurred. Please try again.",
                    retry_allowed=True
                )
            )
```

### 9.3 Frontend Error Handling

```typescript
class ErrorHandler {
  handleToolError(error: ToolError): void {
    switch (error.code) {
      case 'QUOTA_EXCEEDED':
        this.showUpgradePrompt(error.message);
        break;
        
      case 'ACCESS_DENIED':
      case 'PERMISSION_DENIED':
        this.showAccessDeniedMessage(error.message);
        break;
        
      case 'INTERNAL_ERROR':
        if (error.retry_allowed) {
          this.showRetryPrompt(error.message);
        } else {
          this.showErrorMessage(error.message);
        }
        break;
        
      default:
        this.showErrorMessage('An unexpected error occurred');
    }
  }
  
  private showUpgradePrompt(message: string): void {
    toast.error(message, {
      action: {
        label: 'Upgrade Plan',
        onClick: () => router.push('/billing/upgrade')
      },
      duration: Infinity
    });
  }
  
  private showRetryPrompt(message: string): void {
    toast.error(message, {
      action: {
        label: 'Retry',
        onClick: () => this.retryLastAction()
      }
    });
  }
}
```

---

## 10. Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### 10.1 Tenant Isolation Properties

**Property 1: S3 Path Tenant Isolation**

*For any* media upload or avatar asset, the S3 key should start with `tenants/{tenant_id}/` where `tenant_id` matches the requesting tenant's ID.

**Validates: Requirements 5.3, S.1**

**Property 2: Data Query Tenant Isolation**

*For any* database query result, all returned rows should have `tenant_id` matching the requesting tenant's ID (or be tenant-agnostic system data).

**Validates: Requirements S.3**

**Property 3: LiveKit Room Tenant Isolation**

*For any* LiveKit token generated, the room name should be `t_{tenant_id}__tutor__{session_id}` where `tenant_id` matches the requesting tenant's ID.

**Validates: Requirements S.3**

### 10.2 Quota Enforcement Properties

**Property 4: Atomic Quota Reservation**

*For any* concurrent quota reservation requests for the same tenant and resource type, the total committed reservations should never exceed the tenant's quota limit.

**Validates: Requirements Q.1**

**Property 5: Reservation Commit on Success**

*For any* successful tool execution with quota cost, the corresponding reservation should transition from 'reserved' to 'committed' status.

**Validates: Requirements Q.2**

**Property 6: Reservation Release on Failure**

*For any* failed tool execution with quota cost, the corresponding reservation should be deleted from the usage ledger.

**Validates: Requirements Q.3**

**Property 7: Quota Check Before Execution**

*For any* tool with `quota_cost > 0`, the system should check and reserve quota before executing the tool logic.

**Validates: Requirements 3.2**

**Property 8: Quota Warning at 80%**

*For any* tenant whose usage reaches 80% of their quota limit, a warning event should be generated.

**Validates: Requirements Q.4**

### 10.3 Security and Privacy Properties

**Property 9: Tenant Context Propagation**

*For any* tool execution, the request context should include `tenant_id`, `user_id`, and `session_id`.

**Validates: Requirements 3.1**

**Property 10: Fail-Closed Validation**

*For any* tool call that fails Tenant Guard validation, the tool should not execute and no quota should be consumed.

**Validates: Requirements 3.3**

**Property 11: PII Redaction in Transcripts**

*For any* session transcript containing PII patterns (email, phone, SSN), the stored version should have those patterns replaced with `[REDACTED_<TYPE>]`.

**Validates: Requirements S.5**

**Property 12: PII Redaction in Summaries**

*For any* generated session summary, the email body should not contain PII patterns (email, phone, SSN).

**Validates: Requirements 4.2**

**Property 13: Encryption at Rest**

*For any* media file stored in S3, it should be encrypted with SSE-KMS using the tenant's KMS key.

**Validates: Requirements S.4**

**Property 14: Screen Share Privacy Indicator**

*For any* active screen sharing session, the privacy indicator UI element should be visible and display "Tutor can see your screen".

**Validates: Requirements 2.1**

**Property 15: Screen Share Tenant Policy Enforcement**

*For any* tenant with `screen_sharing=false` in entitlements, attempts to start screen sharing should be rejected.

**Validates: Requirements 2.4**

**Property 16: Client-Side PII Redaction**

*For any* screen share frame containing PII patterns, the transmitted frame should have those regions blurred or redacted.

**Validates: Requirements 2.3**

### 10.4 Audit Logging Properties

**Property 17: Complete Audit Log for Tool Execution**

*For any* tool execution, the audit log should contain: tool name, parameters, outcome (success/error), request_id, tenant_id, user_id, and timestamp.

**Validates: Requirements 1.4, 3.4**

**Property 18: Signed URL Validation Before Minting**

*For any* signed URL request, tenant validation and entitlement checks should occur before the URL is generated.

**Validates: Requirements S.2**

### 10.5 Session Management Properties

**Property 19: Session Summary Generation**

*For any* session that ends with `generate_summary=true`, a summary record should be created in the database.

**Validates: Requirements 4.1**

**Property 20: Summary Link Expiration**

*For any* generated summary link, the token should expire after the configured TTL (24-48 hours).

**Validates: Requirements 4.3**

### 10.6 Real-Time Synchronization Properties

**Property 21: Avatar Lip-Sync Phoneme Matching**

*For any* TTS output with phoneme timestamps, the avatar animation events should match the phoneme sequence and timing.

**Validates: Requirements 5.1**

**Property 22: Tutor Pointing Speech Synchronization**

*For any* pointer event on the learning surface, it should occur within ±200ms of the corresponding speech segment.

**Validates: Requirements 7.1**

**Property 23: Highlight Application**

*For any* highlight command sent to the learning surface, the corresponding region should be highlighted in the UI within 100ms.

**Validates: Requirements 7.2**

### 10.7 State Machine Properties

**Property 24: Agent State Accuracy**

*For any* agent state transition, the UI should reflect the actual agent state within 100ms.

**Validates: Requirements 6.1**

**Property 25: Time Estimate Accuracy**

*For any* tool execution with a time estimate, the actual duration should be within 50% of the estimate (or no estimate should be shown).

**Validates: Requirements 6.2**

### 10.8 Performance Properties

**Property 26: Voice Interaction Latency**

*For any* voice interaction (student speech to tutor response), the p95 latency should be less than 500ms.

**Validates: Requirements P.1**

**Property 27: Simple Tool Execution Time**

*For any* tool marked as "simple" (open_lesson, play_animation, hint), the execution time should be less than 2 seconds.

**Validates: Requirements P.2**

**Property 28: Avatar Rendering Frame Rate**

*For any* active tutoring session, the avatar video frame rate should be between 30-60 FPS.

**Validates: Requirements P.3**

### 10.9 Integration Properties

**Property 29: STT Transcription Completeness**

*For any* audio input to the STT service, a text transcription should be returned (may be empty for silence).

**Validates: Requirements 1.2**

**Property 30: Agent Action Selection**

*For any* student utterance, the agent should select a valid teaching action from the available action set (or default to conversational response).

**Validates: Requirements 1.3**

---

## 11. Testing Strategy

### 11.1 Testing Approach

The AI Interactive Tutor requires a dual testing approach:

1. **Unit Tests**: Verify specific examples, edge cases, and error conditions
2. **Property-Based Tests**: Verify universal properties across all inputs

Both are complementary and necessary for comprehensive coverage. Unit tests catch concrete bugs, while property tests verify general correctness.

### 11.2 Property-Based Testing Configuration

**Library**: Hypothesis (Python)

**Configuration**:
```python
from hypothesis import given, settings, strategies as st

# Global settings
settings.register_profile("default", max_examples=100, deadline=None)
settings.load_profile("default")
```

**Test Tagging**:
Each property test must reference its design document property:
```python
@given(tenant_id=st.uuids(), s3_key=st.text())
@settings(max_examples=100)
def test_s3_path_tenant_isolation(tenant_id, s3_key):
    """
    Feature: ai-interactive-tutor
    Property 1: S3 Path Tenant Isolation
    
    For any media upload, the S3 key should start with tenants/{tenant_id}/
    """
    # Test implementation
```

### 11.3 Unit Testing Strategy

**Focus Areas**:
- Specific examples demonstrating correct behavior
- Edge cases (empty input, boundary values, special characters)
- Error conditions (quota exceeded, invalid input, network failures)
- Integration points between components

**Example Unit Tests**:
```python
def test_quota_reservation_with_sufficient_quota():
    """Test quota reservation succeeds when quota available"""
    tenant_id = create_test_tenant(credits_per_month=100)
    
    reservation_id = await quota_service.reserve_quota(
        tenant_id, "credits", 50
    )
    
    assert reservation_id is not None
    assert await get_reserved_amount(tenant_id, "credits") == 50

def test_quota_reservation_with_insufficient_quota():
    """Test quota reservation fails when quota exceeded"""
    tenant_id = create_test_tenant(credits_per_month=100)
    await use_credits(tenant_id, 90)
    
    reservation_id = await quota_service.reserve_quota(
        tenant_id, "credits", 20
    )
    
    assert reservation_id is None

def test_pii_redaction_email():
    """Test email addresses are redacted"""
    text = "Contact me at john@example.com for help"
    redacted = pii_redactor.redact(text)
    
    assert "john@example.com" not in redacted
    assert "[REDACTED_EMAIL]" in redacted
```

### 11.4 Integration Testing

**Test Scenarios**:
1. End-to-end voice interaction flow
2. Screen sharing with privacy controls
3. Tool execution with quota enforcement
4. Session lifecycle (create, interact, end, summarize)
5. Avatar generation and activation
6. Multi-tool workflows

**Example Integration Test**:
```python
@pytest.mark.asyncio
async def test_complete_tutoring_session():
    """Test complete tutoring session flow"""
    
    # Create session
    session = await create_session(
        tenant_id=test_tenant_id,
        user_id=test_user_id,
        avatar_id=test_avatar_id
    )
    assert session.status == "active"
    
    # Connect to LiveKit
    room = await connect_to_livekit(session.livekit_token)
    assert room.state == "connected"
    
    # Simulate student speech
    await send_audio(room, test_audio_file)
    
    # Wait for agent response
    response = await wait_for_agent_response(timeout=5)
    assert response is not None
    
    # Execute tool
    tool_result = await execute_tool(
        session.id,
        "generate_practice",
        {"level": 5, "topic": "fractions", "count": 3}
    )
    assert tool_result.status == "success"
    
    # End session
    summary = await end_session(session.id, generate_summary=True)
    assert summary is not None
    assert session.status == "ended"
```

### 11.5 Performance Testing

**Metrics to Track**:
- Voice interaction latency (p50, p95, p99)
- Tool execution time by tool type
- Avatar rendering frame rate
- Database query latency
- S3 upload/download speed

**Load Testing**:
```python
from locust import HttpUser, task, between

class TutorUser(HttpUser):
    wait_time = between(1, 3)
    
    @task
    def create_session(self):
        self.client.post("/api/v1/sessions", json={
            "avatar_id": self.avatar_id,
            "course_id": self.course_id
        })
    
    @task(3)
    def execute_tool(self):
        self.client.post("/api/v1/mcp/tools/execute", json={
            "tool_name": "generate_practice",
            "params": {"level": 5, "topic": "fractions", "count": 5}
        })
```

### 11.6 Security Testing

**Test Cases**:
1. Cross-tenant data access attempts
2. Quota bypass attempts
3. S3 path traversal attempts
4. JWT token manipulation
5. SQL injection in queries
6. XSS in user-generated content

**Example Security Test**:
```python
@pytest.mark.asyncio
async def test_cross_tenant_access_blocked():
    """Test that cross-tenant access is blocked"""
    
    # Create two tenants
    tenant_a = await create_tenant("Tenant A")
    tenant_b = await create_tenant("Tenant B")
    
    # Create avatar for tenant A
    avatar_a = await create_avatar(tenant_a.id, "Avatar A")
    
    # Try to access avatar A as tenant B
    context_b = TenantContext(tenant_id=tenant_b.id, user_id=uuid4(), role="admin")
    
    with pytest.raises(PermissionDenied):
        await get_avatar(context_b, avatar_a.id)
```

---

## 12. Deployment Architecture

### 12.1 Infrastructure Components

```mermaid
graph TB
    subgraph "AWS Cloud"
        subgraph "Compute"
            ECS[ECS Fargate<br/>FastAPI Backend]
            AgentECS[ECS Fargate<br/>LiveKit Agent]
        end
        
        subgraph "Storage"
            S3[S3 Bucket<br/>Media Storage]
            KMS[KMS<br/>Encryption Keys]
        end
        
        subgraph "Networking"
            ALB[Application Load Balancer]
            CloudFront[CloudFront CDN]
            Route53[Route53 DNS]
        end
        
        subgraph "Caching"
            Redis[ElastiCache Redis]
        end
    end
    
    subgraph "External Services"
        Databricks[(Databricks<br/>Delta Lake)]
        LiveKitCloud[LiveKit Cloud]
        Stripe[Stripe API]
        Gemini[Google Gemini]
        Deepgram[Deepgram API]
        Cartesia[Cartesia API]
        Hedra[Hedra API]
    end
    
    Users -->|HTTPS| CloudFront
    CloudFront --> ALB
    ALB --> ECS
    ECS --> Redis
    ECS --> S3
    ECS --> Databricks
    ECS --> Stripe
    
    AgentECS <--> LiveKitCloud
    AgentECS --> Gemini
    AgentECS --> Deepgram
    AgentECS --> Cartesia
    AgentECS --> Hedra
    
    S3 --> KMS
```

### 12.2 Environment Configuration

**Production**:
```yaml
environment: production
region: us-east-1
availability_zones: [us-east-1a, us-east-1b, us-east-1c]

compute:
  backend:
    service: ecs-fargate
    task_cpu: 2048
    task_memory: 4096
    desired_count: 3
    auto_scaling:
      min: 3
      max: 20
      target_cpu: 70
  
  agent:
    service: ecs-fargate
    task_cpu: 4096
    task_memory: 8192
    desired_count: 5
    auto_scaling:
      min: 5
      max: 50
      target_cpu: 80

storage:
  s3_bucket: momteach-platform-media-prod
  kms_key_alias: alias/momteach-prod
  lifecycle_policies:
    temp_uploads_expiration_days: 1
    intelligent_tiering_days: 90

caching:
  redis:
    node_type: cache.r6g.xlarge
    num_cache_nodes: 3
    engine_version: 7.0

networking:
  vpc_cidr: 10.0.0.0/16
  public_subnets: [10.0.1.0/24, 10.0.2.0/24, 10.0.3.0/24]
  private_subnets: [10.0.11.0/24, 10.0.12.0/24, 10.0.13.0/24]
  
cdn:
  cloudfront:
    price_class: PriceClass_All
    ssl_certificate: arn:aws:acm:us-east-1:xxx
    custom_domain: api.momteach.ai
```

**Staging**:
```yaml
environment: staging
region: us-east-1

compute:
  backend:
    desired_count: 1
    task_cpu: 1024
    task_memory: 2048
  
  agent:
    desired_count: 2
    task_cpu: 2048
    task_memory: 4096

storage:
  s3_bucket: momteach-platform-media-staging
  kms_key_alias: alias/momteach-staging

caching:
  redis:
    node_type: cache.t4g.medium
    num_cache_nodes: 1
```

### 12.3 Scaling Strategy

**Horizontal Scaling Triggers**:
```yaml
backend_scaling:
  metric: cpu_utilization
  target: 70%
  scale_up:
    threshold: 75%
    cooldown: 60s
    increment: 2
  scale_down:
    threshold: 40%
    cooldown: 300s
    decrement: 1

agent_scaling:
  metric: active_sessions
  target: 10 sessions per agent
  scale_up:
    threshold: 12 sessions per agent
    cooldown: 30s
    increment: 3
  scale_down:
    threshold: 5 sessions per agent
    cooldown: 600s
    decrement: 1
```

**Vertical Scaling**:
- Backend: Start with 2 vCPU / 4 GB RAM, scale to 4 vCPU / 8 GB RAM if needed
- Agent: Start with 4 vCPU / 8 GB RAM, scale to 8 vCPU / 16 GB RAM for high load

### 12.4 High Availability

**Multi-AZ Deployment**:
- ECS tasks distributed across 3 availability zones
- Redis cluster with automatic failover
- S3 cross-region replication for disaster recovery

**Health Checks**:
```python
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    checks = {
        "database": await check_databricks_connection(),
        "redis": await check_redis_connection(),
        "s3": await check_s3_access(),
        "livekit": await check_livekit_connection()
    }
    
    all_healthy = all(checks.values())
    status_code = 200 if all_healthy else 503
    
    return JSONResponse(
        status_code=status_code,
        content={
            "status": "healthy" if all_healthy else "unhealthy",
            "checks": checks,
            "timestamp": datetime.utcnow().isoformat()
        }
    )
```

**Circuit Breaker Pattern**:
```python
from circuitbreaker import circuit

@circuit(failure_threshold=5, recovery_timeout=60)
async def call_external_service(service_name: str, *args, **kwargs):
    """Call external service with circuit breaker"""
    if service_name == "gemini":
        return await gemini_client.generate(*args, **kwargs)
    elif service_name == "deepgram":
        return await deepgram_client.transcribe(*args, **kwargs)
    # ... other services
```

---

## 13. Monitoring and Observability

### 13.1 Metrics

**Application Metrics**:
```yaml
session_metrics:
  - session_created_total (counter)
  - session_duration_seconds (histogram)
  - session_ended_total (counter, labels: [reason])
  - active_sessions (gauge)

tool_metrics:
  - tool_execution_total (counter, labels: [tool_name, status])
  - tool_execution_duration_seconds (histogram, labels: [tool_name])
  - tool_quota_exceeded_total (counter, labels: [tool_name, resource_type])

voice_metrics:
  - voice_interaction_latency_seconds (histogram)
  - stt_transcription_duration_seconds (histogram)
  - tts_generation_duration_seconds (histogram)
  - audio_quality_score (gauge)

quota_metrics:
  - quota_usage_ratio (gauge, labels: [tenant_id, resource_type])
  - quota_reservation_total (counter, labels: [tenant_id, resource_type])
  - quota_exceeded_total (counter, labels: [tenant_id, resource_type])

security_metrics:
  - tenant_guard_blocked_total (counter, labels: [reason])
  - unauthorized_access_attempts_total (counter)
  - pii_detected_total (counter, labels: [pii_type])
  - pii_redacted_total (counter, labels: [pii_type])
```

**Infrastructure Metrics**:
```yaml
compute_metrics:
  - ecs_task_cpu_utilization (gauge)
  - ecs_task_memory_utilization (gauge)
  - ecs_task_count (gauge, labels: [service])

storage_metrics:
  - s3_bucket_size_bytes (gauge)
  - s3_request_count (counter, labels: [operation])
  - s3_request_latency_seconds (histogram)

cache_metrics:
  - redis_hit_rate (gauge)
  - redis_memory_utilization (gauge)
  - redis_connected_clients (gauge)
```

### 13.2 Logging

**Log Levels**:
```python
import structlog

logger = structlog.get_logger()

# INFO: Normal operations
logger.info("session_created", session_id=session_id, tenant_id=tenant_id)

# WARNING: Potential issues
logger.warning("quota_approaching_limit", tenant_id=tenant_id, usage_ratio=0.85)

# ERROR: Errors that need attention
logger.error("tool_execution_failed", tool_name=tool_name, error=str(e))

# CRITICAL: System failures
logger.critical("database_connection_lost", error=str(e))
```

**Structured Logging Format**:
```json
{
  "timestamp": "2024-01-15T10:30:00.123Z",
  "level": "INFO",
  "event": "session_created",
  "session_id": "uuid",
  "tenant_id": "uuid",
  "user_id": "uuid",
  "request_id": "uuid",
  "duration_ms": 45,
  "metadata": {
    "avatar_id": "uuid",
    "course_id": "uuid"
  }
}
```

### 13.3 Alerting

**Critical Alerts** (PagerDuty):
```yaml
database_connection_failure:
  condition: databricks_connection_errors > 0
  severity: critical
  notification: pagerduty
  message: "Databricks connection failed"

high_error_rate:
  condition: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
  severity: critical
  notification: pagerduty
  message: "Error rate above 5%"

quota_sync_failure:
  condition: stripe_webhook_errors > 0
  severity: critical
  notification: pagerduty
  message: "Stripe webhook processing failed"
```

**Warning Alerts** (Slack):
```yaml
high_quota_usage:
  condition: quota_usage_ratio > 0.9
  severity: warning
  notification: slack
  message: "Tenant {{tenant_id}} approaching quota limit"

slow_tool_execution:
  condition: p95(tool_execution_duration_seconds) > 5
  severity: warning
  notification: slack
  message: "Tool execution latency above 5 seconds"

high_cpu_utilization:
  condition: ecs_task_cpu_utilization > 85
  severity: warning
  notification: slack
  message: "ECS task CPU utilization above 85%"
```

### 13.4 Tracing

**Distributed Tracing** (OpenTelemetry):
```python
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

tracer = trace.get_tracer(__name__)

@app.post("/api/v1/mcp/tools/execute")
async def execute_tool(request: ToolRequest):
    with tracer.start_as_current_span("execute_tool") as span:
        span.set_attribute("tool_name", request.tool_name)
        span.set_attribute("tenant_id", str(context.tenant_id))
        
        # Tenant Guard validation
        with tracer.start_as_current_span("tenant_guard_validate"):
            await tenant_guard.validate(context, request.tool_name, request.params)
        
        # Quota reservation
        with tracer.start_as_current_span("quota_reserve"):
            reservation_id = await quota_service.reserve_quota(...)
        
        # Tool execution
        with tracer.start_as_current_span("tool_execute"):
            result = await tool.execute(context, request.params)
        
        return result
```

---

## 14. Security Considerations

### 14.1 Threat Model

**Threats**:
1. **Cross-Tenant Data Access**: Attacker gains access to another tenant's data
2. **Quota Bypass**: Attacker circumvents quota limits
3. **PII Exposure**: Student PII leaked in logs or transcripts
4. **Session Hijacking**: Attacker takes over active tutoring session
5. **Denial of Service**: Attacker exhausts system resources

**Mitigations**:
1. **Cross-Tenant Data Access**:
   - RLS on all tables
   - ABAC on S3 with session tags
   - Tenant context validation on every request
   - Audit logging of all data access

2. **Quota Bypass**:
   - Atomic quota reservation with database locks
   - Fail-closed on validation errors
   - Audit logging of quota events
   - Rate limiting per tenant

3. **PII Exposure**:
   - Automatic PII redaction in transcripts
   - Client-side redaction in screen sharing
   - No PII in logs (use IDs only)
   - Encryption at rest for all PII

4. **Session Hijacking**:
   - Short-lived JWT tokens (2 hours)
   - LiveKit tokens locked to specific room
   - Session validation on every request
   - Automatic session timeout

5. **Denial of Service**:
   - Rate limiting per tenant and IP
   - Circuit breakers on external services
   - Auto-scaling based on load
   - Resource quotas per tenant

### 14.2 Compliance

**GDPR**:
- Right to access: Export all user data via API
- Right to erasure: Delete all user data including S3 objects
- Right to portability: Export data in JSON format
- Data retention: Configurable per tenant (default 7 years)
- Consent management: Explicit consent for screen sharing, summaries

**COPPA** (for users under 13):
- Parental consent required for account creation
- No behavioral advertising
- Limited data collection
- Parental access to child's data
- Secure data deletion

**FERPA** (educational records):
- Student data not shared without consent
- Audit trail of all data access
- Secure storage and transmission
- Annual security review

### 14.3 Penetration Testing

**Annual Penetration Test Scope**:
1. Authentication and authorization
2. Cross-tenant data access attempts
3. SQL injection and XSS
4. API security (rate limiting, input validation)
5. S3 bucket permissions
6. JWT token manipulation
7. Session management

---

## 15. Performance Optimization

### 15.1 Caching Strategy

**Redis Cache Layers**:
```python
class CacheService:
    # L1: Tenant entitlements (TTL: 5 minutes)
    async def get_entitlements(self, tenant_id: UUID) -> Entitlements:
        cache_key = f"entitlements:{tenant_id}"
        cached = await self.redis.get(cache_key)
        
        if cached:
            return Entitlements.parse_raw(cached)
        
        entitlements = await self.db.query(...)
        await self.redis.setex(cache_key, 300, entitlements.json())
        return entitlements
    
    # L2: User profile (TTL: 10 minutes)
    async def get_user(self, user_id: UUID) -> User:
        cache_key = f"user:{user_id}"
        cached = await self.redis.get(cache_key)
        
        if cached:
            return User.parse_raw(cached)
        
        user = await self.db.query(...)
        await self.redis.setex(cache_key, 600, user.json())
        return user
    
    # L3: Avatar metadata (TTL: 1 hour)
    async def get_avatar(self, avatar_id: UUID) -> Avatar:
        cache_key = f"avatar:{avatar_id}"
        cached = await self.redis.get(cache_key)
        
        if cached:
            return Avatar.parse_raw(cached)
        
        avatar = await self.db.query(...)
        await self.redis.setex(cache_key, 3600, avatar.json())
        return avatar
```

**Cache Invalidation**:
```python
async def update_entitlements(tenant_id: UUID, new_entitlements: Entitlements):
    """Update entitlements and invalidate cache"""
    
    # Update database
    await self.db.execute(...)
    
    # Invalidate cache
    await self.redis.delete(f"entitlements:{tenant_id}")
    
    # Publish cache invalidation event
    await self.redis.publish("cache:invalidate", json.dumps({
        "type": "entitlements",
        "tenant_id": str(tenant_id)
    }))
```

### 15.2 Database Optimization

**Query Optimization**:
```sql
-- Use partition pruning
SELECT * FROM tutoring_sessions
WHERE tenant_id = ?
AND started_at >= '2024-01-01'  -- Partition filter
LIMIT 100;

-- Use covering indexes
CREATE INDEX idx_sessions_tenant_status 
ON tutoring_sessions (tenant_id, status, started_at);

-- Avoid SELECT *
SELECT id, tenant_id, user_id, status, started_at
FROM tutoring_sessions
WHERE tenant_id = ?;
```

**Connection Pooling**:
```python
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABRICKS_CONNECTION_STRING,
    poolclass=QueuePool,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=3600
)
```

### 15.3 Media Optimization

**S3 Transfer Acceleration**:
```python
s3_client = boto3.client(
    's3',
    config=Config(
        s3={'use_accelerate_endpoint': True}
    )
)
```

**CloudFront CDN**:
- Cache avatar videos at edge locations
- Signed URLs with 1-hour expiration
- Gzip compression for JSON responses
- Brotli compression for static assets

**Image Optimization**:
```python
from PIL import Image

async def optimize_avatar_photo(image_data: bytes) -> bytes:
    """Optimize avatar photo for storage"""
    
    img = Image.open(BytesIO(image_data))
    
    # Resize to max 1024x1024
    img.thumbnail((1024, 1024), Image.LANCZOS)
    
    # Convert to WebP
    output = BytesIO()
    img.save(output, format='WEBP', quality=85, method=6)
    
    return output.getvalue()
```

---

## 16. Future Enhancements

### 16.1 Phase 2 Features

1. **Multi-Student Group Sessions**
   - Support 2-5 students in same session
   - Collaborative whiteboard
   - Turn-taking management
   - Group quiz competitions

2. **Parent/Teacher Live Observation**
   - Silent observer mode
   - Real-time session monitoring
   - Intervention capability
   - Session recording playback

3. **Advanced Analytics**
   - Learning trajectory visualization
   - Skill gap identification
   - Personalized learning paths
   - Predictive performance modeling

4. **Mobile Native Apps**
   - iOS and Android apps
   - Offline lesson caching
   - Push notifications
   - Mobile-optimized UI

### 16.2 Phase 3 Features

1. **AI Tutor Training**
   - Custom knowledge base upload
   - Fine-tuning on tenant data
   - Domain-specific tutors
   - Multi-language support

2. **VR/AR Integration**
   - VR headset support
   - 3D interactive models
   - Immersive learning environments
   - Spatial audio

3. **Gamification**
   - Achievement badges
   - Leaderboards
   - Streak tracking
   - Reward system

4. **Peer Collaboration**
   - Student-to-student messaging
   - Study groups
   - Peer tutoring
   - Collaborative problem solving

---

## 17. Conclusion

The AI Interactive Tutor design provides a comprehensive, production-ready architecture for real-time voice-enabled tutoring with photorealistic avatars. Key design decisions include:

1. **MCP-First Architecture**: All AI operations flow through the MCP Control Plane, ensuring centralized control, audit trails, and quota enforcement.

2. **Tenant Isolation**: Hard boundaries at every layer (data, media, compute) prevent cross-tenant access and ensure data privacy.

3. **Real-Time Performance**: LiveKit integration provides <500ms voice interaction latency with synchronized visual feedback.

4. **Privacy by Design**: Explicit consent, client-side redaction, and automatic PII removal protect student privacy.

5. **Fail-Closed Security**: Any validation failure blocks execution, preventing security violations.

6. **Atomic Quota Enforcement**: Race-safe quota reservation prevents quota bypass and ensures fair resource allocation.

The design is scalable, secure, and compliant with GDPR, COPPA, and FERPA requirements. The dual testing approach (unit tests + property-based tests) ensures comprehensive correctness validation.

Next steps: Proceed to task creation for implementation planning.

