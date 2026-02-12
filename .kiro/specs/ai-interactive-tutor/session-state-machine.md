# AI Interactive Tutor - Session State Machine

## Overview

The AI Interactive Tutor operates as a finite state machine with well-defined states and transitions. This document defines the session lifecycle, state transitions, and visual indicators for each state.

## State Diagram

```
┌─────────────┐
│    IDLE     │ ◄──────────────────────────────┐
└──────┬──────┘                                 │
       │ student speaks                         │
       ▼                                        │
┌─────────────┐                                 │
│  LISTENING  │                                 │
└──────┬──────┘                                 │
       │ speech ends                            │
       ▼                                        │
┌─────────────┐                                 │
│  THINKING   │                                 │
└──────┬──────┘                                 │
       │ tool selected                          │
       ▼                                        │
┌─────────────┐                                 │
│   ACTING    │ ◄─────┐ (tool execution)       │
└──────┬──────┘       │                         │
       │ tool complete│                         │
       ▼              │                         │
┌─────────────┐       │                         │
│  SPEAKING   │       │ (multi-tool)            │
└──────┬──────┘       │                         │
       │ speech ends  │                         │
       ▼              │                         │
┌─────────────┐       │                         │
│   WAITING   │ ──────┘ (needs more tools)     │
└──────┬──────┘                                 │
       │ timeout or student speaks              │
       └────────────────────────────────────────┘
```

## State Definitions

### 1. IDLE
**Description**: Session is active but no interaction is happening.

**Entry Conditions**:
- Session just started
- Previous interaction completed and timeout expired
- Student explicitly paused the session

**Visual Indicators**:
- Avatar: Neutral expression, subtle breathing animation
- UI: "Ready to help! Ask me anything." prompt
- Microphone: Inactive but available
- Right Panel: Last content displayed or welcome screen

**Exit Conditions**:
- Student starts speaking → LISTENING
- Student types message → THINKING
- Session timeout (30 minutes) → END

**Duration**: Indefinite (until student interaction or timeout)

---

### 2. LISTENING
**Description**: Actively capturing student's speech.

**Entry Conditions**:
- Student starts speaking (voice activity detected)
- Student clicks "Push to Talk" button

**Visual Indicators**:
- Avatar: Attentive expression, slight head tilt
- UI: Microphone icon pulsing with audio levels
- Transcript: Real-time STT text appearing
- Right Panel: Content remains visible

**Audio Cues**:
- Subtle "listening" chime when entering state
- No background music during listening

**Exit Conditions**:
- Speech ends (silence detected for 1.5 seconds) → THINKING
- Student clicks "Stop" → THINKING
- Timeout (60 seconds of continuous speech) → THINKING

**Duration**: Variable (typically 5-30 seconds)

---

### 3. THINKING
**Description**: Agent is processing student's input and deciding on action.

**Entry Conditions**:
- Speech input received from LISTENING
- Text input received from IDLE
- Tool execution completed and response being formulated

**Visual Indicators**:
- Avatar: Thoughtful expression (hand on chin, eyes looking up)
- UI: "Analyzing..." with animated spinner
- Transcript: Student's utterance displayed
- Right Panel: Content remains visible

**Processing Steps**:
1. STT transcription finalized
2. Context retrieved (session history, student profile)
3. MCP Gateway receives request with tenant context
4. Tenant Guard validates entitlements
5. Agent selects appropriate tool(s)
6. Tool parameters prepared

**Exit Conditions**:
- Tool selected → ACTING
- No tool needed (simple response) → SPEAKING
- Error occurred → SPEAKING (with error message)

**Duration**: 200-1000ms (target <500ms)

---

### 4. ACTING
**Description**: Executing MCP tool(s) to fulfill student's request.

**Entry Conditions**:
- Agent selected tool in THINKING state
- Multi-tool workflow requires additional tool

**Visual Indicators**:
- Avatar: Active expression (gesturing, nodding)
- UI: Tool-specific progress message:
  - "Opening lesson materials..."
  - "Generating practice problems..."
  - "Evaluating your answer..."
  - "Creating a quiz..."
- Progress Bar: For long-running tools (>2 seconds)
- Right Panel: May update with tool results

**Tool Execution Flow**:
```
1. Reserve quota (if tool has cost)
2. Execute tool with tenant context
3. Audit log tool call
4. Process tool result
5. Commit quota reservation
6. Update right panel (if applicable)
```

**Exit Conditions**:
- Tool completed successfully → SPEAKING
- Tool completed, needs another tool → ACTING (loop)
- Tool failed → SPEAKING (with error explanation)

**Duration**: Variable (0.5-10 seconds depending on tool)

**Timeout Handling**:
- Tools >10 seconds show "This is taking longer than expected..." message
- Tools >30 seconds offer cancel button
- Tools >60 seconds auto-cancel with apology

---

### 5. SPEAKING
**Description**: Tutor is delivering verbal response to student.

**Entry Conditions**:
- Tool execution completed in ACTING
- Simple response formulated in THINKING
- Error message needs to be communicated

**Visual Indicators**:
- Avatar: Speaking animation with lip-sync
- UI: Transcript of tutor's speech scrolling
- Audio: TTS output playing
- Right Panel: Synchronized highlights/animations

**Speech Synchronization**:
- TTS generates phoneme timestamps
- Avatar lip-sync driven by phonemes
- Right panel highlights triggered by speech markers
- Pointer/arrow animations follow explanation

**Student Controls**:
- Pause button (pauses speech and avatar)
- Speed control (0.75x, 1x, 1.25x, 1.5x)
- Skip button (for long explanations)
- Interrupt (student can speak to interrupt)

**Exit Conditions**:
- Speech completed → WAITING
- Student interrupts → LISTENING
- Student pauses → IDLE

**Duration**: Variable (typically 5-60 seconds)

---

### 6. WAITING
**Description**: Tutor finished speaking and waiting for student response.

**Entry Conditions**:
- Speech completed in SPEAKING state
- Tool execution completed but expecting student action

**Visual Indicators**:
- Avatar: Expectant expression, slight smile
- UI: "Your turn!" or context-specific prompt:
  - "Try solving this problem"
  - "What do you think?"
  - "Any questions?"
- Microphone: Active and ready
- Right Panel: Interactive content (quiz, problem, etc.)

**Timeout Behavior**:
- After 10 seconds: Avatar gives encouraging prompt
  - "Take your time!"
  - "Need a hint?"
- After 30 seconds: Avatar offers help
  - "Would you like me to explain again?"
  - "Should I give you a hint?"
- After 60 seconds: Return to IDLE

**Exit Conditions**:
- Student speaks → LISTENING
- Student types → THINKING
- Student clicks interactive element → ACTING
- Timeout (60 seconds) → IDLE

**Duration**: Variable (typically 5-60 seconds)

---

## Special States

### ERROR
**Description**: An error occurred that prevents normal operation.

**Entry Conditions**:
- Tool execution failed
- Network connectivity lost
- Quota exceeded
- Tenant Guard blocked request

**Visual Indicators**:
- Avatar: Apologetic expression
- UI: Error message with retry option
- Right Panel: Content remains visible

**Error Types**:
```yaml
quota_exceeded:
  message: "You've reached your session limit. Please upgrade to continue."
  retry_allowed: false
  action: "Upgrade Plan"

network_error:
  message: "Connection lost. Trying to reconnect..."
  retry_allowed: true
  action: "Retry"

tool_failure:
  message: "I had trouble with that. Let me try a different approach."
  retry_allowed: true
  action: "Continue"

tenant_guard_blocked:
  message: "Access denied. Please contact your administrator."
  retry_allowed: false
  action: "Contact Support"
```

**Exit Conditions**:
- Student clicks retry → THINKING
- Student dismisses error → IDLE
- Auto-recovery successful → Previous state

---

### PAUSED
**Description**: Student explicitly paused the session.

**Entry Conditions**:
- Student clicks "Pause" button
- Student navigates away from page

**Visual Indicators**:
- Avatar: Frozen in neutral pose
- UI: Large "Paused" overlay with resume button
- Audio: All audio muted
- Right Panel: Content remains visible but dimmed

**Exit Conditions**:
- Student clicks "Resume" → IDLE
- Session timeout (30 minutes) → END

---

### END
**Description**: Session is ending or has ended.

**Entry Conditions**:
- Student clicks "End Session"
- Session timeout (30 minutes of inactivity)
- Quota exhausted
- Scheduled session time expired

**Visual Indicators**:
- Avatar: Waving goodbye animation
- UI: "Session ending..." message
- Summary: Brief recap of session

**Cleanup Actions**:
1. Generate session summary (if enabled)
2. Save session transcript
3. Update usage metrics
4. Release LiveKit resources
5. Audit log session end

**Exit Conditions**:
- Cleanup complete → Session closed
- Student clicks "Start New Session" → IDLE (new session)

---

## State Transition Rules

### General Rules
1. **Never fake progress**: Always show real agent states
2. **Interruptible**: Student can interrupt SPEAKING state
3. **Timeout protection**: All states have maximum duration
4. **Error recovery**: Errors transition to ERROR state, not crash
5. **Audit everything**: All state transitions logged

### Transition Timing
```yaml
IDLE → LISTENING: Immediate (voice activity detected)
LISTENING → THINKING: 1.5s silence or manual stop
THINKING → ACTING: <500ms (target)
ACTING → SPEAKING: Variable (tool-dependent)
SPEAKING → WAITING: Immediate (speech ends)
WAITING → IDLE: 60s timeout
```

### Multi-Tool Workflows
Some student requests require multiple tools:

**Example: "Quiz me on fractions"**
```
THINKING → ACTING (generate_practice)
         → ACTING (open_lesson with problems)
         → SPEAKING ("Here are 5 fraction problems...")
         → WAITING (student solves)
         → LISTENING (student answers)
         → THINKING
         → ACTING (evaluate_answer)
         → SPEAKING ("Great job! That's correct because...")
         → WAITING
```

---

## Visual Indicator Specifications

### Avatar Expressions
```yaml
idle:
  expression: neutral
  animation: subtle_breathing
  blink_rate: 3-5 per minute

listening:
  expression: attentive
  animation: head_tilt_slight
  blink_rate: 2-3 per minute

thinking:
  expression: thoughtful
  animation: hand_on_chin, eyes_up
  blink_rate: 1-2 per minute

acting:
  expression: active
  animation: nodding, gesturing
  blink_rate: 4-6 per minute

speaking:
  expression: engaged
  animation: lip_sync, natural_gestures
  blink_rate: 3-5 per minute

waiting:
  expression: expectant
  animation: slight_smile, head_tilt
  blink_rate: 3-4 per minute

error:
  expression: apologetic
  animation: slight_frown, shrug
  blink_rate: 2-3 per minute
```

### UI Progress Messages
```yaml
thinking:
  - "Analyzing your question..."
  - "Let me think about that..."
  - "Processing..."

acting:
  open_lesson: "Opening lesson materials..."
  play_animation: "Loading animation..."
  start_quiz: "Preparing quiz..."
  generate_practice: "Creating practice problems..."
  hint: "Thinking of a helpful hint..."
  evaluate_answer: "Checking your answer..."
  summarize_session: "Generating session summary..."
  create_homework_pack: "Building practice worksheet..."

speaking:
  - "Explaining..."
  - (transcript scrolling)

waiting:
  - "Your turn!"
  - "Try solving this problem"
  - "What do you think?"
  - "Any questions?"
```

### Audio Cues
```yaml
state_entry:
  listening: subtle_chime.mp3 (200ms)
  thinking: none
  acting: none
  speaking: none
  waiting: gentle_prompt.mp3 (300ms)

state_exit:
  listening: none
  thinking: none
  acting: success_chime.mp3 (150ms) if tool succeeded
  speaking: none
  waiting: none

errors:
  quota_exceeded: error_tone.mp3 (400ms)
  network_error: disconnect_sound.mp3 (300ms)
  tool_failure: gentle_error.mp3 (250ms)
```

---

## Implementation Notes

### State Management (Frontend)
```typescript
type SessionState = 
  | 'idle'
  | 'listening'
  | 'thinking'
  | 'acting'
  | 'speaking'
  | 'waiting'
  | 'error'
  | 'paused'
  | 'end';

interface StateContext {
  currentState: SessionState;
  previousState: SessionState;
  stateEnteredAt: Date;
  toolInProgress?: string;
  errorDetails?: ErrorInfo;
}

const stateMachine = createMachine({
  id: 'tutorSession',
  initial: 'idle',
  states: {
    idle: {
      on: {
        VOICE_ACTIVITY: 'listening',
        TEXT_INPUT: 'thinking'
      }
    },
    listening: {
      on: {
        SILENCE_DETECTED: 'thinking',
        STOP_BUTTON: 'thinking'
      }
    },
    // ... other states
  }
});
```

### State Management (Backend)
```python
class SessionStateMachine:
    def __init__(self, session_id: UUID):
        self.session_id = session_id
        self.current_state = SessionState.IDLE
        self.state_history = []
    
    async def transition(self, new_state: SessionState, context: dict):
        """Transition to new state with audit logging"""
        old_state = self.current_state
        self.current_state = new_state
        
        # Audit log
        await self.audit_log({
            "session_id": self.session_id,
            "transition": f"{old_state} → {new_state}",
            "context": context,
            "timestamp": datetime.utcnow()
        })
        
        # Emit state change event
        await self.emit_state_change(old_state, new_state, context)
```

---

## Testing State Transitions

### Unit Tests
```python
@pytest.mark.asyncio
async def test_idle_to_listening_transition():
    """Test transition from IDLE to LISTENING on voice activity"""
    sm = SessionStateMachine(session_id=uuid4())
    assert sm.current_state == SessionState.IDLE
    
    await sm.transition(SessionState.LISTENING, {"trigger": "voice_activity"})
    assert sm.current_state == SessionState.LISTENING

@pytest.mark.asyncio
async def test_thinking_to_acting_with_tool():
    """Test transition from THINKING to ACTING when tool selected"""
    sm = SessionStateMachine(session_id=uuid4())
    await sm.transition(SessionState.THINKING, {})
    
    await sm.transition(SessionState.ACTING, {
        "tool": "generate_practice",
        "params": {"level": 5, "topic": "fractions", "count": 5}
    })
    
    assert sm.current_state == SessionState.ACTING
```

### Integration Tests
```python
@pytest.mark.asyncio
async def test_full_interaction_flow():
    """Test complete interaction: IDLE → LISTENING → THINKING → ACTING → SPEAKING → WAITING"""
    session = await create_session()
    
    # Student speaks
    await session.handle_voice_activity()
    assert session.state == SessionState.LISTENING
    
    # Speech ends
    await session.handle_silence()
    assert session.state == SessionState.THINKING
    
    # Tool selected
    await session.handle_tool_selection("generate_practice")
    assert session.state == SessionState.ACTING
    
    # Tool completes
    await session.handle_tool_completion()
    assert session.state == SessionState.SPEAKING
    
    # Speech ends
    await session.handle_speech_end()
    assert session.state == SessionState.WAITING
```

---

## Monitoring and Observability

### Metrics to Track
```yaml
state_durations:
  - metric: session_state_duration_seconds
    labels: [state, session_id, tenant_id]
    type: histogram

state_transitions:
  - metric: session_state_transitions_total
    labels: [from_state, to_state, tenant_id]
    type: counter

state_errors:
  - metric: session_state_errors_total
    labels: [state, error_type, tenant_id]
    type: counter

tool_execution_time:
  - metric: tool_execution_duration_seconds
    labels: [tool_name, tenant_id]
    type: histogram
```

### Alerts
```yaml
high_thinking_latency:
  condition: p95(session_state_duration_seconds{state="thinking"}) > 1.0
  severity: warning
  message: "Thinking state latency above 1 second"

high_tool_failure_rate:
  condition: rate(session_state_errors_total{state="acting"}) > 0.05
  severity: critical
  message: "Tool execution failure rate above 5%"

stuck_sessions:
  condition: session_state_duration_seconds{state="acting"} > 60
  severity: warning
  message: "Session stuck in ACTING state for >60 seconds"
```

---

## Future Enhancements

1. **Adaptive Timeouts**: Adjust timeouts based on student age/grade level
2. **Emotion Detection**: Detect student frustration and adjust teaching style
3. **Multi-Modal Input**: Support simultaneous voice + screen sharing
4. **Collaborative Sessions**: Multiple students in same session
5. **Offline Mode**: Cache lessons for offline tutoring
6. **State Persistence**: Resume sessions across page reloads
