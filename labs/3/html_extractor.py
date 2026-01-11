# html_extractor.py
from bs4 import BeautifulSoup
from typing import List, Set, Optional
import re
import logging

logger = logging.getLogger(__name__)


class HTMLExtractor:
    """Извлечение данных из HTML"""
    
    def __init__(self, config: dict):
        """
        Args:
            config: Конфигурация извлечения
        """
        self.config = config
        self.remove_scripts = config.get('remove_scripts', True)
        self.remove_styles = config.get('remove_styles', True)
        self.min_text_length = config.get('min_text_length', 100)
    
    def extract_links(self, html: str, base_url: str) -> Set[str]:
        """
        Извлечение ссылок из HTML
        
        Args:
            html: HTML содержимое
            base_url: Базовый URL для относительных ссылок
        
        Returns:
            Множество абсолютных URL
        """
        links = set()
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Извлекаем все ссылки из <a> тегов
            for tag in soup.find_all('a', href=True):
                href = tag['href']
                
                # Пропускаем якоря и javascript
                if href.startswith('#') or href.startswith('javascript:'):
                    continue
                
                # Пропускаем mailto и tel
                if href.startswith('mailto:') or href.startswith('tel:'):
                    continue
                
                # Преобразуем относительные URL в абсолютные
                from url_normalizer import URLNormalizer
                if not URLNormalizer.is_absolute(href):
                    href = URLNormalizer.make_absolute(base_url, href)
                
                links.add(href)
            
            logger.debug(f"Извлечено {len(links)} ссылок из {base_url}")
            
        except Exception as e:
            logger.error(f"Ошибка извлечения ссылок из {base_url}: {e}")
        
        return links
    
    def extract_text(self, html: str) -> str:
        """
        Извлечение текста из HTML
        
        Args:
            html: HTML содержимое
        
        Returns:
            Извлеченный текст
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Удаление скриптов
            if self.remove_scripts:
                for script in soup.find_all('script'):
                    script.decompose()
            
            # Удаление стилей
            if self.remove_styles:
                for style in soup.find_all('style'):
                    style.decompose()
            
            # Удаление комментариев
            from bs4 import Comment
            for comment in soup.find_all(text=lambda text: isinstance(text, Comment)):
                comment.extract()
            
            # Извлечение текста
            text = soup.get_text(separator=' ', strip=True)
            
            # Очистка множественных пробелов
            text = re.sub(r'\s+', ' ', text)
            
            return text.strip()
            
        except Exception as e:
            logger.error(f"Ошибка извлечения текста: {e}")
            return ""
    
    def extract_metadata(self, html: str) -> dict:
        """
        Извлечение метаданных из HTML
        
        Args:
            html: HTML содержимое
        
        Returns:
            Словарь с метаданными
        """
        metadata = {}
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Заголовок страницы
            title_tag = soup.find('title')
            if title_tag:
                metadata['title'] = title_tag.get_text().strip()
            
            # Meta description
            desc_tag = soup.find('meta', attrs={'name': 'description'})
            if desc_tag and desc_tag.get('content'):
                metadata['description'] = desc_tag['content'].strip()
            
            # Meta keywords
            keywords_tag = soup.find('meta', attrs={'name': 'keywords'})
            if keywords_tag and keywords_tag.get('content'):
                metadata['keywords'] = keywords_tag['content'].strip()
            
            # Язык
            html_tag = soup.find('html')
            if html_tag and html_tag.get('lang'):
                metadata['language'] = html_tag['lang']
            
            # Open Graph
            og_tags = soup.find_all('meta', property=re.compile(r'^og:'))
            for tag in og_tags:
                prop = tag.get('property', '')
                content = tag.get('content', '')
                if prop and content:
                    metadata[prop] = content
            
        except Exception as e:
            logger.error(f"Ошибка извлечения метаданных: {e}")
        
        return metadata
    
    def is_valid_document(self, html: str) -> bool:
        """
        Проверка валидности документа
        
        Args:
            html: HTML содержимое
        
        Returns:
            True если документ валидный
        """
        # Проверка минимального размера
        if len(html) < self.min_text_length:
            return False
        
        # Извлекаем текст и проверяем его длину
        text = self.extract_text(html)
        if len(text) < self.min_text_length:
            return False
        
        return True
