import logging
import feedparser
import httpx
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from newspaper import Article
from bs4 import BeautifulSoup
import asyncio
from contextlib import asynccontextmanager
from .html_cleaner import html_cleaner

logger = logging.getLogger(__name__)

class NewsParser:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0, follow_redirects=True)

    @asynccontextmanager
    async def client_context(self):
        """Контекстный менеджер для клиента"""
        try:
            yield self.client
        finally:
            try:
                await self.client.aclose()
            except RuntimeError:
                pass  # Игнорируем ошибку закрытого цикла
    
    async def fetch_rss_feed(self, url: str) -> List[Dict[str, Any]]:
        """Парсит RSS/Atom ленту"""
        try:
            async with self.client_context() as client:
                response = await client.get(url)
                response.raise_for_status()
                
                feed = feedparser.parse(response.text)
                articles = []
                
                for entry in feed.entries[:10]:
                    article = {
                        "title": entry.get("title", "Без заголовка"),
                        "link": entry.get("link", ""),
                        "summary": entry.get("summary", ""),
                        "description": entry.get("description", ""),
                        "published": entry.get("published", ""),
                        "published_parsed": entry.get("published_parsed"),
                        "author": entry.get("author", "Неизвестный автор"),
                        "source": feed.feed.get("title", url),
                        "source_url": url,
                    }
                    
                    # Извлекаем изображение из summary
                    if "summary" in entry:
                        soup = BeautifulSoup(entry.summary, "html.parser")
                        img = soup.find("img")
                        if img and img.get("src"):
                            article["image_url"] = img.get("src")
                    
                    articles.append(article)
                
                logger.info(f"✅ Fetched {len(articles)} articles from {url}")
                return articles
                
        except Exception as e:
            logger.error(f"❌ Error fetching RSS feed {url}: {e}")
            return []

    async def extract_article_content(self, url: str) -> Dict[str, Any]:
        """Извлекает и очищает содержимое статьи"""
        try:
            article = Article(url)
            await asyncio.to_thread(article.download)
            await asyncio.to_thread(article.parse)
            await asyncio.to_thread(article.nlp)
            
            # Очищаем HTML из текста
            clean_text = html_cleaner.clean(article.text)
            clean_summary = html_cleaner.clean(article.summary)
            
            return {
                "title": html_cleaner.clean(article.title),
                "text": clean_text,
                "summary": clean_summary,
                "keywords": article.keywords[:10],
                "authors": [html_cleaner.clean(a) for a in article.authors],
                "publish_date": article.publish_date,
                "top_image": article.top_image,
                "movies": article.movies[:3],
                "meta_keywords": article.meta_keywords,
                "meta_description": html_cleaner.clean(article.meta_description),
            }
        except Exception as e:
            logger.error(f"❌ Error extracting content from {url}: {e}")
            return {}

    async def process_feed_with_ai(
        self, 
        source_name: str, 
        source_url: str,
        use_ai_summary: bool = True
    ) -> List[Dict[str, Any]]:
        """Полный процесс с очисткой HTML и AI-суммаризацией"""
        articles = await self.fetch_rss_feed(source_url)
        
        if not articles:
            return []
        
        processed = []
        for article in articles[:5]:
            try:
                # Извлекаем контент
                content = await self.extract_article_content(article["link"])
                
                # Очищаем все текстовые поля
                processed_article = {
                    "title": html_cleaner.clean(article.get("title", content.get("title", ""))),
                    "source": html_cleaner.clean(source_name),
                    "source_url": source_url,
                    "link": article["link"],
                    "summary": html_cleaner.clean(content.get("summary", article.get("summary", ""))),
                    "content": html_cleaner.clean(content.get("text", ""))[:2000],
                    "keywords": [html_cleaner.clean(k) for k in content.get("keywords", [])],
                    "authors": [html_cleaner.clean(a) for a in content.get("authors", [])],
                    "published_at": html_cleaner.clean(article.get("published", "")),
                    "image_url": article.get("image_url") or content.get("top_image"),
                    "word_count": len(html_cleaner.clean(content.get("text", "")).split()),
                    "extracted_at": datetime.now(timezone.utc).isoformat(),
                }
                
                # AI-суммаризация (очищенный текст)
                if use_ai_summary and processed_article.get("content"):
                    logger.info(f"🤖 Generating AI summary for: {processed_article['title'][:50]}...")
                    
                    # Берем очищенный текст для AI
                    clean_content = processed_article["content"]
                    
                    ai_summary = await asyncio.to_thread(
                        ai_summarizer.summarize,
                        text=clean_content,
                        title=processed_article["title"],
                        max_length=150
                    )
                    
                    if ai_summary:
                        processed_article["ai_summary"] = html_cleaner.clean(ai_summary)
                        logger.info(f"✅ AI summary generated: {len(ai_summary)} chars")
                    else:
                        processed_article["ai_summary"] = processed_article["summary"]
                
                processed.append(processed_article)
                
            except Exception as e:
                logger.error(f"❌ Error processing article: {e}")
                continue
        
        return processed

news_parser = NewsParser()