# crawler.py
import time
import logging
import requests
from typing import Set, Dict, Optional, List
from collections import deque, defaultdict
from urllib.parse import urlparse
import hashlib
from datetime import datetime

from db_manager import DatabaseManager
from url_normalizer import URLNormalizer
from robots_parser import RobotsParser
from html_extractor import HTMLExtractor

logger = logging.getLogger(__name__)


class WebCrawler:
    """Поисковый робот для обкачки веб-страниц"""
    
    def __init__(self, config: dict):
        """
        Инициализация робота
        
        Args:
            config: Полная конфигурация из YAML
        """
        self.config = config
        self.logic_config = config['logic']
        self.db_config = config['db']
        self.extraction_config = config['extraction']
        self.checkpoint_config = config.get('checkpoint', {})
        
        # Инициализация компонентов
        self.db_manager = DatabaseManager(self.db_config)
        self.url_normalizer = URLNormalizer()
        self.user_agent = self.logic_config.get('user_agent', 'WebCrawlerBot/1.0')
        self.robots_parser = RobotsParser(self.user_agent)
        self.html_extractor = HTMLExtractor(self.extraction_config)
        
        # Очередь URL для обкачки
        self.url_queue = deque()
        
        # Посещенные URL
        self.visited_urls: Set[str] = set()
        
        # Глубина обхода для каждого URL
        self.url_depth: Dict[str, int] = {}
        
        # Последнее время запроса к домену
        self.domain_last_access: Dict[str, float] = defaultdict(float)
        
        # Статистика
        self.stats = {
            'total_crawled': 0,
            'successful': 0,
            'failed': 0,
            'skipped': 0,
            'start_time': time.time()
        }
        
        # Параметры из конфига
        self.max_documents = self.logic_config.get('max_documents', 10000)
        self.max_depth = self.logic_config.get('max_depth', 3)
        self.delay_between_requests = self.logic_config.get('delay_between_requests', 1.0)
        self.delay_per_domain = self.logic_config.get('delay_per_domain', 2.0)
        self.request_timeout = self.logic_config.get('request_timeout', 30)
        self.max_retries = self.logic_config.get('max_retries', 3)
        self.respect_robots_txt = self.logic_config.get('respect_robots_txt', True)
        self.allowed_domains = set(self.logic_config.get('allowed_domains', []))
        self.forbidden_patterns = self.logic_config.get('forbidden_patterns', [])
        self.recrawl_enabled = self.logic_config.get('recrawl', {}).get('enabled', True)
        self.recrawl_interval = self.logic_config.get('recrawl', {}).get('recrawl_interval', 604800)
        self.check_modifications = self.logic_config.get('recrawl', {}).get('check_modifications', True)
        self.max_document_size = self.extraction_config.get('max_document_size', 10485760)
        
        # HTTP сессия для переиспользования соединений
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': self.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive'
        })
        
        # Checkpoint для возобновления
        self.checkpoint_enabled = self.checkpoint_config.get('enabled', True)
        self.checkpoint_file = self.checkpoint_config.get('file', 'crawler_checkpoint.json')
        self.checkpoint_save_interval = self.checkpoint_config.get('save_interval', 100)
    
    def initialize_queue(self, seed_urls: Optional[List[str]] = None):
        """
        Инициализация очереди начальными URL
        
        Args:
            seed_urls: Список начальных URL (если None, берутся из конфига)
        """
        if seed_urls is None:
            seed_urls = self.logic_config.get('seed_urls', [])
        
        for url in seed_urls:
            normalized_url = self.url_normalizer.normalize(url)
            self.url_queue.append(url)
            self.url_depth[normalized_url] = 0
        
        logger.info(f"Очередь инициализирована с {len(seed_urls)} URL")
    
    def should_crawl_url(self, url: str, normalized_url: str, depth: int) -> bool:
        """
        Проверка нужно ли обкачивать URL
        
        Args:
            url: Исходный URL
            normalized_url: Нормализованный URL
            depth: Текущая глубина
        
        Returns:
            True если URL нужно обкачать
        """
        # Проверка глубины
        if depth > self.max_depth:
            logger.debug(f"Пропуск (глубина {depth}): {url}")
            return False
        
        # Проверка уже посещенных
        if normalized_url in self.visited_urls:
            logger.debug(f"Пропуск (уже посещен): {url}")
            return False
        
        # Проверка разрешенных доменов
        if self.allowed_domains:
            domain = self.url_normalizer.get_domain(url)
            if not any(allowed in domain for allowed in self.allowed_domains):
                logger.debug(f"Пропуск (домен не разрешен): {url}")
                return False
        
        # Проверка запрещенных паттернов
        for pattern in self.forbidden_patterns:
            if pattern in url:
                logger.debug(f"Пропуск (запрещенный паттерн {pattern}): {url}")
                return False
        
        # Проверка robots.txt
        if self.respect_robots_txt:
            if not self.robots_parser.can_fetch(url):
                logger.debug(f"Пропуск (robots.txt): {url}")
                return False
        
        # Проверка необходимости переобкачки
        if self.recrawl_enabled:
            if self.db_manager.document_exists(normalized_url):
                if not self.db_manager.needs_recrawl(normalized_url, self.recrawl_interval):
                    logger.debug(f"Пропуск (недавно обкачан): {url}")
                    return False
        else:
            # Если переобкачка отключена, пропускаем существующие
            if self.db_manager.document_exists(normalized_url):
                logger.debug(f"Пропуск (уже в БД): {url}")
                return False
        
        return True
    
    def respect_crawl_delay(self, url: str):
        """
        Соблюдение задержки между запросами
        
        Args:
            url: URL для обкачки
        """
        domain = self.url_normalizer.get_domain(url)
        
        # Проверяем задержку из robots.txt
        if self.respect_robots_txt:
            robots_delay = self.robots_parser.get_crawl_delay(url)
            if robots_delay:
                delay = max(robots_delay, self.delay_per_domain)
            else:
                delay = self.delay_per_domain
        else:
            delay = self.delay_per_domain
        
        # Проверяем последний доступ к домену
        last_access = self.domain_last_access.get(domain, 0)
        time_since_last_access = time.time() - last_access
        
        if time_since_last_access < delay:
            sleep_time = delay - time_since_last_access
            logger.debug(f"Ожидание {sleep_time:.2f}с перед запросом к {domain}")
            time.sleep(sleep_time)
        
        # Обновляем время последнего доступа
        self.domain_last_access[domain] = time.time()
    
    def fetch_url(self, url: str) -> Optional[str]:
        """
        Загрузка HTML содержимого URL
        
        Args:
            url: URL для загрузки
        
        Returns:
            HTML содержимое или None при ошибке
        """
        for attempt in range(self.max_retries):
            try:
                # Соблюдаем задержку
                self.respect_crawl_delay(url)
                
                logger.info(f"Загрузка ({attempt + 1}/{self.max_retries}): {url}")
                
                # Выполняем запрос
                response = self.session.get(
                    url,
                    timeout=self.request_timeout,
                    allow_redirects=True,
                    stream=True
                )
                
                # Проверка статуса
                if response.status_code != 200:
                    logger.warning(f"HTTP {response.status_code}: {url}")
                    if attempt < self.max_retries - 1:
                        time.sleep(2 ** attempt)  # Exponential backoff
                        continue
                    return None
                
                # Проверка типа контента
                content_type = response.headers.get('Content-Type', '')
                if 'text/html' not in content_type.lower():
                    logger.warning(f"Неподдерживаемый тип контента {content_type}: {url}")
                    return None
                
                # Проверка размера
                content_length = response.headers.get('Content-Length')
                if content_length and int(content_length) > self.max_document_size:
                    logger.warning(f"Документ слишком большой ({content_length} байт): {url}")
                    return None
                
                # Загрузка контента
                html_content = ''
                total_size = 0
                
                for chunk in response.iter_content(chunk_size=8192, decode_unicode=True):
                    if chunk:
                        html_content += chunk
                        total_size += len(chunk.encode('utf-8'))
                        
                        # Проверка размера во время загрузки
                        if total_size > self.max_document_size:
                            logger.warning(f"Документ превысил максимальный размер: {url}")
                            return None
                
                logger.info(f"Успешно загружено {total_size} байт: {url}")
                return html_content
                
            except requests.exceptions.Timeout:
                logger.warning(f"Таймаут ({attempt + 1}/{self.max_retries}): {url}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                    
            except requests.exceptions.RequestException as e:
                logger.error(f"Ошибка запроса ({attempt + 1}/{self.max_retries}) {url}: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                    
            except Exception as e:
                logger.error(f"Неожиданная ошибка при загрузке {url}: {e}")
                break
        
        return None
    
    def process_url(self, url: str, depth: int):
        """
        Обработка одного URL
        
        Args:
            url: URL для обработки
            depth: Текущая глубина обхода
        """
        normalized_url = self.url_normalizer.normalize(url)
        
        # Проверка нужно ли обкачивать
        if not self.should_crawl_url(url, normalized_url, depth):
            self.stats['skipped'] += 1
            return
        
        # Отмечаем как посещенный
        self.visited_urls.add(normalized_url)
        
        # Загружаем HTML
        html_content = self.fetch_url(url)
        
        if not html_content:
            self.stats['failed'] += 1
            return
        
        # Проверка валидности документа
        if not self.html_extractor.is_valid_document(html_content):
            logger.warning(f"Документ не прошел валидацию: {url}")
            self.stats['failed'] += 1
            return
        
        # Извлечение метаданных
        metadata = self.html_extractor.extract_metadata(html_content)
        
        # Получение источника (домена)
        source = self.url_normalizer.get_domain(url)
        
        # Сохранение в БД
        success = self.db_manager.save_document(
            url=url,
            normalized_url=normalized_url,
            html_content=html_content,
            source=source,
            metadata=metadata
        )
        
        if success:
            self.stats['successful'] += 1
        else:
            self.stats['skipped'] += 1
        
        self.stats['total_crawled'] += 1
        
        # Извлечение ссылок для дальнейшей обкачки
        if depth < self.max_depth:
            links = self.html_extractor.extract_links(html_content, url)
            
            for link in links:
                normalized_link = self.url_normalizer.normalize(link)
                
                if normalized_link not in self.visited_urls and normalized_link not in self.url_depth:
                    self.url_queue.append(link)
                    self.url_depth[normalized_link] = depth + 1
            
            logger.info(f"Добавлено {len(links)} новых ссылок в очередь")
        
        # Сохранение checkpoint
        if self.checkpoint_enabled and self.stats['total_crawled'] % self.checkpoint_save_interval == 0:
            self.save_checkpoint()
        
        # Общая задержка между запросами
        time.sleep(self.delay_between_requests)
    
    def crawl(self):
        """Основной цикл обкачки"""
        logger.info("=" * 80)
        logger.info("ЗАПУСК ПОИСКОВОГО РОБОТА")
        logger.info("=" * 80)
        logger.info(f"Максимум документов: {self.max_documents}")
        logger.info(f"Максимальная глубина: {self.max_depth}")
        logger.info(f"Задержка между запросами: {self.delay_between_requests}с")
        logger.info(f"Задержка на домен: {self.delay_per_domain}с")
        logger.info("=" * 80)
        
        # Попытка загрузить checkpoint
        if self.checkpoint_enabled:
            self.load_checkpoint()
        
        # Если очередь пуста, инициализируем начальными URL
        if not self.url_queue:
            self.initialize_queue()
        
        try:
            while self.url_queue and self.stats['successful'] < self.max_documents:
                url = self.url_queue.popleft()
                normalized_url = self.url_normalizer.normalize(url)
                depth = self.url_depth.get(normalized_url, 0)
                
                try:
                    self.process_url(url, depth)
                    
                    # Вывод прогресса
                    if self.stats['total_crawled'] % 10 == 0:
                        self.print_progress()
                        
                except KeyboardInterrupt:
                    logger.info("\n\nПолучен сигнал прерывания...")
                    raise
                    
                except Exception as e:
                    logger.error(f"Ошибка обработки {url}: {e}")
                    self.stats['failed'] += 1
                    continue
        
        except KeyboardInterrupt:
            logger.info("Обкачка прервана пользователем")
            
        finally:
            self.finalize()
    
    def print_progress(self):
        """Вывод прогресса обкачки"""
        elapsed = time.time() - self.stats['start_time']
        rate = self.stats['total_crawled'] / elapsed if elapsed > 0 else 0
        
        logger.info("-" * 80)
        logger.info(f"Прогресс: {self.stats['successful']}/{self.max_documents} документов")
        logger.info(f"Всего обработано: {self.stats['total_crawled']}")
        logger.info(f"Успешно: {self.stats['successful']}, "
                   f"Ошибок: {self.stats['failed']}, "
                   f"Пропущено: {self.stats['skipped']}")
        logger.info(f"В очереди: {len(self.url_queue)}")
        logger.info(f"Скорость: {rate:.2f} URL/сек")
        logger.info(f"Время работы: {elapsed:.0f}с")
        logger.info("-" * 80)
    
    def save_checkpoint(self):
        """Сохранение состояния для возобновления"""
        try:
            import json
            
            checkpoint = {
                'url_queue': list(self.url_queue),
                'visited_urls': list(self.visited_urls),
                'url_depth': self.url_depth,
                'stats': self.stats,
                'timestamp': time.time()
            }
            
            with open(self.checkpoint_file, 'w', encoding='utf-8') as f:
                json.dump(checkpoint, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Checkpoint сохранен: {self.checkpoint_file}")
            
        except Exception as e:
            logger.error(f"Ошибка сохранения checkpoint: {e}")
    
    def load_checkpoint(self):
        """Загрузка состояния для возобновления"""
        try:
            import json
            import os
            
            if not os.path.exists(self.checkpoint_file):
                logger.info("Checkpoint не найден, начинаю с нуля")
                return
            
            with open(self.checkpoint_file, 'r', encoding='utf-8') as f:
                checkpoint = json.load(f)
            
            self.url_queue = deque(checkpoint['url_queue'])
            self.visited_urls = set(checkpoint['visited_urls'])
            self.url_depth = checkpoint['url_depth']
            self.stats = checkpoint['stats']
            self.stats['start_time'] = time.time()  # Обновляем время старта
            
            checkpoint_time = checkpoint['timestamp']
            checkpoint_date = datetime.fromtimestamp(checkpoint_time).strftime('%Y-%m-%d %H:%M:%S')
            
            logger.info("=" * 80)
            logger.info("CHECKPOINT ЗАГРУЖЕН")
            logger.info(f"Дата checkpoint: {checkpoint_date}")
            logger.info(f"URL в очереди: {len(self.url_queue)}")
            logger.info(f"Посещено URL: {len(self.visited_urls)}")
            logger.info(f"Успешно обкачано: {self.stats['successful']}")
            logger.info("Продолжаю обкачку...")
            logger.info("=" * 80)
            
        except Exception as e:
            logger.error(f"Ошибка загрузки checkpoint: {e}")
            logger.info("Начинаю обкачку с нуля")
    
    def finalize(self):
        """Завершение работы робота"""
        logger.info("\n" + "=" * 80)
        logger.info("ОБКАЧКА ЗАВЕРШЕНА")
        logger.info("=" * 80)
        
        elapsed = time.time() - self.stats['start_time']
        
        logger.info(f"Время работы: {elapsed:.0f}с ({elapsed/60:.1f} мин)")
        logger.info(f"Всего обработано URL: {self.stats['total_crawled']}")
        logger.info(f"Успешно сохранено: {self.stats['successful']}")
        logger.info(f"Ошибок: {self.stats['failed']}")
        logger.info(f"Пропущено: {self.stats['skipped']}")
        logger.info(f"Средняя скорость: {self.stats['total_crawled']/elapsed:.2f} URL/сек")
        
        # Статистика БД
        db_stats = self.db_manager.get_statistics()
        logger.info("\nСтатистика базы данных:")
        logger.info(f"Всего документов: {db_stats.get('total_documents', 0)}")
        logger.info(f"Общий размер: {db_stats.get('total_content_size', 0) / 1024 / 1024:.2f} МБ")
        logger.info(f"Средний размер документа: {db_stats.get('average_document_size', 0):.0f} байт")
        
        # Топ источников
        top_sources = db_stats.get('top_sources', [])
        if top_sources:
            logger.info("\nТоп-5 источников:")
            for i, source in enumerate(top_sources[:5], 1):
                logger.info(f"  {i}. {source['_id']}: {source['count']} документов")
        
        # Сохранение финального checkpoint
        if self.checkpoint_enabled:
            self.save_checkpoint()
        
        # Закрытие соединений
        self.session.close()
        self.db_manager.close()
        
        logger.info("=" * 80)
