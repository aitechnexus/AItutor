"""
Cartesia API Client - Voice Cloning and Text-to-Speech

Official Cartesia API documentation: https://docs.cartesia.ai/
"""
import logging
import asyncio
from typing import Any, Dict, List, Optional
import httpx
from uuid import uuid4

logger = logging.getLogger(__name__)


class CartesiaClient:
    """
    Cartesia API Client for voice cloning and text-to-speech
    
    Features:
    - Voice cloning from audio samples
    - High-quality text-to-speech
    - Multiple languages and emotions
    - Streaming support
    - Async/await support
    """
    
    BASE_URL = "https://api.cartesia.ai/v1"
    
    def __init__(self, api_key: str, timeout: int = 60):
        """
        Initialize Cartesia client
        
        Args:
            api_key: Cartesia API key
            timeout: Request timeout in seconds
        """
        self.api_key = api_key
        self.timeout = timeout
        self.client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            headers={
                "X-API-Key": api_key,
                "Content-Type": "application/json"
            },
            timeout=timeout
        )
    
    async def clone_voice(
        self,
        audio_url: str,
        name: str,
        language: str = "en",
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Clone a voice from audio sample
        
        Args:
            audio_url: URL to audio sample (WAV, MP3, or M4A)
            name: Name for the cloned voice
            language: Language code (en, es, fr, de, etc.)
            description: Optional voice description
            
        Returns:
            Cloned voice data
            
        Example:
            {
                "voice_id": "voice_abc123",
                "name": "My Voice",
                "language": "en",
                "status": "ready"
            }
        """
        try:
            response = await self.client.post(
                "/voices/clone",
                json={
                    "audio_url": audio_url,
                    "name": name,
                    "language": language,
                    "description": description or f"Cloned voice: {name}"
                }
            )
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Voice cloned: {data.get('voice_id')}")
            
            return data
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Cartesia API error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Failed to clone voice: {e.response.text}")
        except Exception as e:
            logger.error(f"Cartesia client error: {e}")
            raise
    
    async def get_voice(self, voice_id: str) -> Dict[str, Any]:
        """
        Get voice information
        
        Args:
            voice_id: Voice ID
            
        Returns:
            Voice data
        """
        try:
            response = await self.client.get(f"/voices/{voice_id}")
            response.raise_for_status()
            
            return response.json()
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Cartesia API error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Failed to get voice: {e.response.text}")
        except Exception as e:
            logger.error(f"Cartesia client error: {e}")
            raise
    
    async def list_voices(self) -> List[Dict[str, Any]]:
        """
        List all available voices
        
        Returns:
            List of voice data
        """
        try:
            response = await self.client.get("/voices")
            response.raise_for_status()
            
            data = response.json()
            return data.get("voices", [])
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Cartesia API error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Failed to list voices: {e.response.text}")
        except Exception as e:
            logger.error(f"Cartesia client error: {e}")
            raise
    
    async def synthesize(
        self,
        text: str,
        voice_id: str,
        model: str = "sonic-english",
        output_format: str = "mp3",
        sample_rate: int = 44100,
        emotion: Optional[str] = None,
        speed: float = 1.0
    ) -> bytes:
        """
        Synthesize speech from text
        
        Args:
            text: Text to synthesize
            voice_id: Voice ID to use
            model: Model to use (sonic-english, sonic-multilingual)
            output_format: Audio format (mp3, wav, pcm)
            sample_rate: Sample rate in Hz (8000, 16000, 22050, 24000, 44100)
            emotion: Optional emotion (neutral, happy, sad, angry, surprised)
            speed: Speech speed multiplier (0.5 to 2.0)
            
        Returns:
            Audio data as bytes
        """
        try:
            payload = {
                "text": text,
                "voice_id": voice_id,
                "model": model,
                "output_format": {
                    "container": output_format,
                    "sample_rate": sample_rate
                },
                "speed": speed
            }
            
            if emotion:
                payload["emotion"] = emotion
            
            response = await self.client.post(
                "/tts/bytes",
                json=payload
            )
            response.raise_for_status()
            
            logger.info(f"Speech synthesized: {len(text)} chars, voice={voice_id}")
            
            return response.content
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Cartesia API error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Failed to synthesize speech: {e.response.text}")
        except Exception as e:
            logger.error(f"Cartesia client error: {e}")
            raise
    
    async def synthesize_streaming(
        self,
        text: str,
        voice_id: str,
        model: str = "sonic-english",
        output_format: str = "mp3",
        sample_rate: int = 44100
    ):
        """
        Synthesize speech with streaming (for real-time applications)
        
        Args:
            text: Text to synthesize
            voice_id: Voice ID to use
            model: Model to use
            output_format: Audio format
            sample_rate: Sample rate in Hz
            
        Yields:
            Audio chunks as bytes
        """
        try:
            payload = {
                "text": text,
                "voice_id": voice_id,
                "model": model,
                "output_format": {
                    "container": output_format,
                    "sample_rate": sample_rate
                },
                "stream": True
            }
            
            async with self.client.stream(
                "POST",
                "/tts/bytes",
                json=payload
            ) as response:
                response.raise_for_status()
                
                async for chunk in response.aiter_bytes():
                    if chunk:
                        yield chunk
            
            logger.info(f"Speech streaming completed: voice={voice_id}")
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Cartesia API error: {e.response.status_code}")
            raise Exception(f"Failed to stream speech: {e.response.text}")
        except Exception as e:
            logger.error(f"Cartesia client error: {e}")
            raise
    
    async def delete_voice(self, voice_id: str) -> bool:
        """
        Delete a cloned voice
        
        Args:
            voice_id: Voice ID to delete
            
        Returns:
            True if successful
        """
        try:
            response = await self.client.delete(f"/voices/{voice_id}")
            response.raise_for_status()
            
            logger.info(f"Voice deleted: {voice_id}")
            return True
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Cartesia API error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Failed to delete voice: {e.response.text}")
        except Exception as e:
            logger.error(f"Cartesia client error: {e}")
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
    """Example of using Cartesia client"""
    async with CartesiaClient(api_key="your_api_key") as client:
        # Clone a voice
        voice = await client.clone_voice(
            audio_url="https://example.com/sample.mp3",
            name="My Voice",
            language="en"
        )
        
        # Synthesize speech
        audio_data = await client.synthesize(
            text="Hello, I'm your AI tutor!",
            voice_id=voice["voice_id"],
            emotion="happy"
        )
        
        # Save audio
        with open("output.mp3", "wb") as f:
            f.write(audio_data)
        
        print(f"Audio generated: {len(audio_data)} bytes")
        
        # Streaming example
        chunks = []
        async for chunk in client.synthesize_streaming(
            text="This is streaming speech synthesis.",
            voice_id=voice["voice_id"]
        ):
            chunks.append(chunk)
        
        print(f"Streamed {len(chunks)} chunks")
