# search_engine.py
import math
from typing import List, Dict, Tuple, Set
from collections import defaultdict
import logging

from index_builder import InvertedIndex
from lemmatizer import DualIndexLemmatizer

logger = logging.getLogger(__name__)


class SearchEngine:
    """Поисковая система с поддержкой лемматизации"""
    
    def __init__(self, index: InvertedIndex):
        """
        Инициализация поисковой системы
        
        Args:
            index: Инвертированный индекс
        """
        self.index = index
        
        if index.use_lemmatization:
            self.lemmatizer = DualIndexLemmatizer()
        else:
            self.lemmatizer = None
        
        # Параметры ранжирования
        self.exact_match_boost = 1.5  # Бонус за точное совпадение
        self.k1 = 1.5  # BM25 параметр
        self.b = 0.75   # BM25 параметр
        
        # Вычисляем средную длину документа
        total_length = sum(doc['length'] for doc in index.documents.values())
        self.avg_doc_length = total_length / len(index.documents) if index.documents else 0
    
    def search(self, query: str, top_k: int = 10, 
              use_lemmatization: bool = True,
              boost_exact_match: bool = True) -> List[Tuple[str, float, dict]]:
        """
        Поиск документов по запросу
        
        Args:
            query: Поисковый запрос
            top_k: Количество результатов
            use_lemmatization: Использовать ли лемматизацию
            boost_exact_match: Давать ли бонус за точное совпадение
        
        Returns:
            Список кортежей (doc_id, score, details)
        """
        # Обработка запроса
        if use_lemmatization and self.lemmatizer:
            query_terms = self.lemmatizer.process_for_search(query, use_lemmatization=True)
        else:
            query_terms = query.lower().split()
        
        logger.info(f"Запрос: '{query}'")
        logger.info(f"Термины: {query_terms}")
        
        # Получение релевантных документов
        doc_scores = defaultdict(float)
        doc_details = defaultdict(lambda: {'lemma_matches': 0, 'exact_matches': 0, 'term_scores': {}})
        
        for term in query_terms:
            # Поиск по леммам
            postings = self.index.index.get(term, {})
            
            if not postings:
                logger.debug(f"Термин '{term}' не найден в индексе")
                continue
            
            # BM25 для каждого документа
            idf = self._calculate_idf(term)
            
            for doc_id, positions in postings.items():
                tf = len(positions)
                doc_length = self.index.documents[doc_id]['length']
                
                # BM25 score
                score = self._bm25_score(tf, doc_length, idf)
                doc_scores[doc_id] += score
                
                doc_details[doc_id]['lemma_matches'] += 1
                doc_details[doc_id]['term_scores'][term] = score
        
        # Бонус за точное совпадение (если dual_index включен)
        if boost_exact_match and self.index.dual_index:
            original_query_terms = query.lower().split()
            
            for term in original_query_terms:
                postings = self.index.original_index.get(term, {})
                
                for doc_id in postings.keys():
                    if doc_id in doc_scores:
                        # Применяем бонус
                        boost = doc_scores[doc_id] * (self.exact_match_boost - 1.0)
                        doc_scores[doc_id] += boost
                        doc_details[doc_id]['exact_matches'] += 1
        
        # Сортировка результатов
        ranked_results = sorted(
            doc_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )[:top_k]
        
        # Формирование результата с деталями
        results = []
        for doc_id, score in ranked_results:
            details = {
                'lemma_matches': doc_details[doc_id]['lemma_matches'],
                'exact_matches': doc_details[doc_id]['exact_matches'],
                'term_scores': doc_details[doc_id]['term_scores'],
                'doc_length': self.index.documents[doc_id]['length']
            }
            results.append((doc_id, score, details))
        
        logger.info(f"Найдено документов: {len(results)}")
        
        return results
    
    def _calculate_idf(self, term: str) -> float:
        """
        Вычисление IDF (Inverse Document Frequency)
        
        Args:
            term: Термин
        
        Returns:
            IDF значение
        """
        N = self.index.stats['total_documents']
        df = len(self.index.index.get(term, {}))
        
        if df == 0:
            return 0.0
        
        return math.log((N - df + 0.5) / (df + 0.5) + 1.0)
    
    def _bm25_score(self, tf: int, doc_length: int, idf: float) -> float:
        """
        Вычисление BM25 score
        
        Args:
            tf: Term frequency в документе
            doc_length: Длина документа
            idf: IDF термина
        
        Returns:
            BM25 score
        """
        # Нормализация по длине документа
        norm = 1 - self.b + self.b * (doc_length / self.avg_doc_length)
        
        # BM25 формула
        score = idf * (tf * (self.k1 + 1)) / (tf + self.k1 * norm)
        
        return score
    
    def boolean_search(self, query: str, operator: str = 'AND') -> Set[str]:
        """
        Булев поиск
        
        Args:
            query: Поисковый запрос
            operator: Оператор ('AND', 'OR')
        
        Returns:
            Множество ID документов
        """
        if self.lemmatizer:
            query_terms = self.lemmatizer.process_for_search(query, use_lemmatization=True)
        else:
            query_terms = query.lower().split()
        
        if not query_terms:
            return set()
        
        # Получаем документы для каждого термина
        term_docs = [set(self.index.index.get(term, {}).keys()) for term in query_terms]
        
        if operator == 'AND':
            # Пересечение
            result = term_docs[0]
            for docs in term_docs[1:]:
                result &= docs
        elif operator == 'OR':
            # Объединение
            result = set()
            for docs in term_docs:
                result |= docs
        else:
            raise ValueError(f"Неподдерживаемый оператор: {operator}")
        
        return result
    
    def compare_with_without_lemmatization(self, query: str, top_k: int = 10) -> dict:
        """
        Сравнение результатов с лемматизацией и без
        
        Args:
            query: Поисковый запрос
            top_k: Количество результатов
        
        Returns:
            Словарь с результатами
        """
        # С лемматизацией
        results_with = self.search(query, top_k, use_lemmatization=True)
        
        # Без лемматизации
        results_without = self.search(query, top_k, use_lemmatization=False)
        
        # Анализ различий
        docs_with = set(doc_id for doc_id, _, _ in results_with)
        docs_without = set(doc_id for doc_id, _, _ in results_without)
        
        return {
            'query': query,
            'with_lemmatization': results_with,
            'without_lemmatization': results_without,
            'common_docs': docs_with & docs_without,
            'only_with_lemma': docs_with - docs_without,
            'only_without_lemma': docs_without - docs_with,
            'overlap_ratio': len(docs_with & docs_without) / len(docs_with | docs_without) if docs_with | docs_without else 0
        }
