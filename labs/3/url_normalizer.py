from urllib.parse import urlparse, urlunparse, parse_qs, urlencode
import re
import logging

logger = logging.getLogger(__name__)


class URLNormalizer:
    """Нормализация URL для устранения дубликатов"""
    
    @staticmethod
    def normalize(url: str) -> str:
        """
        Нормализация URL
        
        Args:
            url: Исходный URL
        
        Returns:
            Нормализованный URL
        """
        try:
            # Парсинг URL
            parsed = urlparse(url)
            
            # 1. Приведение схемы и хоста к нижнему регистру
            scheme = parsed.scheme.lower()
            netloc = parsed.netloc.lower()
            
            # 2. Удаление порта по умолчанию
            if ':80' in netloc and scheme == 'http':
                netloc = netloc.replace(':80', '')
            elif ':443' in netloc and scheme == 'https':
                netloc = netloc.replace(':443', '')
            
            # 3. Удаление www. (опционально)
            if netloc.startswith('www.'):
                netloc = netloc[4:]
            
            # 4. Нормализация пути
            path = parsed.path
            
            # Удаление двойных слэшей
            path = re.sub(r'/+', '/', path)
            
            # Удаление trailing slash (кроме корня)
            if len(path) > 1 and path.endswith('/'):
                path = path[:-1]
            
            # Если путь пустой, делаем его корневым
            if not path:
                path = '/'
            
            # 5. Нормализация query параметров
            query = parsed.query
            if query:
                # Парсим параметры
                params = parse_qs(query, keep_blank_values=True)
                
                # Удаляем параметры отслеживания
                tracking_params = [
                    'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
                    'fbclid', 'gclid', 'ref', 'source'
                ]
                for param in tracking_params:
                    params.pop(param, None)
                
                # Сортируем параметры для консистентности
                sorted_params = sorted(params.items())
                query = urlencode(sorted_params, doseq=True)
            
            # 6. Удаление фрагмента (хэша)
            fragment = ''
            
            # 7. Сборка нормализованного URL
            normalized = urlunparse((
                scheme,
                netloc,
                path,
                '',  # params (устарело)
                query,
                fragment
            ))
            
            return normalized
            
        except Exception as e:
            logger.error(f"Ошибка нормализации URL {url}: {e}")
            return url
    
    @staticmethod
    def get_domain(url: str) -> str:
        """
        Извлечение домена из URL
        
        Args:
            url: URL
        
        Returns:
            Домен
        """
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            
            # Удаление www.
            if domain.startswith('www.'):
                domain = domain[4:]
            
            return domain
        except:
            return ''
    
    @staticmethod
    def is_absolute(url: str) -> bool:
        """
        Проверка является ли URL абсолютным
        
        Args:
            url: URL
        
        Returns:
            True если URL абсолютный
        """
        return bool(urlparse(url).netloc)
    
    @staticmethod
    def make_absolute(base_url: str, relative_url: str) -> str:
        """
        Преобразование относительного URL в абсолютный
        
        Args:
            base_url: Базовый URL
            relative_url: Относительный URL
        
        Returns:
            Абсолютный URL
        """
        from urllib.parse import urljoin
        return urljoin(base_url, relative_url)
