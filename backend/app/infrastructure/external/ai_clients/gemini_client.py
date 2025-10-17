import time
import threading
import json
from typing import Dict, Any, Optional
from google import genai
from google.genai import types
from ....core.config import settings

class GeminiAIClient:
    """Pure AI client - chỉ chịu trách nhiệm gọi Gemini API"""
    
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
        model: str = "gemini-2.5-flash"
    ) -> Dict[str, Any]:
        """Generate structured content using Gemini API"""
        
        # Rate limiting
        with self._api_lock:
            now = time.monotonic()
            elapsed = now - self._last_api_call_time
            if elapsed < settings.API_DELAY:
                time.sleep(settings.API_DELAY - elapsed)
            self._last_api_call_time = time.monotonic()
        
        try:
            response = self.client.models.generate_content(
                model=model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    temperature=temperature
                )
            )
            
            return json.loads(response.text)
            
        except Exception as e:
            raise Exception(f"Gemini API error: {str(e)}")
    
    async def generate_text_content(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        model: str = "gemini-2.5-flash"
    ) -> str:
        """Generate text content using Gemini API"""
        
        with self._api_lock:
            now = time.monotonic()
            elapsed = now - self._last_api_call_time
            if elapsed < settings.API_DELAY:
                time.sleep(settings.API_DELAY - elapsed)
            self._last_api_call_time = time.monotonic()
        
        try:
            response = self.client.models.generate_content(
                model=model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=temperature
                )
            )
            
            return response.text
            
        except Exception as e:
            raise Exception(f"Gemini API error: {str(e)}")