"""
Hedra API Client - Avatar Video Generation

Official Hedra API documentation: https://docs.hedra.com/
"""
import logging
import asyncio
from typing import Any, Dict, Optional
import httpx
from uuid import uuid4

logger = logging.getLogger(__name__)


class HedraClient:
    """
    Hedra API Client for photorealistic avatar video generation
    
    Features:
    - Character creation from images
    - Voice-driven video generation
    - Emotion control
    - Async/await support
    """
    
    BASE_URL = "https://api.hedra.com/v1"
    
    def __init__(self, api_key: str, timeout: int = 300):
        """
        Initialize Hedra client
        
        Args:
            api_key: Hedra API key
            timeout: Request timeout in seconds (default: 300 for video generation)
        """
        self.api_key = api_key
        self.timeout = timeout
        self.client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            timeout=timeout
        )
    
    async def create_character(
        self,
        image_url: str,
        name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a character from an image
        
        Args:
            image_url: URL to character image
            name: Optional character name
            
        Returns:
            Character data with character_id
            
        Example:
            {
                "character_id": "char_abc123",
                "name": "My Avatar",
                "status": "ready",
                "image_url": "https://..."
            }
        """
        try:
            response = await self.client.post(
                "/characters",
                json={
                    "image_url": image_url,
                    "name": name or f"Character {uuid4()}"
                }
            )
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Character created: {data.get('character_id')}")
            
            return data
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Hedra API error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Failed to create character: {e.response.text}")
        except Exception as e:
            logger.error(f"Hedra client error: {e}")
            raise
    
    async def generate_video(
        self,
        character_id: str,
        audio_url: Optional[str] = None,
        text: Optional[str] = None,
        voice_id: Optional[str] = None,
        emotion: str = "neutral",
        aspect_ratio: str = "16:9"
    ) -> Dict[str, Any]:
        """
        Generate avatar video with audio or text
        
        Args:
            character_id: Character ID from create_character
            audio_url: URL to audio file (optional if text provided)
            text: Text to synthesize (optional if audio_url provided)
            voice_id: Voice ID for text-to-speech (required if text provided)
            emotion: Avatar emotion (neutral, happy, sad, angry, surprised)
            aspect_ratio: Video aspect ratio (16:9, 9:16, 1:1)
            
        Returns:
            Video generation job data
            
        Example:
            {
                "job_id": "job_xyz789",
                "status": "processing",
                "character_id": "char_abc123"
            }
        """
        if not audio_url and not text:
            raise ValueError("Either audio_url or text must be provided")
        
        if text and not voice_id:
            raise ValueError("voice_id required when using text")
        
        try:
            payload = {
                "character_id": character_id,
                "emotion": emotion,
                "aspect_ratio": aspect_ratio
            }
            
            if audio_url:
                payload["audio_url"] = audio_url
            else:
                payload["text"] = text
                payload["voice_id"] = voice_id
            
            response = await self.client.post(
                "/videos/generate",
                json=payload
            )
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Video generation started: {data.get('job_id')}")
            
            return data
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Hedra API error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Failed to generate video: {e.response.text}")
        except Exception as e:
            logger.error(f"Hedra client error: {e}")
            raise
    
    async def get_video_status(self, job_id: str) -> Dict[str, Any]:
        """
        Get video generation job status
        
        Args:
            job_id: Job ID from generate_video
            
        Returns:
            Job status data
            
        Example:
            {
                "job_id": "job_xyz789",
                "status": "completed",
                "video_url": "https://...",
                "duration_seconds": 30
            }
        """
        try:
            response = await self.client.get(f"/videos/jobs/{job_id}")
            response.raise_for_status()
            
            data = response.json()
            return data
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Hedra API error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Failed to get video status: {e.response.text}")
        except Exception as e:
            logger.error(f"Hedra client error: {e}")
            raise
    
    async def wait_for_video(
        self,
        job_id: str,
        poll_interval: int = 5,
        max_wait: int = 300
    ) -> Dict[str, Any]:
        """
        Wait for video generation to complete
        
        Args:
            job_id: Job ID from generate_video
            poll_interval: Seconds between status checks
            max_wait: Maximum seconds to wait
            
        Returns:
            Completed job data with video_url
            
        Raises:
            TimeoutError: If max_wait exceeded
            Exception: If job failed
        """
        elapsed = 0
        
        while elapsed < max_wait:
            status = await self.get_video_status(job_id)
            
            if status["status"] == "completed":
                logger.info(f"Video generation completed: {job_id}")
                return status
            
            if status["status"] == "failed":
                error = status.get("error", "Unknown error")
                logger.error(f"Video generation failed: {job_id} - {error}")
                raise Exception(f"Video generation failed: {error}")
            
            # Still processing
            await asyncio.sleep(poll_interval)
            elapsed += poll_interval
        
        raise TimeoutError(f"Video generation timeout after {max_wait}s: {job_id}")
    
    async def download_video(self, video_url: str) -> bytes:
        """
        Download generated video
        
        Args:
            video_url: Video URL from completed job
            
        Returns:
            Video data as bytes
        """
        try:
            response = await self.client.get(video_url)
            response.raise_for_status()
            
            return response.content
            
        except Exception as e:
            logger.error(f"Failed to download video: {e}")
            raise
    
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()


# Example usage
async def example_usage():
    """Example of using Hedra client"""
    async with HedraClient(api_key="your_api_key") as client:
        # Create character
        character = await client.create_character(
            image_url="https://example.com/avatar.jpg",
            name="My Avatar"
        )
        
        # Generate video with text
        job = await client.generate_video(
            character_id=character["character_id"],
            text="Hello, I'm your AI tutor!",
            voice_id="voice_123",
            emotion="happy"
        )
        
        # Wait for completion
        result = await client.wait_for_video(job["job_id"])
        
        # Download video
        video_data = await client.download_video(result["video_url"])
        
        print(f"Video generated: {len(video_data)} bytes")
