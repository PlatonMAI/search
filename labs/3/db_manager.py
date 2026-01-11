import hashlib
import time
from datetime import datetime
from typing import Optional, Dict, List
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import DuplicateKeyError
import logging

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Менеджер для работы с MongoDB"""
    
    def __init__(self, config: dict):
        """
        Инициализация подключения к БД
        
        Args:
            config: Конфигурация БД из config.yaml
        """
        self.config = config
        self.client = None
        self.db = None
        self.collection = None
        self.connect()
    
    def connect(self):
        """Подключение к MongoDB"""
        try:
            host = self.config.get('host', 'localhost')
            port = self.config.get('port', 27017)
            
            connection_string = f"mongodb://{host}:{port}/"
            
            # Если есть логин и пароль
            username = self.config.get('username')
            password = self.config.get('password')
            if username and password:
                connection_string = f"mongodb://{username}:{password}@{host}:{port}/"
            
            self.client = MongoClient(connection_string, serverSelectionTimeoutMS=5000)
            
            # Проверка подключения
            self.client.server_info()
            
            db_name = self.config.get('database', 'search_engine')
            collection_name = self.config.get('collection', 'documents')
            
            self.db = self.client[db_name]
            self.collection = self.db[collection_name]
            
            # Создание индексов
            self._create_indexes()
            
            logger.info(f"Подключение к MongoDB успешно: {db_name}.{collection_name}")
            
        except Exception as e:
            logger.error(f"Ошибка подключения к MongoDB: {e}")
            raise
    
    def _create_indexes(self):
        """Создание индексов для оптимизации запросов"""
        try:
            # Уникальный индекс по normalized_url
            self.collection.create_index(
                [("normalized_url", ASCENDING)],
                unique=True,
                name="normalized_url_unique"
            )
            
            # Индекс по url_hash для быстрого поиска
            self.collection.create_index(
                [("url_hash", ASCENDING)],
                name="url_hash_index"
            )
            
            # Индекс по дате обкачки для переобкачки
            self.collection.create_index(
                [("crawl_date", DESCENDING)],
                name="crawl_date_index"
            )
            
            # Индекс по источнику
            self.collection.create_index(
                [("source", ASCENDING)],
                name="source_index"
            )
            
            # Составной индекс для проверки необходимости переобкачки
            self.collection.create_index(
                [("crawl_date", ASCENDING), ("content_hash", ASCENDING)],
                name="recrawl_check_index"
            )
            
            logger.info("Индексы созданы успешно")
            
        except Exception as e:
            logger.warning(f"Предупреждение при создании индексов: {e}")
    
    def save_document(self, url: str, normalized_url: str, html_content: str,
                     source: str, metadata: Optional[Dict] = None) -> bool:
        """
        Сохранение документа в БД
        
        Args:
            url: Исходный URL
            normalized_url: Нормализованный URL
            html_content: HTML содержимое
            source: Название источника (домен)
            metadata: Дополнительные метаданные
        
        Returns:
            True если документ сохранен, False если уже существует
        """
        try:
            # Генерация хэша URL
            url_hash = hashlib.md5(normalized_url.encode('utf-8')).hexdigest()
            
            # Генерация хэша контента
            content_hash = hashlib.sha256(html_content.encode('utf-8')).hexdigest()
            
            # Текущая дата
            crawl_timestamp = int(time.time())
            crawl_date = datetime.utcnow()
            
            document = {
                'url': url,
                'normalized_url': normalized_url,
                'url_hash': url_hash,
                'html_content': html_content,
                'content_hash': content_hash,
                'source': source,
                'crawl_timestamp': crawl_timestamp,
                'crawl_date': crawl_date,
                'content_length': len(html_content),
                'metadata': metadata or {}
            }
            
            # Попытка вставки
            try:
                self.collection.insert_one(document)
                logger.info(f"Документ сохранен: {normalized_url}")
                return True
                
            except DuplicateKeyError:
                # Документ уже существует, проверяем нужно ли обновить
                return self._update_if_changed(normalized_url, content_hash, document)
                
        except Exception as e:
            logger.error(f"Ошибка сохранения документа {url}: {e}")
            return False
    
    def _update_if_changed(self, normalized_url: str, new_content_hash: str,
                          new_document: dict) -> bool:
        """
        Обновление документа если контент изменился
        
        Args:
            normalized_url: Нормализованный URL
            new_content_hash: Хэш нового контента
            new_document: Новый документ
        
        Returns:
            True если документ обновлен
        """
        try:
            existing = self.collection.find_one({'normalized_url': normalized_url})
            
            if not existing:
                return False
            
            # Проверяем изменился ли контент
            if existing.get('content_hash') != new_content_hash:
                # Контент изменился, обновляем
                self.collection.update_one(
                    {'normalized_url': normalized_url},
                    {
                        '$set': {
                            'html_content': new_document['html_content'],
                            'content_hash': new_content_hash,
                            'crawl_timestamp': new_document['crawl_timestamp'],
                            'crawl_date': new_document['crawl_date'],
                            'content_length': new_document['content_length'],
                            'metadata': new_document['metadata']
                        },
                        '$inc': {'update_count': 1}
                    }
                )
                logger.info(f"Документ обновлен (контент изменился): {normalized_url}")
                return True
            else:
                # Контент не изменился, только обновляем дату проверки
                self.collection.update_one(
                    {'normalized_url': normalized_url},
                    {
                        '$set': {
                            'last_check_timestamp': new_document['crawl_timestamp'],
                            'last_check_date': new_document['crawl_date']
                        }
                    }
                )
                logger.debug(f"Документ не изменился: {normalized_url}")
                return False
                
        except Exception as e:
            logger.error(f"Ошибка обновления документа {normalized_url}: {e}")
            return False
    
    def document_exists(self, normalized_url: str) -> bool:
        """
        Проверка существования документа
        
        Args:
            normalized_url: Нормализованный URL
        
        Returns:
            True если документ существует
        """
        try:
            return self.collection.find_one(
                {'normalized_url': normalized_url},
                {'_id': 1}
            ) is not None
        except Exception as e:
            logger.error(f"Ошибка проверки существования документа: {e}")
            return False
    
    def needs_recrawl(self, normalized_url: str, recrawl_interval: int) -> bool:
        """
        Проверка необходимости переобкачки документа
        
        Args:
            normalized_url: Нормализованный URL
            recrawl_interval: Интервал переобкачки (секунды)
        
        Returns:
            True если документ нужно переобкачать
        """
        try:
            document = self.collection.find_one(
                {'normalized_url': normalized_url},
                {'crawl_timestamp': 1, 'last_check_timestamp': 1}
            )
            
            if not document:
                return True  # Документа нет, нужно обкачать
            
            # Берем последнее время проверки или обкачки
            last_time = document.get('last_check_timestamp') or document.get('crawl_timestamp')
            
            if not last_time:
                return True
            
            current_time = int(time.time())
            time_passed = current_time - last_time
            
            return time_passed >= recrawl_interval
            
        except Exception as e:
            logger.error(f"Ошибка проверки необходимости переобкачки: {e}")
            return True
    
    def get_statistics(self) -> Dict:
        """
        Получение статистики по базе данных
        
        Returns:
            Словарь со статистикой
        """
        try:
            total_docs = self.collection.count_documents({})
            
            # Статистика по источникам
            sources = self.collection.aggregate([
                {'$group': {
                    '_id': '$source',
                    'count': {'$sum': 1}
                }},
                {'$sort': {'count': -1}},
                {'$limit': 10}
            ])
            
            # Последние обкаченные документы
            latest = self.collection.find(
                {},
                {'normalized_url': 1, 'crawl_date': 1, '_id': 0}
            ).sort('crawl_date', DESCENDING).limit(5)
            
            # Общий размер контента
            total_size = self.collection.aggregate([
                {'$group': {
                    '_id': None,
                    'total_size': {'$sum': '$content_length'}
                }}
            ])
            
            size_result = list(total_size)
            total_content_size = size_result[0]['total_size'] if size_result else 0
            
            return {
                'total_documents': total_docs,
                'top_sources': list(sources),
                'latest_documents': list(latest),
                'total_content_size': total_content_size,
                'average_document_size': total_content_size / total_docs if total_docs > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Ошибка получения статистики: {e}")
            return {}
    
    def close(self):
        """Закрытие подключения к БД"""
        if self.client:
            self.client.close()
            logger.info("Подключение к MongoDB закрыто")
