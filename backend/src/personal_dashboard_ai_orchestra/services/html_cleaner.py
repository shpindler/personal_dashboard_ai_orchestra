import re
import html
from typing import Optional
from bs4 import BeautifulSoup

class HTMLCleaner:
    """Очищает HTML-теги и нормализует текст для AI-суммаризации"""
    
    @staticmethod
    def clean(text: Optional[str]) -> str:
        """
        Очищает HTML-теги, нормализует пробелы и спецсимволы
        
        Args:
            text: Текст с HTML-тегами
        
        Returns:
            Очищенный текст
        """
        if not text:
            return ""
        
        # 1. Декодируем HTML-сущности (&nbsp;, &amp;, &lt; и т.д.)
        text = html.unescape(text)
        
        # 2. Удаляем HTML-теги через BeautifulSoup (безопасно)
        soup = BeautifulSoup(text, "html.parser")
        text = soup.get_text(separator=" ")
        
        # 3. Удаляем лишние пробелы и переносы строк
        text = re.sub(r'\s+', ' ', text)  # Множественные пробелы -> один
        text = re.sub(r'\n+', ' ', text)  # Множественные переносы -> один
        text = re.sub(r'\r+', ' ', text)  # Удаляем \r
        
        # 4. Удаляем специальные символы (опционально)
        text = re.sub(r'[^\w\s.,!?()\[\]""\'\-:;]', ' ', text)
        
        # 5. Удаляем множественные пробелы (еще раз)
        text = re.sub(r'\s+', ' ', text)
        
        # 6. Обрезаем пробелы по краям
        text = text.strip()
        
        return text
    
    @staticmethod
    def clean_for_ai(text: Optional[str], max_length: int = 3000) -> str:
        """
        Очищает текст специально для AI-суммаризации
        
        Args:
            text: Текст с HTML-тегами
            max_length: Максимальная длина текста для AI
        
        Returns:
            Очищенный текст, готовый для отправки в AI
        """
        if not text:
            return ""
        
        # Очищаем
        clean_text = HTMLCleaner.clean(text)
        
        # Удаляем слишком короткие фрагменты (реклама, навигация)
        sentences = clean_text.split('. ')
        filtered = []
        for sent in sentences:
            # Пропускаем слишком короткие предложения (меньше 10 слов)
            if len(sent.split()) < 5:
                continue
            # Пропускаем явный спам/рекламу
            if any(word in sent.lower() for word in ['реклама', 'рекламный', 'подпишись', 'subscribe']):
                continue
            filtered.append(sent)
        
        clean_text = '. '.join(filtered)
        
        # Ограничиваем длину для AI
        if len(clean_text) > max_length:
            clean_text = clean_text[:max_length]
            # Обрезаем до последнего предложения
            last_period = clean_text.rfind('.')
            if last_period > max_length * 0.8:
                clean_text = clean_text[:last_period + 1]
        
        return clean_text.strip()
    
    @staticmethod
    def extract_metadata(html_content: str) -> dict:
        """
        Извлекает метаданные из HTML (заголовки, описание, изображения)
        
        Args:
            html_content: HTML-контент статьи
        
        Returns:
            Словарь с метаданными
        """
        soup = BeautifulSoup(html_content, "html.parser")
        
        result = {
            "title": "",
            "description": "",
            "keywords": [],
            "images": [],
        }
        
        # Заголовок
        title_tag = soup.find("title")
        if title_tag:
            result["title"] = title_tag.get_text().strip()
        
        # Мета-описание
        meta_desc = soup.find("meta", {"name": "description"})
        if meta_desc:
            result["description"] = meta_desc.get("content", "")
        
        # Ключевые слова
        meta_keywords = soup.find("meta", {"name": "keywords"})
        if meta_keywords:
            result["keywords"] = [
                kw.strip() for kw in meta_keywords.get("content", "").split(",")
            ]
        
        # Изображения
        for img in soup.find_all("img")[:3]:
            src = img.get("src")
            if src and src.startswith("http"):
                result["images"].append(src)
        
        return result

# Глобальный экземпляр
html_cleaner = HTMLCleaner()