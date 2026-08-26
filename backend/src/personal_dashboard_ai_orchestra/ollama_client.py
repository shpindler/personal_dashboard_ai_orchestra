import httpx
from httpx import TimeoutException
import asyncio
from typing import AsyncGenerator, Optional, List, Dict, Any
from tenacity import retry, stop_after_attempt, wait_exponential
import json
import os
import logging

logger = logging.getLogger(__name__)


class OllamaClient:
    def __init__(self, base_url: str = "http://ollama:11434"):
        self.base_url = base_url
        self.default_model = os.getenv("OLLAMA_MODEL", "phi")

    async def generate_stream(self,
                             prompt: str,
                             model: Optional[str] = None,
                             system: Optional[str] = None,
                             temperature: float = 0.7,
                             max_tokens: int = 500) -> AsyncGenerator[str, None]:
        
        model = model or self.default_model
        
        request_data = {
            "model": model,
            "prompt": prompt,
            "stream": True,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            }
        }
        
        if system:
            request_data["system"] = system
        
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/api/generate",
                    json=request_data
                ) as response:
                    if response.status_code != 200:
                        error_text = await response.aread()
                        raise Exception(f"HTTP {response.status_code}: {error_text}")
                    async for chunk in response.aiter_bytes():
                        if chunk:
                            try:
                                data = json.loads(chunk.decode('utf-8'))
                                if 'response' in data:
                                    yield data['response']
                                if data.get('done', False):
                                    break
                            except json.JSONDecodeError as e:
                                logger.warning(f"Ошибка парсинга JSON: {e}, данные: {chunk}")
                                continue
                        else:
                            logger.warning("Ничего не было получено")
        except TimeoutException:
            raise Exception("Таймаут при генерации ответа")
