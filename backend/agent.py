import logging
import os
import asyncio
import json
import sys
from uuid import UUID
from dotenv import load_dotenv
from livekit.agents import (
    AutoSubscribe,
    JobContext,
    WorkerOptions,
    cli,
    llm,
)
from livekit.agents.voice import Agent, AgentSession
from livekit.plugins import deepgram, google, cartesia, silero, hedra
from PIL import Image

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.services.tenant_aware_ai_service import TenantAwareAIService
from app.core.exceptions import TenantNotFoundError, RateLimitExceeded, AIServiceError

load_dotenv()

logger = logging.getLogger("aitutor-agent")

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")

# Initialize tenant-aware AI service
tenant_ai_service = TenantAwareAIService()

def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def build_lesson_context(lesson_content: dict) -> str:
    """Build context string including H5P content info"""
    if not lesson_content:
        return "No lesson content available."
    
    context = f"Lesson: {lesson_content.get('lesson_title', 'Unknown')}\n"
    
    chapters = lesson_content.get('chapters', [])
    if chapters:
        context += f"Total Chapters: {len(chapters)}\n"
        for chapter in chapters:
            slides = chapter.get('slides', [])
            context += f"\nChapter {chapter.get('chapterNumber')}: {chapter.get('title')}\n"
            context += f"  Slides: {len(slides)}\n"
            
            # List H5P interactive content
            h5p_slides = [s for s in slides if s.get('h5p_content')]
            if h5p_slides:
                context += f"  Interactive Activities: {len(h5p_slides)}\n"
                for slide in h5p_slides:
                    h5p_type = slide.get('h5p_content', {}).get('type', 'unknown')
                    context += f"    - {slide.get('title')}: {h5p_type}\n"
    
    return context

async def entrypoint(ctx: JobContext):
    logger.info(f"connecting to room {ctx.room.name}")
    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)
    
    participant = await ctx.wait_for_participant()
    logger.info(f"starting voice assistant for participant {participant.identity}")
    
    # Extract tenant_id and lesson_id from room name
    # Expected format: "tenant-{tenant_id}-lesson-{lesson_id}" or "lesson-{lesson_id}-tenant-{tenant_id}"
    tenant_id = tenant_ai_service.extract_tenant_from_room_name(ctx.room.name)
    if not tenant_id:
        logger.error(f"Could not extract tenant_id from room name: {ctx.room.name}")
        # Fallback to legacy format for backward compatibility
        lesson_id = ctx.room.name.replace("lesson-", "") if ctx.room.name.startswith("lesson-") else None
    else:
        # Extract lesson_id from room name
        parts = ctx.room.name.split('-')
        lesson_id = None
        for i, part in enumerate(parts):
            if part == 'lesson' and i + 1 < len(parts):
                lesson_id = parts[i + 1]
                break
    
    logger.info(f"Extracted tenant_id: {tenant_id}, lesson_id: {lesson_id}")
    
    # Get tenant-specific AI configuration if tenant_id is available
    tenant_config = None
    if tenant_id:
        try:
            tenant_config = await tenant_ai_service.get_tenant_ai_config(tenant_id)
            if tenant_config:
                logger.info(f"Using tenant-specific AI config for tenant {tenant_id}")
            else:
                logger.info(f"No custom AI config found for tenant {tenant_id}, using defaults")
        except Exception as e:
            logger.warning(f"Failed to get tenant AI config: {e}")
    
    lesson_content = None
    
    if lesson_id:
        # Try tenant-specific lesson path first, then fallback to global
        lesson_paths = []
        if tenant_id:
            lesson_paths.append(os.path.join(os.path.dirname(__file__), f"tenants/{tenant_id}/lessons/lesson_{lesson_id}.json"))
        lesson_paths.append(os.path.join(os.path.dirname(__file__), f"lesson_{lesson_id}.json"))
        
        for lesson_data_path in lesson_paths:
            if os.path.exists(lesson_data_path):
                try:
                    with open(lesson_data_path, "r") as f:
                        lesson_content = json.load(f)
                    
                    # Log chapter structure if available
                    if lesson_content.get('chapters'):
                        total_slides = sum(len(ch.get('slides', [])) for ch in lesson_content['chapters'])
                        logger.info(f"✅ Loaded lesson content: {lesson_content.get('lesson_title', 'Unknown')} with {len(lesson_content['chapters'])} chapters ({total_slides} total slides)")
                    elif lesson_content.get('slides'):
                        logger.info(f"✅ Loaded lesson content: {lesson_content.get('lesson_title', 'Unknown')} with {len(lesson_content['slides'])} slides")
                    break
                except Exception as e:
                    logger.error(f"Failed to load lesson content from {lesson_data_path}: {e}")
    
    # Get student and avatar names from lesson content or tenant config
    student_name = lesson_content.get('student_name', 'Student') if lesson_content else 'Student'
    
    # Use tenant-specific avatar name if available
    if tenant_config and tenant_config.avatar_name:
        avatar_name = tenant_config.avatar_name
    else:
        avatar_name = lesson_content.get('avatar_name', 'AITutor') if lesson_content else 'AITutor'
    
    # Build system prompt with lesson context
    system_prompt = (
        f"You are a helpful and knowledgeable AI tutor named '{avatar_name}'. "
        f"You are teaching a student named '{student_name}'. "
        "You are kind, patient, and engaging. "
        f"Always address the student by their name '{student_name}' when speaking to them. "
        "Keep your responses concise and encouraging.\n\n"
        
        "INTERACTIVE CONTENT GUIDANCE:\n"
        "- When a slide has H5P interactive content (quiz, drag-drop, etc.), "
        "guide the student to interact with it.\n"
        "- After they complete interactive activities, provide feedback and encouragement.\n"
        "- Reference OER resources when explaining concepts.\n"
        "- Use the slide content and speaker notes to guide your teaching.\n\n"
        
        f"{build_lesson_context(lesson_content)}"
    )
    
    # Handle chapters structure (new) or slides structure (backward compatibility)
    slides = []
    chapters = lesson_content.get('chapters', []) if lesson_content else []
    
    if chapters:
        # New structure: chapters with slides
        system_prompt += f"\n\nYou are teaching: {lesson_content.get('lesson_title', 'this lesson')}."
        system_prompt += f"\n\nYou have {len(chapters)} chapters to present. Each chapter contains multiple slides."
        system_prompt += "\n\nIMPORTANT: You can see the slides! The student is viewing them on their screen. When you explain a slide, reference specific elements, diagrams, or text that appears on that slide."
        system_prompt += "\n\nWhen presenting:"
        system_prompt += "\n1. Announce which chapter and slide you're on (e.g., 'Let's look at Chapter 1, slide 2')"
        system_prompt += "\n2. Point out key visual elements, diagrams, or text on the slide"
        system_prompt += "\n3. Explain the concepts clearly and engagingly"
        system_prompt += "\n4. Ask if the student understands before moving on"
        system_prompt += "\n\nLesson structure:\n"
        slide_count = 0
        for ch_idx, chapter in enumerate(chapters[:10], 1):  # Limit to 10 chapters
            ch_title = chapter.get('title', f'Chapter {ch_idx}')
            ch_slides = chapter.get('slides', [])
            system_prompt += f"\n--- Chapter {ch_idx}: {ch_title} ({len(ch_slides)} slides) ---\n"
            for slide_idx, slide in enumerate(ch_slides[:5], 1):  # Show first 5 slides per chapter
                slide_count += 1
                title = slide.get('title', f'Slide {slide_idx}')
                notes = slide.get('speaker_notes', '')[:200]
                system_prompt += f"  Slide {slide_idx}: {title}\n"
                system_prompt += f"  Notes: {notes}\n"
            if len(ch_slides) > 5:
                system_prompt += f"  ... and {len(ch_slides) - 5} more slides in this chapter\n"
        if len(chapters) > 10:
            system_prompt += f"\n... and {len(chapters) - 10} more chapters (continue guiding through them sequentially)."
        # Flatten slides for data channel handling
        slides = [s for ch in chapters for s in ch.get('slides', [])]
    elif lesson_content and lesson_content.get('slides'):
        # Backward compatibility: flat slides structure
        slides = lesson_content['slides']
        system_prompt += f"\n\nYou are teaching: {lesson_content.get('lesson_title', 'this lesson')}."
        system_prompt += f"\n\nYou have {len(slides)} slides to present. Guide the student through each slide sequentially."
        system_prompt += "\n\nIMPORTANT: You can see the slides! The student is viewing them on their screen. When you explain a slide, reference specific elements, diagrams, or text that appears on that slide."
        system_prompt += "\n\nWhen presenting a slide:"
        system_prompt += "\n1. Announce which slide you're on (e.g., 'Let's look at slide 1')"
        system_prompt += "\n2. Point out key visual elements, diagrams, or text on the slide"
        system_prompt += "\n3. Explain the concepts clearly and engagingly"
        system_prompt += "\n4. Ask if the student understands before moving on"
        system_prompt += "\n\nSlide content (you can see these on the student's screen):\n"
        for i, slide in enumerate(slides[:15], 1):  # Increased to 15 slides
            title = slide.get('title', f'Slide {i}')
            notes = slide.get('speaker_notes', '')[:300]  # Increased note length
            visual = slide.get('visual_svg', '')[:100] if slide.get('visual_svg') else 'Visual diagram/chart'
            system_prompt += f"\n--- Slide {i}: {title} ---\n"
            system_prompt += f"Visual: {visual}\n"
            system_prompt += f"Content: {notes}\n"
        if len(slides) > 15:
            system_prompt += f"\n... and {len(slides) - 15} more slides (continue guiding through them sequentially)."
    
    chat_ctx = llm.ChatContext()
    chat_ctx.items.append(llm.ChatMessage(
        role="system",
        content=[(system_prompt)]
    ))

    # Load Voice ID from tenant config, then global config, then env
    config = load_config()
    cartesia_voice_id = None
    
    if tenant_config and tenant_config.cartesia_voice_id:
        cartesia_voice_id = tenant_config.cartesia_voice_id
        logger.info(f"Using tenant-specific Cartesia Voice ID for tenant {tenant_id}")
    else:
        cartesia_voice_id = config.get("cartesia_voice_id") or os.getenv("CARTESIA_VOICE_ID")
        logger.info(f"Using default Cartesia Voice ID")
    
    logger.info(f"Using Cartesia Voice ID: {cartesia_voice_id}")

    # Configure LLM with tenant-specific settings
    llm_model = "gemini-2.0-flash-exp"  # Default
    llm_temperature = 0.7  # Default
    
    if tenant_config:
        if tenant_config.gemini_model:
            llm_model = tenant_config.gemini_model
        if tenant_config.gemini_temperature is not None:
            llm_temperature = tenant_config.gemini_temperature
        logger.info(f"Using tenant-specific LLM config: model={llm_model}, temperature={llm_temperature}")

    agent = Agent(
        instructions="You are a helpful and knowledgeable AI tutor named 'AITutor'. You are kind, patient, and engaging. Keep your responses concise and encouraging.",
        vad=silero.VAD.load(),
        stt=deepgram.STT(),
        llm=google.LLM(model=llm_model, temperature=llm_temperature),
        tts=cartesia.TTS(voice=cartesia_voice_id) if cartesia_voice_id else cartesia.TTS(),
        chat_ctx=chat_ctx,
    )
    
    session = AgentSession()
    
    # --- HEDRA AVATAR ---
    hedra_api_key = os.getenv("HEDRA_API_KEY")
    hedra_character_id = os.getenv("HEDRA_CHARACTER_ID")
    
    # Check for tenant-specific custom avatar first, then global avatar
    avatar_image_paths = []
    if tenant_id:
        avatar_image_paths.append(os.path.join(os.path.dirname(__file__), f"tenants/{tenant_id}/avatars/avatar.jpg"))
        avatar_image_paths.append(os.path.join(os.path.dirname(__file__), f"tenants/{tenant_id}/avatars/avatar.png"))
    avatar_image_paths.append(os.path.join(os.path.dirname(__file__), "avatar.jpg"))
    avatar_image_paths.append(os.path.join(os.path.dirname(__file__), "avatar.png"))
    
    custom_avatar_image = None
    used_avatar_path = None
    
    for avatar_path in avatar_image_paths:
        if os.path.exists(avatar_path):
            try:
                logger.info(f"Found custom avatar image at {avatar_path}")
                custom_avatar_image = Image.open(avatar_path)
                used_avatar_path = avatar_path
                break
            except Exception as e:
                logger.error(f"Failed to load custom avatar image from {avatar_path}: {e}")

    # Use tenant-specific character ID if available
    if tenant_config and tenant_config.hedra_character_id:
        hedra_character_id = tenant_config.hedra_character_id
        logger.info(f"Using tenant-specific Hedra Character ID for tenant {tenant_id}")

    if hedra_api_key:
        try:
            if custom_avatar_image:
                logger.info(f"Configuring Hedra Avatar with Custom Uploaded Image: {used_avatar_path}")
                avatar = hedra.AvatarSession(
                    api_key=hedra_api_key,
                    avatar_image=custom_avatar_image
                )
                
                # Record avatar usage if tenant context is available
                if tenant_id and participant.identity:
                    try:
                        # Extract user_id from participant identity (format: "user-{user_id}")
                        user_id = None
                        if participant.identity.startswith("user-"):
                            user_id = UUID(participant.identity.replace("user-", ""))
                        
                        if user_id:
                            # This would be recorded when avatar generation actually happens
                            logger.info(f"Avatar session started for tenant {tenant_id}, user {user_id}")
                    except Exception as e:
                        logger.warning(f"Could not extract user_id from participant identity: {e}")
                        
            elif hedra_character_id:
                logger.info(f"Configuring Hedra Avatar with Character ID: {hedra_character_id}")
                avatar = hedra.AvatarSession(
                    api_key=hedra_api_key,
                    avatar_id=hedra_character_id
                )
            else:
                logger.warning("No Avatar Image or Character ID found for Hedra.")
                avatar = None

            if avatar:
                await avatar.start(session, room=ctx.room)
                logger.info("✅ Hedra Avatar started successfully")
        except Exception as e:
            logger.error(f"❌ Failed to start Hedra Avatar: {e}", exc_info=True)
    else:
        logger.warning(f"Hedra API key missing.")

    await session.start(agent, room=ctx.room)
    
    logger.info("Agent started (VoicePipeline + Hedra)")
    
    # Track AI usage for tutoring sessions if tenant context is available
    async def track_ai_interaction(interaction_type: str, content: str, tokens_used: int = 0):
        """Track AI interactions for billing and analytics"""
        if tenant_id and participant.identity:
            try:
                # Extract user_id from participant identity
                user_id = None
                if participant.identity.startswith("user-"):
                    user_id = UUID(participant.identity.replace("user-", ""))
                
                if user_id:
                    # Create a mock AIUsageResult for tracking
                    from app.services.ai_service_proxy import AIUsageResult
                    from decimal import Decimal
                    
                    # Estimate cost based on tokens (rough estimate)
                    estimated_cost = Decimal(str(tokens_used * 0.00002)) if tokens_used > 0 else Decimal('0.001')
                    
                    usage_result = AIUsageResult(
                        result=content[:100] + "..." if len(content) > 100 else content,
                        tokens_used=tokens_used,
                        duration_seconds=1.0,  # Rough estimate
                        cost=estimated_cost,
                        service="gemini",
                        operation=interaction_type
                    )
                    
                    await tenant_ai_service.record_ai_usage(
                        tenant_id=tenant_id,
                        user_id=user_id,
                        result=usage_result,
                        operation_context={
                            "session_type": "tutoring",
                            "room_name": ctx.room.name,
                            "content_length": len(content)
                        }
                    )
                    
                    logger.debug(f"Tracked AI usage: {interaction_type}, tokens: {tokens_used}, cost: ${estimated_cost}")
            except Exception as e:
                logger.warning(f"Failed to track AI usage: {e}")
    
    # Override agent's say method to track usage
    original_say = session.say
    async def tracked_say(text: str, **kwargs):
        # Estimate tokens (rough approximation: 1 token ≈ 4 characters)
        estimated_tokens = len(text) // 4
        await track_ai_interaction("tutoring_response", text, estimated_tokens)
        return await original_say(text, **kwargs)
    
    session.say = tracked_say
    
    # Listen for slide change events and H5P completion via data channel
    async def handle_data_received(data: bytes, participant, kind, topic):
        try:
            message = json.loads(data.decode('utf-8'))
            msg_type = message.get('type')
            
            if msg_type == 'h5p_completed':
                # Handle H5P activity completion
                score = message.get('score', 0)
                max_score = message.get('maxScore', 100)
                slide_idx = message.get('slideIndex', 0)
                chapter_idx = message.get('chapterIndex', 0)
                
                percentage = (score / max_score * 100) if max_score > 0 else 0
                
                if percentage >= 70:
                    feedback = f"Excellent work, {student_name}! You scored {score} out of {max_score} ({percentage:.0f}%). You really understand this concept well!"
                elif percentage >= 50:
                    feedback = f"Good effort, {student_name}! You scored {score} out of {max_score} ({percentage:.0f}%). Let's review the concepts you missed."
                else:
                    feedback = f"Don't worry, {student_name}! You scored {score} out of {max_score} ({percentage:.0f}%). Let me explain the concepts again so you can understand them better."
                
                logger.info(f"🎮 H5P completed: {score}/{max_score} ({percentage:.0f}%)")
                await session.say(feedback, allow_interruptions=True)
                return
            
            if msg_type == 'slide_change':
                slide_idx = message.get('slideIndex', 0)
                chapter_idx = message.get('chapterIndex')
                slide_title = message.get('slideTitle', '')
                chapter_title = message.get('chapterTitle', '')
                speaker_notes = message.get('speakerNotes', '')
                
                # Handle chapters structure
                if chapters and chapter_idx is not None:
                    logger.info(f"📊 Chapter {chapter_idx + 1}, Slide {slide_idx + 1}: {slide_title}")
                    if speaker_notes:
                        narration = f"Great! Let's look at Chapter {chapter_idx + 1}: {chapter_title}, slide {slide_idx + 1}: {slide_title}. {speaker_notes}"
                    else:
                        narration = f"Let's move to Chapter {chapter_idx + 1}, slide {slide_idx + 1}: {slide_title}."
                else:
                    logger.info(f"📊 Slide changed to {slide_idx + 1}: {slide_title}")
                    if speaker_notes:
                        narration = f"Now let's look at slide {slide_idx + 1}: {slide_title}. {speaker_notes}"
                    else:
                        narration = f"Let's move to slide {slide_idx + 1}: {slide_title}."
                
                # Narrate the slide
                await session.say(narration, allow_interruptions=True)
        except Exception as e:
            logger.error(f"Error processing slide change: {e}")
    
    # Register data channel listener
    @ctx.room.on("data_received")
    def on_data_received(data: bytes, participant, kind, topic):
        asyncio.create_task(handle_data_received(data, participant, kind, topic))
    
    # Wake Up Greeting
    try:
        if chapters:
            total_slides = sum(len(ch.get('slides', [])) for ch in chapters)
            greeting = f"Hello {student_name}! I am {avatar_name}. I'm excited to teach you about {lesson_content.get('lesson_title', 'this lesson')}. I'll guide you through {len(chapters)} chapters with {total_slides} slides total. Let's begin with Chapter 1!"
        elif lesson_content and lesson_content.get('slides'):
            greeting = f"Hello {student_name}! I am {avatar_name}. I'm excited to teach you about {lesson_content.get('lesson_title', 'this lesson')}. I'll guide you through {len(lesson_content['slides'])} slides. Let's begin with the first slide!"
        else:
            greeting = f"Hello {student_name}! I am {avatar_name}. I am ready to help you learn."
        await session.say(greeting, allow_interruptions=True)
    except Exception as e:
        logger.error(f"Failed to say greeting: {e}")
    
    close_future = asyncio.Future()
    @session.on("close")
    def on_close(event):
        if not close_future.done():
            close_future.set_result(None)
            
    await close_future

if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))