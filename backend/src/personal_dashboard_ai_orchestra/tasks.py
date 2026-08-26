import asyncio
from celery import Celery
from celery.schedules import crontab
import os
import logging
from datetime import datetime, timezone
import http.client
import json
from .config import settings
from .database import SessionLocal
from .models import Event
from .news_config import NEWS_SOURCES
from .services.news_parser import news_parser
from .services.oracle import oracle_agent

logger = logging.getLogger(__name__)

# Создаем Celery приложение
celery_app = Celery(
    "personal_dashboard_ai_orchestra",
    broker=os.getenv("REDIS_URL", "redis://redis:6379/0"),
    backend=os.getenv("REDIS_URL", "redis://redis:6379/0"),
)

# Настройки Celery
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,
    task_soft_time_limit=25 * 60,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    beat_schedule={
        'currency-fetch-every-5-minutes': {
            'task': 'personal_dashboard_ai_orchestra.tasks.fetch_currency',
            'schedule': crontab(minute='*/5'),
        },
        'fetch-news-with-ai-hourly': {
            'task': 'personal_dashboard_ai_orchestra.tasks.fetch_news_with_ai',
            'schedule': crontab(minute='0'),
        },
        'oracle-forecast-every-30-minutes': {
            'task': 'personal_dashboard_ai_orchestra.tasks.oracle',
            'schedule': crontab(minute='*/30'),
        },
    },
)

# Импорты для задач
celery_app.autodiscover_tasks(['personal_dashboard_ai_orchestra'])

conn = http.client.HTTPSConnection("api.fxratesapi.com")

# ===== ЗАДАЧИ =====

@celery_app.task
def fetch_currency():
    """Задача для получения курса валют"""    
    logger.info("Fetching currency rates...")
    
    try:
        # Пример API для курсов (бесплатный)
        conn.request("GET", f"/latest?api_key={settings.FX_RATES_API_KEY}&currencies=RUB,EUR&resolution=1m&format=json")
        res = conn.getresponse()
        data = json.loads(res.read())

        rates = {
            "usd_to_rub": data.get("rates", {}).get("RUB", 0),
            "eur_to_rub": data.get("rates", {}).get("RUB", 0) / data.get("rates", {}).get("EUR", 1),
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        logger.info(f"Currency rates: {rates}")
        
        db = SessionLocal()
        event = Event(agent_name="currency", payload=rates)
        db.add(event)
        db.commit()
        
        return rates
    except Exception as e:
        logger.error(f"Error fetching currency: {e}")
        return {"status": "error", "message": str(e)}


@celery_app.task
def fetch_news_with_ai():
    """
    Задача для сбора новостей с AI-суммаризацией.
    Сохраняет только новые статьи (дедупликация по link).
    """
    logger.info("📰🤖 Starting AI-powered news fetching task...")
    
    all_articles = []
    errors = []
    
    for source in NEWS_SOURCES:
        if not source.enabled:
            continue
            
        try:
            logger.info(f"Processing source: {source.name} ({source.url})")
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                articles = loop.run_until_complete(
                    news_parser.process_feed_with_ai(
                        source.name, 
                        source.url,
                        use_ai_summary=True
                    )
                )
            finally:
                loop.close()
            
            if articles:
                all_articles.extend(articles)
                logger.info(f"✅ Got {len(articles)} articles from {source.name}")
            else:
                logger.warning(f"⚠️ No articles from {source.name}")
                
        except Exception as e:
            error_msg = f"Error processing {source.name}: {str(e)}"
            logger.error(f"❌ {error_msg}")
            errors.append(error_msg)
            continue
    
    # ===== ДЕДУПЛИКАЦИЯ =====
    # Получаем все существующие ссылки из базы
    db = SessionLocal()
    try:
        existing_links = set()
        existing_events = db.query(Event).filter(
            Event.agent_name == "news"
        ).all()
        
        for event in existing_events:
            link = event.payload.get("link")
            if link:
                existing_links.add(link)
        
        logger.info(f"📊 Found {len(existing_links)} existing article links in database")
        
    except Exception as e:
        logger.error(f"❌ Error fetching existing links: {e}")
        existing_links = set()
    finally:
        db.close()
    
    # Фильтруем новые статьи
    new_articles = []
    duplicate_count = 0
    
    for article in all_articles:
        link = article.get("link")
        if link and link in existing_links:
            duplicate_count += 1
            logger.debug(f"⏭️ Skipping duplicate article: {article.get('title', 'Unknown')[:50]}...")
        else:
            new_articles.append(article)
    
    logger.info(f"📊 New articles: {len(new_articles)}, Duplicates skipped: {duplicate_count}")
    
    # Сохраняем только новые статьи
    saved_count = 0
    for article in new_articles:
        try:
            # Формируем payload
            payload = {
                "title": article.get("title", ""),
                "source": article.get("source", ""),
                "source_url": article.get("source_url", ""),
                "link": article.get("link", ""),
                "summary": article.get("summary", ""),
                "content": article.get("content", ""),
                "keywords": article.get("keywords", []),
                "authors": article.get("authors", []),
                "image_url": article.get("image_url"),
                "published_at": article.get("published_at", ""),
                "word_count": article.get("word_count", 0),
                "extracted_at": article.get("extracted_at", ""),
            }
            
            # Добавляем AI-суммаризацию
            if article.get("ai_summary"):
                payload["ai_summary"] = article["ai_summary"]
            elif article.get("summary"):
                payload["ai_summary"] = article["summary"]
            
            # Сохраняем в базу
            db = SessionLocal()
            event = Event(
                agent_name="news",
                payload=payload
            )
            db.add(event)
            db.commit()
            saved_count += 1
            logger.info(f"💾 Saved new article: {article.get('title', 'Unknown')[:50]}...")
            
        except Exception as e:
            logger.error(f"❌ Error saving article: {e}")
            db.rollback()
        finally:
            db.close()
    
    result = {
        "status": "success",
        "sources_processed": len([s for s in NEWS_SOURCES if s.enabled]),
        "articles_fetched": len(all_articles),
        "new_articles": len(new_articles),
        "duplicates_skipped": duplicate_count,
        "articles_saved": saved_count,
        "ai_summaries_generated": sum(1 for a in new_articles if a.get("ai_summary")),
        "errors": errors,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    
    logger.info(f"✅ AI news task completed: {result}")
    return result


@celery_app.task
def oracle():
    """
    Агент-координатор: собирает данные от других агентов и генерирует прогноз.
    Запускается каждые 30 минут.
    """
    logger.info("🔮 Oracle agent starting orchestration...")
    
    db = SessionLocal()
    
    try:
        # 1. Получаем последнюю новость
        latest_news = db.query(Event).filter(
            Event.agent_name == "news"
        ).order_by(Event.created_at.desc()).first()
        
        if latest_news:
            logger.info(f"📰 Latest news: {latest_news.payload.get('title', 'No title')[:50]}...")
        else:
            logger.warning("⚠️ No news found in database")
        
        # 2. Получаем последний курс валют
        latest_currency = db.query(Event).filter(
            Event.agent_name == "currency"
        ).order_by(Event.created_at.desc()).first()
        
        if latest_currency:
            usd_rub = latest_currency.payload.get("usd_to_rub", "unknown")
            logger.info(f"💰 Latest currency: USD/RUB = {usd_rub}")
        else:
            logger.warning("⚠️ No currency data found in database")
        
        # 3. Если нет данных, пропускаем
        if not latest_news and not latest_currency:
            logger.warning("⚠️ No data available for forecast generation")
            return {
                "status": "skipped",
                "reason": "No data available",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        
        # 4. Генерируем прогноз
        forecast_data = oracle_agent.generate_forecast(
            news=latest_news.__dict__ if latest_news else None,
            currency=latest_currency.__dict__ if latest_currency else None
        )
        
        if not forecast_data:
            logger.error("❌ Failed to generate forecast")
            return {
                "status": "error",
                "reason": "Forecast generation failed",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        
        # 5. Сохраняем прогноз в базу
        payload = {
            "forecast": forecast_data["forecast"],
            "data_used": forecast_data["data_used"],
            "generated_at": forecast_data["generated_at"],
            # Сохраняем ID исходных событий для трассировки
            "news_event_id": latest_news.id if latest_news else None,
            "currency_event_id": latest_currency.id if latest_currency else None,
        }
        
        event = Event(
            agent_name="oracle",
            payload=payload
        )
        db.add(event)
        db.commit()
        
        logger.info(f"🔮 Oracle forecast saved (ID: {event.id})")
        
        return {
            "status": "success",
            "event_id": event.id,
            "forecast": forecast_data["forecast"][:100] + "...",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Oracle task error: {e}")
        db.rollback()
        raise
    finally:
        db.close()