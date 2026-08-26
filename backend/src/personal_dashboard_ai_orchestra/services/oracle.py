import logging
import httpx
import json
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from .html_cleaner import html_cleaner

logger = logging.getLogger(__name__)

class OracleAgent:
    """Агент-оракул: генерирует ироничные прогнозы на основе новостей и курсов"""
    
    def __init__(self, ollama_host: str = "ollama", ollama_port: int = 11434):
        self.base_url = f"http://{ollama_host}:{ollama_port}"
        self.default_model = "phi"
        self.client = httpx.Client(timeout=120.0)
    
    def generate_forecast(
        self, 
        news: Optional[Dict[str, Any]] = None,
        currency: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Генерирует ироничный прогноз на основе новостей и курсов валют
        
        Args:
            news: Последнее событие от новостного агента
            currency: Последнее событие от валютного агента
        
        Returns:
            Словарь с прогнозом
        """
        # Извлекаем данные
        news_title = "нет свежих новостей"
        news_summary = ""
        if news and news.get("payload"):
            news_title = news["payload"].get("title", "нет свежих новостей")
            news_summary = news["payload"].get("ai_summary") or news["payload"].get("summary", "")
        
        # Валютные данные
        usd_rub = "неизвестно"
        eur_rub = "неизвестно"
        if currency and currency.get("payload"):
            usd_rub = str(currency["payload"].get("usd_to_rub", "неизвестно"))
            eur_rub = str(currency["payload"].get("eur_to_rub", "неизвестно"))
            # Для альтернативных API
            if "rates" in currency["payload"]:
                rates = currency["payload"]["rates"]
                usd_rub = str(rates.get("RUB", "неизвестно"))
                eur_rub = str(rates.get("EUR", "неизвестно"))
        
        # Очищаем данные для промпта
        news_title = html_cleaner.clean(news_title)[:100]
        news_summary = html_cleaner.clean(news_summary)[:200]
        
        # Формируем промпт
        prompt = f"""Ты — финансовый оракул с ироничным чувством юмора. 
Твоя задача — сделать короткий прогноз для инвестора на основе текущих данных.

Вот что происходит в мире:
📰 Новость: {news_title}
📝 Кратко: {news_summary}

💰 Курсы валют:
• USD/RUB: {usd_rub}
• EUR/RUB: {eur_rub}

Напиши ироничный, но полезный прогноз на день для инвестора (3-5 предложений).
Будь остроумным, но информативным. Используй эмодзи для настроения.
Формат ответа: просто текст, без маркеров.

Прогноз:"""

        try:
            response = self.client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.default_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.8,  # Чуть выше для креативности
                        "num_predict": 250,
                        "top_p": 0.9,
                    }
                },
                timeout=120.0
            )
            response.raise_for_status()
            
            data = response.json()
            forecast = data.get("response", "").strip()
            
            # Очищаем от маркеров
            forecast = forecast.replace("Прогноз:", "").replace("Forecast:", "").strip()
            
            logger.info(f"✅ Oracle generated forecast: {len(forecast)} chars")
            
            return {
                "forecast": forecast,
                "data_used": {
                    "news_title": news_title,
                    "news_summary": news_summary[:100],
                    "usd_rub": usd_rub,
                    "eur_rub": eur_rub,
                },
                "generated_at": datetime.now(timezone.utc).isoformat(),
            }
            
        except Exception as e:
            logger.error(f"❌ Oracle generation error: {e}")
            return None

# Глобальный экземпляр
oracle_agent = OracleAgent()