import urllib.robotparser
import logging
from typing import Optional
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class RobotsParser:
    """Парсер robots.txt для соблюдения правил обкачки"""
    
    def __init__(self, user_agent: str):
        """
        Args:
            user_agent: User-Agent робота
        """
        self.user_agent = user_agent
        self.parsers = {}  # Кэш парсеров для разных доменов
    
    def can_fetch(self, url: str) -> bool:
        """
        Проверка разрешения на обкачку URL
        
        Args:
            url: URL для проверки
        
        Returns:
            True если обкачка разрешена
        """
        try:
            parsed = urlparse(url)
            domain = f"{parsed.scheme}://{parsed.netloc}"
            
            # Проверяем кэш
            if domain not in self.parsers:
                self._load_robots_txt(domain)
            
            parser = self.parsers.get(domain)
            if not parser:
                # Если не удалось загрузить robots.txt, разрешаем обкачку
                return True
            
            return parser.can_fetch(self.user_agent, url)
            
        except Exception as e:
            logger.error(f"Ошибка проверки robots.txt для {url}: {e}")
            return True  # В случае ошибки разрешаем обкачку
    
    def _load_robots_txt(self, domain: str):
        """
        Загрузка и парсинг robots.txt
        
        Args:
            domain: Домен (scheme://netloc)
        """
        try:
            robots_url = f"{domain}/robots.txt"
            
            parser = urllib.robotparser.RobotFileParser()
            parser.set_url(robots_url)
            
            try:
                parser.read()
                self.parsers[domain] = parser
                logger.debug(f"robots.txt загружен: {robots_url}")
            except Exception as e:
                logger.warning(f"Не удалось загрузить robots.txt {robots_url}: {e}")
                self.parsers[domain] = None
                
        except Exception as e:
            logger.error(f"Ошибка загрузки robots.txt для {domain}: {e}")
            self.parsers[domain] = None
    
    def get_crawl_delay(self, url: str) -> Optional[float]:
        """
        Получение задержки Crawl-delay из robots.txt
        
        Args:
            url: URL
        
        Returns:
            Задержка в секундах или None
        """
        try:
            parsed = urlparse(url)
            domain = f"{parsed.scheme}://{parsed.netloc}"
            
            if domain not in self.parsers:
                self._load_robots_txt(domain)
            
            parser = self.parsers.get(domain)
            if not parser:
                return None
            
            delay = parser.crawl_delay(self.user_agent)
            return float(delay) if delay else None
            
        except Exception as e:
            logger.error(f"Ошибка получения crawl-delay для {url}: {e}")
            return None
