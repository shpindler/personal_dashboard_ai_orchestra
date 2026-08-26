import logging
import httpx
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from .html_cleaner import html_cleaner

logger = logging.getLogger(__name__)

class AISummarizer:
    def __init__(self, ollama_host: str = "ollama", ollama_port: int = 11434):
        self.base_url = f"http://{ollama_host}:{ollama_port}"
        self.default_model = "phi"
        self.client = httpx.Client(timeout=120.0)
    
    def _clean_text_for_ai(self, text: str, title: str = "") -> str:
        """
        Очищает HTML и готовит текст для AI-суммаризации
        """
        # Сначала очищаем от HTML
        clean_text = html_cleaner.clean_for_ai(text, max_length=3000)
        
        # Если текст слишком короткий, пробуем извлечь из summary
        if len(clean_text) < 100:
            logger.warning(f"Text too short after cleaning: {len(clean_text)} chars")
        
        return clean_text
    
    def _get_language(self, text: str) -> str:
        """Определяет язык текста"""
        russian_chars = sum(1 for c in text if 'а' <= c.lower() <= 'я')
        if russian_chars > 10:
            return "ru"
        return "en"
    
    def summarize(self, text: str, title: str = "", max_length: int = 150) -> Optional[str]:
        """
        Создает краткую суммаризацию текста с очисткой HTML
        """
        if not text:
            logger.warning("Empty text provided for summarization")
            return None
        
        # Очищаем HTML
        clean_text = self._clean_text_for_ai(text, title)
        
        if len(clean_text) < 50:
            logger.warning(f"Text too short after cleaning: {len(clean_text)} chars")
            # Пробуем использовать оригинальный текст (без очистки)
            clean_text = text[:500]
        
        language = self._get_language(clean_text)
        
        # Промпт для AI
        if language == "ru":
            prompt = f"""Ты — профессиональный редактор новостей. 
Сделай краткую аннотацию этой статьи на РУССКОМ языке.
- Максимальная длина: {max_length} слов
- Сохрани главную мысль
- Будь информативным и точным
- Используй нейтральный тон

Заголовок: {title}

Текст статьи:
{clean_text[:3000]}

Краткая аннотация:"""
        else:
            prompt = f"""You are a professional news editor.
Create a concise summary of this article in ENGLISH.
- Maximum length: {max_length} words
- Preserve the main idea
- Be informative and accurate
- Use neutral tone

Title: {title}

Article text:
{clean_text[:3000]}

Summary:"""

        try:
            response = self.client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.default_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,
                        "num_predict": max_length * 2,
                        "top_p": 0.9,
                    }
                },
                timeout=120.0
            )
            response.raise_for_status()
            
            data = response.json()
            summary = data.get("response", "").strip()
            
            # Очищаем от маркеров
            summary = summary.replace("Summary:", "").replace("Аннотация:", "").strip()
            
            logger.info(f"✅ Generated summary ({len(summary)} chars, {language})")
            return summary
            
        except httpx.TimeoutException:
            logger.error("❌ Ollama timeout during summarization")
            return None
        except Exception as e:
            logger.error(f"❌ Summarization error: {e}")
            return None

# Глобальный экземпляр
ai_summarizer = AISummarizer()