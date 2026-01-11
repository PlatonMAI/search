# evaluation.py
import json
import logging
from typing import List, Dict, Tuple, Set
from collections import defaultdict
import math

from search_engine import SearchEngine

logger = logging.getLogger(__name__)


class SearchEvaluator:
    """Оценка качества поисковой системы"""
    
    def __init__(self, search_engine: SearchEngine):
        """
        Инициализация оценщика
        
        Args:
            search_engine: Поисковая система
        """
        self.search_engine = search_engine
    
    def evaluate_query(self, query: str, relevant_docs: Set[str], 
                      top_k: int = 10, use_lemmatization: bool = True) -> dict:
        """
        Оценка качества для одного запроса
        
        Args:
            query: Поисковый запрос
            relevant_docs: Множество релевантных документов
            top_k: Количество результатов
            use_lemmatization: Использовать ли лемматизацию
        
        Returns:
            Словарь с метриками
        """
        # Выполняем поиск
        results = self.search_engine.search(
            query, 
            top_k=top_k, 
            use_lemmatization=use_lemmatization
        )
        
        # Извлекаем ID документов
        retrieved_docs = [doc_id for doc_id, _, _ in results]
        
        # Вычисляем метрики
        metrics = self._calculate_metrics(retrieved_docs, relevant_docs, top_k)
        
        return metrics
    
    def _calculate_metrics(self, retrieved: List[str], relevant: Set[str], k: int) -> dict:
        """
        Вычисление метрик качества
        
        Args:
            retrieved: Список найденных документов (упорядоченный)
            relevant: Множество релевантных документов
            k: Количество результатов
        
        Returns:
            Словарь с метриками
        """
        # Precision@K
        retrieved_set = set(retrieved[:k])
        relevant_retrieved = retrieved_set & relevant
        
        precision_at_k = len(relevant_retrieved) / k if k > 0 else 0.0
        
        # Recall@K
        recall_at_k = len(relevant_retrieved) / len(relevant) if relevant else 0.0
        
        # F1@K
        if precision_at_k + recall_at_k > 0:
            f1_at_k = 2 * (precision_at_k * recall_at_k) / (precision_at_k + recall_at_k)
        else:
            f1_at_k = 0.0
        
        # Average Precision (AP)
        ap = self._calculate_ap(retrieved, relevant)
        
        # DCG@K и NDCG@K
        dcg_at_k = self._calculate_dcg(retrieved[:k], relevant)
        ideal_ranking = list(relevant) + [d for d in retrieved if d not in relevant]
        idcg_at_k = self._calculate_dcg(ideal_ranking[:k], relevant)
        ndcg_at_k = dcg_at_k / idcg_at_k if idcg_at_k > 0 else 0.0
        
        # MRR (Mean Reciprocal Rank)
        mrr = self._calculate_mrr(retrieved, relevant)
        
        return {
            'precision@k': precision_at_k,
            'recall@k': recall_at_k,
            'f1@k': f1_at_k,
            'average_precision': ap,
            'dcg@k': dcg_at_k,
            'ndcg@k': ndcg_at_k,
            'mrr': mrr,
            'retrieved_count': len(retrieved),
            'relevant_retrieved_count': len(relevant_retrieved),
            'total_relevant': len(relevant)
        }
    
    def _calculate_ap(self, retrieved: List[str], relevant: Set[str]) -> float:
        """
        Вычисление Average Precision
        
        Args:
            retrieved: Список найденных документов
            relevant: Множество релевантных документов
        
        Returns:
            Average Precision
        """
        if not relevant:
            return 0.0
        
        relevant_count = 0
        precision_sum = 0.0
        
        for i, doc_id in enumerate(retrieved, 1):
            if doc_id in relevant:
                relevant_count += 1
                precision_at_i = relevant_count / i
                precision_sum += precision_at_i
        
        return precision_sum / len(relevant)
    
    def _calculate_dcg(self, retrieved: List[str], relevant: Set[str]) -> float:
        """
        Вычисление Discounted Cumulative Gain
        
        Args:
            retrieved: Список найденных документов
            relevant: Множество релевантных документов
        
        Returns:
            DCG
        """
        dcg = 0.0
        
        for i, doc_id in enumerate(retrieved, 1):
            # Релевантность: 1 если релевантен, 0 если нет
            rel = 1 if doc_id in relevant else 0
            
            # DCG формула: rel / log2(i + 1)
            dcg += rel / math.log2(i + 1)
        
        return dcg
    
    def _calculate_mrr(self, retrieved: List[str], relevant: Set[str]) -> float:
        """
        Вычисление Mean Reciprocal Rank
        
        Args:
            retrieved: Список найденных документов
            relevant: Множество релевантных документов
        
        Returns:
            MRR
        """
        for i, doc_id in enumerate(retrieved, 1):
            if doc_id in relevant:
                return 1.0 / i
        
        return 0.0
    
    def evaluate_test_set(self, test_queries: List[Dict], 
                         use_lemmatization: bool = True) -> dict:
        """
        Оценка на наборе тестовых запросов
        
        Args:
            test_queries: Список тестовых запросов
                         Формат: [{'query': str, 'relevant_docs': Set[str]}]
            use_lemmatization: Использовать ли лемматизацию
        
        Returns:
            Агрегированные метрики
        """
        all_metrics = []
        
        for test_case in test_queries:
            query = test_case['query']
            relevant_docs = test_case['relevant_docs']
            
            metrics = self.evaluate_query(query, relevant_docs, 
                                         use_lemmatization=use_lemmatization)
            metrics['query'] = query
            all_metrics.append(metrics)
        
        # Агрегирование
        aggregated = self._aggregate_metrics(all_metrics)
        
        return aggregated
    
    def _aggregate_metrics(self, all_metrics: List[dict]) -> dict:
        """
        Агрегирование метрик по всем запросам
        
        Args:
            all_metrics: Список метрик для каждого запроса
        
        Returns:
            Агрегированные метрики
        """
        if not all_metrics:
            return {}
        
        aggregated = {
            'num_queries': len(all_metrics),
            'mean_precision@k': sum(m['precision@k'] for m in all_metrics) / len(all_metrics),
            'mean_recall@k': sum(m['recall@k'] for m in all_metrics) / len(all_metrics),
            'mean_f1@k': sum(m['f1@k'] for m in all_metrics) / len(all_metrics),
            'map': sum(m['average_precision'] for m in all_metrics) / len(all_metrics),
            'mean_ndcg@k': sum(m['ndcg@k'] for m in all_metrics) / len(all_metrics),
            'mean_mrr': sum(m['mrr'] for m in all_metrics) / len(all_metrics),
            'individual_results': all_metrics
        }
        
        return aggregated
    
    def compare_with_without_lemmatization(self, test_queries: List[Dict]) -> dict:
        """
        Сравнение качества с лемматизацией и без
        
        Args:
            test_queries: Список тестовых запросов
        
        Returns:
            Словарь с результатами сравнения
        """
        logger.info("=" * 80)
        logger.info("СРАВНЕНИЕ: С ЛЕММАТИЗАЦИЕЙ vs БЕЗ ЛЕММАТИЗАЦИИ")
        logger.info("=" * 80)
        
        # Оценка с лемматизацией
        results_with = self.evaluate_test_set(test_queries, use_lemmatization=True)
        
        # Оценка без лемматизации
        results_without = self.evaluate_test_set(test_queries, use_lemmatization=False)
        
        # Вычисление изменений
        improvements = {
            'precision@k': results_with['mean_precision@k'] - results_without['mean_precision@k'],
            'recall@k': results_with['mean_recall@k'] - results_without['mean_recall@k'],
            'f1@k': results_with['mean_f1@k'] - results_without['mean_f1@k'],
            'map': results_with['map'] - results_without['map'],
            'ndcg@k': results_with['mean_ndcg@k'] - results_without['mean_ndcg@k'],
            'mrr': results_with['mean_mrr'] - results_without['mean_mrr']
        }
        
        # Вывод результатов
        self._print_comparison(results_with, results_without, improvements)
        
        # Анализ запросов с ухудшением
        degraded_queries = self._find_degraded_queries(
            results_with['individual_results'],
            results_without['individual_results']
        )
        
        return {
            'with_lemmatization': results_with,
            'without_lemmatization': results_without,
            'improvements': improvements,
            'degraded_queries': degraded_queries
        }
    
    def _print_comparison(self, with_lemma: dict, without_lemma: dict, 
                         improvements: dict):
        """Вывод сравнения результатов"""
        
        logger.info(f"\nКоличество запросов: {with_lemma['num_queries']}")
        logger.info("\n" + "-" * 80)
        logger.info(f"{'Метрика':<20} {'Без леммат.':<15} {'С леммат.':<15} {'Изменение':<15}")
        logger.info("-" * 80)
        
        metrics = [
            ('Precision@10', 'mean_precision@k'),
            ('Recall@10', 'mean_recall@k'),
            ('F1@10', 'mean_f1@k'),
            ('MAP', 'map'),
            ('NDCG@10', 'mean_ndcg@k'),
            ('MRR', 'mean_mrr')
        ]
        
        for label, key in metrics:
            wo_val = without_lemma[key]
            w_val = with_lemma[key]
            change = improvements[key.replace('mean_', '').replace('map', 'map')]
            
            change_str = f"{change:+.4f}"
            if change > 0:
                change_str += " ↑"
            elif change < 0:
                change_str += " ↓"
            else:
                change_str += " ="
            
            logger.info(f"{label:<20} {wo_val:<15.4f} {w_val:<15.4f} {change_str:<15}")
        
        logger.info("-" * 80)
    
    def _find_degraded_queries(self, with_lemma: List[dict], 
                              without_lemma: List[dict]) -> List[dict]:
        """
        Поиск запросов с ухудшением качества
        
        Args:
            with_lemma: Результаты с лемматизацией
            without_lemma: Результаты без лемматизации
        
        Returns:
            Список запросов с ухудшением
        """
        degraded = []
        
        for w, wo in zip(with_lemma, without_lemma):
            # Сравниваем по NDCG
            if w['ndcg@k'] < wo['ndcg@k']:
                degraded.append({
                    'query': w['query'],
                    'ndcg_with': w['ndcg@k'],
                    'ndcg_without': wo['ndcg@k'],
                    'degradation': wo['ndcg@k'] - w['ndcg@k'],
                    'precision_with': w['precision@k'],
                    'precision_without': wo['precision@k'],
                    'recall_with': w['recall@k'],
                    'recall_without': wo['recall@k']
                })
        
        # Сортируем по величине ухудшения
        degraded.sort(key=lambda x: x['degradation'], reverse=True)
        
        return degraded
    
    def analyze_degraded_queries(self, degraded_queries: List[dict]):
        """
        Анализ запросов с ухудшением качества
        
        Args:
            degraded_queries: Список запросов с ухудшением
        """
        if not degraded_queries:
            logger.info("\nЗапросов с ухудшением качества не найдено!")
            return
        
        logger.info("\n" + "=" * 80)
        logger.info(f"АНАЛИЗ ЗАПРОСОВ С УХУДШЕНИЕМ КАЧЕСТВА ({len(degraded_queries)} запросов)")
        logger.info("=" * 80)
        
        for i, query_data in enumerate(degraded_queries[:10], 1):  # Топ-10
            logger.info(f"\n{i}. Запрос: '{query_data['query']}'")
            logger.info(f"   NDCG без леммат.: {query_data['ndcg_without']:.4f}")
            logger.info(f"   NDCG с леммат.:   {query_data['ndcg_with']:.4f}")
            logger.info(f"   Ухудшение:        {query_data['degradation']:.4f}")
            
            # Анализ причин
            self._analyze_query_degradation(query_data['query'])
    
    def _analyze_query_degradation(self, query: str):
        """
        Анализ причин ухудшения для конкретного запроса
        
        Args:
            query: Поисковый запрос
        """
        # Получаем результаты с лемматизацией и без
        comparison = self.search_engine.compare_with_without_lemmatization(query, top_k=5)
        
        logger.info(f"\n   Возможные причины:")
        
        # Анализ 1: Overlap между результатами
        overlap = comparison['overlap_ratio']
        if overlap < 0.3:
            logger.info(f"   - Низкое пересечение результатов ({overlap:.2%})")
            logger.info(f"     Лемматизация привела к совершенно другим документам")
        
        # Анализ 2: Термины запроса
        if self.search_engine.lemmatizer:
            original_terms = query.lower().split()
            lemmatized_terms = self.search_engine.lemmatizer.process_for_search(
                query, use_lemmatization=True
            )
            
            if original_terms != lemmatized_terms:
                logger.info(f"   - Изменение терминов после лемматизации:")
                for orig, lemma in zip(original_terms, lemmatized_terms):
                    if orig != lemma:
                        logger.info(f"     '{orig}' → '{lemma}'")
        
        # Анализ 3: Количество найденных документов
        docs_with = len(comparison['with_lemmatization'])
        docs_without = len(comparison['without_lemmatization'])
        
        if docs_with < docs_without:
            logger.info(f"   - Меньше результатов с лемматизацией ({docs_with} vs {docs_without})")
        
        # Анализ 4: Уникальные документы
        only_with = comparison['only_with_lemma']
        only_without = comparison['only_without_lemma']
        
        if only_without:
            logger.info(f"   - {len(only_without)} релевантных документов потеряны при лемматизации")


class TestQueryGenerator:
    """Генератор тестовых запросов"""
    
    def __init__(self, index_path: str):
        """
        Args:
            index_path: Путь к индексу
        """
        from index_builder import InvertedIndex
        self.index = InvertedIndex.load(index_path)
    
    def generate_test_queries(self, num_queries: int = 50) -> List[Dict]:
        """
        Генерация тестовых запросов
        
        Args:
            num_queries: Количество запросов
        
        Returns:
            Список тестовых запросов
        """
        test_queries = []
        
        # Различные типы запросов
        
        # 1. Запросы с разными словоформами
        morphological_queries = [
            {
                'query': 'программы обучения',
                'description': 'Множественное число',
                'variants': ['программа обучения', 'программе обучения']
            },
            {
                'query': 'нейронные сети',
                'description': 'Прилагательное + существительное',
                'variants': ['нейронная сеть', 'нейронной сети']
            },
            {
                'query': 'алгоритм сортировки',
                'description': 'Родительный падеж',
                'variants': ['алгоритмы сортировки', 'алгоритму сортировки']
            }
        ]
        
        # 2. Запросы с глаголами
        verb_queries = [
            {
                'query': 'обучает нейронные сети',
                'description': 'Глагол в настоящем времени',
                'variants': ['обучение нейронных сетей', 'обучать нейронные сети']
            },
            {
                'query': 'классифицирует изображения',
                'description': 'Глагол классификации',
                'variants': ['классификация изображений', 'классифицировать изображения']
            }
        ]
        
        # 3. Технические термины
        technical_queries = [
            {
                'query': 'машинное обучение',
                'description': 'Устоявшийся термин',
                'variants': ['машинного обучения', 'машинному обучению']
            },
            {
                'query': 'искусственный интеллект',
                'description': 'Составной термин',
                'variants': ['искусственного интеллекта', 'искусственным интеллектом']
            }
        ]
        
        # Для каждого запроса создаем тестовый случай
        all_query_sets = [morphological_queries, verb_queries, technical_queries]
        
        for query_set in all_query_sets:
            for query_data in query_set:
                # Находим релевантные документы по основному запросу
                relevant_docs = self._find_relevant_docs(query_data['query'])
                
                if relevant_docs:
                    test_queries.append({
                        'query': query_data['query'],
                        'relevant_docs': relevant_docs,
                        'description': query_data['description'],
                        'type': 'primary'
                    })
                    
                    # Добавляем варианты
                    for variant in query_data.get('variants', []):
                        variant_relevant = self._find_relevant_docs(variant)
                        test_queries.append({
                            'query': variant,
                            'relevant_docs': variant_relevant,
                            'description': f"{query_data['description']} (вариант)",
                            'type': 'variant',
                            'primary_query': query_data['query']
                        })
        
        return test_queries[:num_queries]
    
    def _find_relevant_docs(self, query: str, threshold: int = 2) -> Set[str]:
        """
        Поиск релевантных документов для запроса
        
        Args:
            query: Запрос
            threshold: Минимальное количество совпадающих терминов
        
        Returns:
            Множество ID релевантных документов
        """
        terms = query.lower().split()
        doc_matches = defaultdict(int)
        
        for term in terms:
            postings = self.index.index.get(term, {})
            for doc_id in postings.keys():
                doc_matches[doc_id] += 1
        
        # Считаем релевантными документы с >= threshold совпадениями
        relevant = {doc_id for doc_id, count in doc_matches.items() 
                   if count >= threshold}
        
        return relevant
    
    def save_test_queries(self, test_queries: List[Dict], output_file: str):
        """
        Сохранение тестовых запросов
        
        Args:
            test_queries: Список тестовых запросов
            output_file: Файл для сохранения
        """
        # Конвертируем sets в lists для JSON
        serializable_queries = []
        for query in test_queries:
            serializable_query = query.copy()
            serializable_query['relevant_docs'] = list(query['relevant_docs'])
            serializable_queries.append(serializable_query)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(serializable_queries, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Сохранено {len(test_queries)} тестовых запросов в {output_file}")
    
    @staticmethod
    def load_test_queries(input_file: str) -> List[Dict]:
        """
        Загрузка тестовых запросов
        
        Args:
            input_file: Файл с запросами
        
        Returns:
            Список тестовых запросов
        """
        with open(input_file, 'r', encoding='utf-8') as f:
            queries = json.load(f)
        
        # Конвертируем lists обратно в sets
        for query in queries:
            query['relevant_docs'] = set(query['relevant_docs'])
        
        return queries
