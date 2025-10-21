import time
import threading
import json
import asyncio
import random
import logging
from typing import Dict, Any, Optional
from google import genai
from google.genai import types
from ....core.config import settings

logger = logging.getLogger(__name__)

class GeminiAIClient:
    """Pure AI client với retry logic cho server overload"""
    
    def __init__(self):
        self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
        self._api_lock = threading.Lock()
        self._last_api_call_time = 0.0
    
    async def generate_structured_content(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: types.Schema,
        temperature: float = 0.0,
        model: str = "gemini-2.5-flash",
        max_retries: int = 5
    ) -> Dict[str, Any]:
        """Generate structured content với retry logic"""
        
        for attempt in range(max_retries):
            try:
                # Rate limiting
                with self._api_lock:
                    now = time.monotonic()
                    elapsed = now - self._last_api_call_time
                    if elapsed < settings.API_DELAY:
                        await asyncio.sleep(settings.API_DELAY - elapsed)
                    self._last_api_call_time = time.monotonic()
                
                # Gọi API trong thread pool
                loop = asyncio.get_running_loop()
                response = await loop.run_in_executor(
                    None,
                    lambda: self.client.models.generate_content(
                        model=model,
                        contents=user_prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            response_mime_type="application/json",
                            response_schema=response_schema,
                            temperature=temperature
                        )
                    )
                )
                logger.info("Gemini response received (len=%d)", len(getattr(response, "text", "") or ""))
                return json.loads(response.text)
                
            except Exception as e:
                error_msg = str(e).lower()
                
                # Kiểm tra các lỗi cần retry
                if any(keyword in error_msg for keyword in [
                    'overloaded', 'unavailable', '503', '429', 
                    'rate limit', 'quota', 'timeout'
                ]):
                    if attempt < max_retries - 1:
                        # Exponential backoff với jitter
                        base_delay = min(2 ** attempt, 60)  # Max 60s
                        jitter = random.uniform(0.5, 1.5)
                        wait_time = base_delay * jitter
                        
                        print(f"🔄 Gemini API overloaded, retry {attempt + 1}/{max_retries} after {wait_time:.1f}s")
                        await asyncio.sleep(wait_time)
                        continue
                
                # Không retry được hoặc lỗi khác
                raise Exception(f"Gemini API error: {str(e)}")
        
        raise Exception(f"Gemini API failed after {max_retries} retries")
    
    async def generate_text_content(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        model: str = "gemini-2.5-flash",
        max_retries: int = 5
    ) -> str:
        """Generate text content với retry logic"""
        
        for attempt in range(max_retries):
            try:
                with self._api_lock:
                    now = time.monotonic()
                    elapsed = now - self._last_api_call_time
                    if elapsed < settings.API_DELAY:
                        await asyncio.sleep(settings.API_DELAY - elapsed)
                    self._last_api_call_time = time.monotonic()
                
                loop = asyncio.get_running_loop()
                response = await loop.run_in_executor(
                    None,
                    lambda: self.client.models.generate_content(
                        model=model,
                        contents=user_prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            temperature=temperature
                        )
                    )
                )
                
                return response.text
                
            except Exception as e:
                error_msg = str(e).lower()
                
                if any(keyword in error_msg for keyword in [
                    'overloaded', 'unavailable', '503', '429', 
                    'rate limit', 'quota', 'timeout'
                ]):
                    if attempt < max_retries - 1:
                        base_delay = min(2 ** attempt, 60)
                        jitter = random.uniform(0.5, 1.5)
                        wait_time = base_delay * jitter
                        
                        print(f"🔄 Gemini API overloaded, retry {attempt + 1}/{max_retries} after {wait_time:.1f}s")
                        await asyncio.sleep(wait_time)
                        continue
                
                raise Exception(f"Gemini API error: {str(e)}")
        
        raise Exception(f"Gemini API failed after {max_retries} retries")