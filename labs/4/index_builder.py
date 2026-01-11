# index_builder.py
import os
import json
import pickle
from typing import Dict, List, Set, Tuple
from collections import defaultdict
import logging
import time
from pathlib import Path

from lemmatizer import DualIndexLemmatizer

logger = logging.getLogger(__name__)


class InvertedIndex:
    """Инвертированный индекс с поддержкой лемматизации"""
    
    def __init__(self, use_lemmatization: bool = True, dual_index: bool = True):
        """
        Инициализация индекса
        
        Args:
            use_lemmatization: Использовать ли лемматизацию
            dual_index: Создавать ли двойной индекс (леммы + оригиналы)
        """
        self.use_lemmatization = use_lemmatization
        self.dual_index = dual_index
        
        # Основной индекс: term -> {doc_id: [positions]}
        self.index: Dict[str, Dict[str, List[int]]] = defaultdict(lambda: defaultdict(list))
        
        # Индекс оригинальных форм (если dual_index=True)
        self.original_index: Dict[str, Dict[str, List[int]]] = defaultdict(lambda: defaultdict(list))
        
        # Маппинг лемма -> оригинальные формы
        self.lemma_to_original: Dict[str, Set[str]] = defaultdict(set)
        
        # Метаданные документов
        self.documents: Dict[str, dict] = {}
        
        # Статистика
        self.stats = {
            'total_documents': 0,
            'total_terms': 0,
            'unique_terms': 0,
            'unique_lemmas': 0,
            'indexing_time': 0
        }
        
        # Лемматизатор
        if self.use_lemmatization:
            self.lemmatizer = DualIndexLemmatizer()
        else:
            self.lemmatizer = None
    
    def add_document(self, doc_id: str, tokens: List[str], metadata: dict = None):
        """
        Добавление документа в индекс
        
        Args:
            doc_id: ID документа
            tokens: Список токенов
            metadata: Метаданные документа
        """
        # Сохраняем метаданные
        self.documents[doc_id] = metadata or {}
        self.documents[doc_id]['length'] = len(tokens)
        
        if self.use_lemmatization and self.dual_index:
            # Двойная индексация
            lemmas, pairs = self.lemmatizer.process_for_indexing(tokens)
            
            # Индексируем леммы
            for position, (token, lemma) in enumerate(pairs):
                self.index[lemma][doc_id].append(position)
                self.original_index[token.lower()][doc_id].append(position)
                self.lemma_to_original[lemma].add(token.lower())
        
        elif self.use_lemmatization:
            # Только леммы
            lemmas = self.lemmatizer.process_for_indexing(tokens)[0]
            
            for position, lemma in enumerate(lemmas):
                self.index[lemma][doc_id].append(position)
        
        else:
            # Без лемматизации
            for position, token in enumerate(tokens):
                term = token.lower()
                self.index[term][doc_id].append(position)
        
        self.stats['total_documents'] += 1
        self.stats['total_terms'] += len(tokens)
    
    def build_from_directory(self, tokens_dir: str):
        """
        Построение индекса из директории с токенизированными файлами
        
        Args:
            tokens_dir: Директория с токенами
        """
        logger.info(f"Начинаю построение индекса из {tokens_dir}")
        start_time = time.time()
        
        token_files = list(Path(tokens_dir).glob('*.txt'))
        total_files = len(token_files)
        
        logger.info(f"Найдено файлов: {total_files}")
        
        for i, filepath in enumerate(token_files, 1):
            doc_id = filepath.stem
            
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    tokens = [line.strip() for line in f if line.strip()]
                
                # Метаданные
                metadata = {
                    'doc_id': doc_id,
                    'filename': filepath.name
                }
                
                self.add_document(doc_id, tokens, metadata)
                
                if i % 100 == 0:
                    logger.info(f"Проиндексировано: {i}/{total_files}")
            
            except Exception as e:
                logger.error(f"Ошибка обработки {filepath}: {e}")
                continue
        
        # Финализация статистики
        self.stats['unique_terms'] = len(self.index)
        if self.dual_index:
            self.stats['unique_originals'] = len(self.original_index)
            self.stats['unique_lemmas'] = len(self.lemma_to_original)
        
        self.stats['indexing_time'] = time.time() - start_time
        
        logger.info("Индексация завершена")
        self.print_stats()
    
    def print_stats(self):
        """Вывод статистики индекса"""
        logger.info("=" * 80)
        logger.info("СТАТИСТИКА ИНДЕКСА")
        logger.info("=" * 80)
        logger.info(f"Документов: {self.stats['total_documents']}")
        logger.info(f"Всего терминов: {self.stats['total_terms']}")
        logger.info(f"Уникальных терминов: {self.stats['unique_terms']}")
        
        if self.dual_index:
            logger.info(f"Уникальных лемм: {self.stats.get('unique_lemmas', 0)}")
            logger.info(f"Уникальных оригиналов: {self.stats.get('unique_originals', 0)}")
        
        logger.info(f"Время индексации: {self.stats['indexing_time']:.2f} сек")
        logger.info(f"Скорость: {self.stats['total_documents'] / self.stats['indexing_time']:.2f} док/сек")
        logger.info("=" * 80)
    
    def save(self, output_dir: str):
        """
        Сохранение индекса на диск
        
        Args:
            output_dir: Директория для сохранения
        """
        os.makedirs(output_dir, exist_ok=True)
        
        logger.info(f"Сохранение индекса в {output_dir}")
        
        # Основной индекс
        with open(f"{output_dir}/index.pkl", 'wb') as f:
            pickle.dump(dict(self.index), f)
        
        # Индекс оригиналов
        if self.dual_index:
            with open(f"{output_dir}/original_index.pkl", 'wb') as f:
                pickle.dump(dict(self.original_index), f)
            
            with open(f"{output_dir}/lemma_mapping.pkl", 'wb') as f:
                pickle.dump(dict(self.lemma_to_original), f)
        
        # Документы
        with open(f"{output_dir}/documents.pkl", 'wb') as f:
            pickle.dump(self.documents, f)
        
        # Статистика
        with open(f"{output_dir}/stats.json", 'w', encoding='utf-8') as f:
            json.dump(self.stats, f, indent=2, ensure_ascii=False)
        
        # Конфигурация
        config = {
            'use_lemmatization': self.use_lemmatization,
            'dual_index': self.dual_index
        }
        
        with open(f"{output_dir}/config.json", 'w') as f:
            json.dump(config, f, indent=2)
        
        logger.info("Индекс сохранен")
    
    @classmethod
    def load(cls, index_dir: str):
        """
        Загрузка индекса с диска
        
        Args:
            index_dir: Директория с индексом
        
        Returns:
            Загруженный индекс
        """
        logger.info(f"Загрузка индекса из {index_dir}")
        
        # Загрузка конфигурации
        with open(f"{index_dir}/config.json", 'r') as f:
            config = json.load(f)
        
        # Создание индекса
        index = cls(
            use_lemmatization=config['use_lemmatization'],
            dual_index=config['dual_index']
        )
        
        # Загрузка данных
        with open(f"{index_dir}/index.pkl", 'rb') as f:
            index.index = defaultdict(lambda: defaultdict(list), pickle.load(f))
        
        if config['dual_index']:
            with open(f"{index_dir}/original_index.pkl", 'rb') as f:
                index.original_index = defaultdict(lambda: defaultdict(list), pickle.load(f))
            
            with open(f"{index_dir}/lemma_mapping.pkl", 'rb') as f:
                index.lemma_to_original = defaultdict(set, pickle.load(f))
        
        with open(f"{index_dir}/documents.pkl", 'rb') as f:
            index.documents = pickle.load(f)
        
        with open(f"{index_dir}/stats.json", 'r') as f:
            index.stats = json.load(f)
        
        logger.info("Индекс загружен")
        index.print_stats()
        
        return index
    
    def get_term_stats(self, term: str) -> dict:
        """
        Статистика по термину
        
        Args:
            term: Термин
        
        Returns:
            Словарь со статистикой
        """
        postings = self.index.get(term, {})
        
        return {
            'term': term,
            'document_frequency': len(postings),
            'total_occurrences': sum(len(positions) for positions in postings.values()),
            'documents': list(postings.keys())
        }


class IndexBuilder:
    """Построитель индекса с поддержкой различных режимов"""
    
    def __init__(self, config: dict):
        self.config = config
    
    def build_index(self, tokens_dir: str, output_dir: str, 
                   use_lemmatization: bool = True, dual_index: bool = True):
        """
        Построение индекса
        
        Args:
            tokens_dir: Директория с токенами
            output_dir: Директория для сохранения индекса
            use_lemmatization: Использовать ли лемматизацию
            dual_index: Создавать ли двойной индекс
        """
        logger.info("=" * 80)
        logger.info("ПОСТРОЕНИЕ ИНВЕРТИРОВАННОГО ИНДЕКСА")
        logger.info("=" * 80)
        logger.info(f"Лемматизация: {use_lemmatization}")
        logger.info(f"Двойной индекс: {dual_index}")
        logger.info("=" * 80)
        
        # Создание индекса
        index = InvertedIndex(
            use_lemmatization=use_lemmatization,
            dual_index=dual_index
        )
        
        # Построение
        index.build_from_directory(tokens_dir)
        
        # Сохранение
        index.save(output_dir)
        
        return index
