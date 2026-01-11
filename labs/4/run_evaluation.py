# run_evaluation.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import logging
import argparse
import json
from pathlib import Path

from index_builder import InvertedIndex
from search_engine import SearchEngine
from evaluation import SearchEvaluator, TestQueryGenerator

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('evaluation.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description='Оценка качества поиска')
    
    parser.add_argument('index_with_lemma', help='Индекс с лемматизацией')
    parser.add_argument('index_without_lemma', help='Индекс без лемматизации')
    parser.add_argument('test_queries', help='Файл с тестовыми запросами')
    parser.add_argument('--output', default='evaluation_results.json',
                       help='Файл для сохранения результатов')
    
    args = parser.parse_args()
    
    try:
        # Загрузка индекса с лемматизацией
        logger.info("Загрузка индекса с лемматизацией...")
        index_with = InvertedIndex.load(args.index_with_lemma)
        search_with = SearchEngine(index_with)
        
        # Загрузка индекса без лемматизации
        logger.info("Загрузка индекса без лемматизации...")
        index_without = InvertedIndex.load(args.index_without_lemma)
        search_without = SearchEngine(index_without)
        
        # Загрузка тестовых запросов
        logger.info("Загрузка тестовых запросов...")
        test_queries = TestQueryGenerator.load_test_queries(args.test_queries)
        logger.info(f"Загружено {len(test_queries)} запросов")
        
        # Оценка с лемматизацией
        logger.info("\n" + "=" * 80)
        logger.info("ОЦЕНКА С ЛЕММАТИЗАЦИЕЙ")
        logger.info("=" * 80)
        evaluator_with = SearchEvaluator(search_with)
        results_with = evaluator_with.evaluate_test_set(test_queries, use_lemmatization=True)
        
        # Оценка без лемматизации
        logger.info("\n" + "=" * 80)
        logger.info("ОЦЕНКА БЕЗ ЛЕММАТИЗАЦИИ")
        logger.info("=" * 80)
        evaluator_without = SearchEvaluator(search_without)
        results_without = evaluator_without.evaluate_test_set(test_queries, use_lemmatization=False)
        
        # Сравнение
        logger.info("\n" + "=" * 80)
        logger.info("СРАВНЕНИЕ РЕЗУЛЬТАТОВ")
        logger.info("=" * 80)
        
        comparison = compare_results(results_with, results_without)
        
        # Анализ запросов с ухудшением
        degraded_queries = find_degraded_queries(
            results_with['individual_results'],
            results_without['individual_results']
        )
        
        if degraded_queries:
            logger.info("\n" + "=" * 80)
            logger.info("АНАЛИЗ ЗАПРОСОВ С УХУДШЕНИЕМ")
            logger.info("=" * 80)
            
            for i, query_data in enumerate(degraded_queries[:10], 1):
                logger.info(f"\n{i}. Запрос: '{query_data['query']}'")
                logger.info(f"   NDCG без леммат.: {query_data['ndcg_without']:.4f}")
                logger.info(f"   NDCG с леммат.:   {query_data['ndcg_with']:.4f}")
                logger.info(f"   Ухудшение:        {query_data['degradation']:.4f}")
                
                # Причины ухудшения
                analyze_degradation_causes(query_data, search_with, search_without)
        
        # Сохранение результатов
        save_results(
            {
                'with_lemmatization': results_with,
                'without_lemmatization': results_without,
                'comparison': comparison,
                'degraded_queries': degraded_queries
            },
            args.output
        )
        
        logger.info(f"\n✓ Результаты сохранены в {args.output}")
    
    except Exception as e:
        logger.error(f"Ошибка: {e}", exc_info=True)
        sys.exit(1)


def compare_results(results_with: dict, results_without: dict) -> dict:
    """Сравнение результатов"""
    
    improvements = {
        'precision@k': results_with['mean_precision@k'] - results_without['mean_precision@k'],
        'recall@k': results_with['mean_recall@k'] - results_without['mean_recall@k'],
        'f1@k': results_with['mean_f1@k'] - results_without['mean_f1@k'],
        'map': results_with['map'] - results_without['map'],
        'ndcg@k': results_with['mean_ndcg@k'] - results_without['mean_ndcg@k'],
        'mrr': results_with['mean_mrr'] - results_without['mean_mrr']
    }
    
    logger.info(f"\nКоличество запросов: {results_with['num_queries']}")
    logger.info("\n" + "-" * 80)
    logger.info(f"{'Метрика':<20} {'Без леммат.':<15} {'С леммат.':<15} {'Изменение':<15}")
    logger.info("-" * 80)
    
    metrics = [
        ('Precision@10', 'mean_precision@k', 'precision@k'),
        ('Recall@10', 'mean_recall@k', 'recall@k'),
        ('F1@10', 'mean_f1@k', 'f1@k'),
        ('MAP', 'map', 'map'),
        ('NDCG@10', 'mean_ndcg@k', 'ndcg@k'),
        ('MRR', 'mean_mrr', 'mrr')
    ]
    
    for label, key, imp_key in metrics:
        wo_val = results_without[key]
        w_val = results_with[key]
        change = improvements[imp_key]
        
        change_str = f"{change:+.4f}"
        if change > 0:
            change_str += " ↑"
        elif change < 0:
            change_str += " ↓"
        else:
            change_str += " ="
        
        logger.info(f"{label:<20} {wo_val:<15.4f} {w_val:<15.4f} {change_str:<15}")
    
    logger.info("-" * 80)
    
    # Общий вывод
    positive_changes = sum(1 for v in improvements.values() if v > 0)
    negative_changes = sum(1 for v in improvements.values() if v < 0)
    
    logger.info("\nИтог:")
    logger.info(f"  Улучшений: {positive_changes}/6 метрик")
    logger.info(f"  Ухудшений: {negative_changes}/6 метрик")
    
    if improvements['map'] > 0:
        logger.info(f"  MAP улучшилась на {improvements['map']:.4f} ({improvements['map']/results_without['map']*100:+.1f}%)")
    else:
        logger.info(f"  MAP ухудшилась на {abs(improvements['map']):.4f} ({improvements['map']/results_without['map']*100:.1f}%)")
    
    return improvements


def find_degraded_queries(with_lemma: list, without_lemma: list) -> list:
    """Поиск запросов с ухудшением качества"""
    
    degraded = []
    
    for w, wo in zip(with_lemma, without_lemma):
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
    
    degraded.sort(key=lambda x: x['degradation'], reverse=True)
    
    return degraded


def analyze_degradation_causes(query_data: dict, search_with: SearchEngine, 
                               search_without: SearchEngine):
    """Анализ причин ухудшения"""
    
    query = query_data['query']
    
    logger.info("\n   Анализ причин:")
    
    # Получаем результаты
    results_with = search_with.search(query, top_k=5, use_lemmatization=True)
    results_without = search_without.search(query, top_k=5, use_lemmatization=False)
    
    docs_with = set(doc_id for doc_id, _, _ in results_with)
    docs_without = set(doc_id for doc_id, _, _ in results_without)
    
    # 1. Проверка пересечения
    overlap = len(docs_with & docs_without) / len(docs_with | docs_without) if docs_with | docs_without else 0
    if overlap < 0.3:
        logger.info(f"   • Низкое пересечение результатов ({overlap:.1%})")
    
    # 2. Изменение терминов
    if search_with.lemmatizer:
        original_terms = query.lower().split()
        lemmatized_terms = search_with.lemmatizer.process_for_search(query, use_lemmatization=True)
        
        changed_terms = []
        for orig, lemma in zip(original_terms, lemmatized_terms):
            if orig != lemma:
                changed_terms.append((orig, lemma))
        
        if changed_terms:
            logger.info("   • Изменение терминов:")
            for orig, lemma in changed_terms:
                logger.info(f"     '{orig}' → '{lemma}'")
    
    # 3. Потерянные релевантные документы
    lost_docs = docs_without - docs_with
    if lost_docs:
        logger.info(f"   • Потеряно {len(lost_docs)} документов при лемматизации")
    
    # 4. Предложения по улучшению
    logger.info("\n   Предложения по улучшению:")
    
    if overlap < 0.5:
        logger.info("   • Использовать больший вес для оригинальных форм")
        logger.info("   • Добавить в индекс синонимы и связанные термины")
    
    if changed_terms:
        logger.info("   • Проверить корректность лемматизации для этих терминов")
        logger.info("   • Рассмотреть использование словаря исключений")
    
    if len(results_with) < len(results_without):
        logger.info("   • Использовать OR-семантику вместо AND")
        logger.info("   • Уменьшить минимальный порог релевантности")


def save_results(results: dict, output_file: str):
    """Сохранение результатов"""
    
    # Подготовка для JSON
    def prepare_for_json(obj):
        if isinstance(obj, set):
            return list(obj)
        elif isinstance(obj, dict):
            return {k: prepare_for_json(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [prepare_for_json(item) for item in obj]
        else:
            return obj
    
    serializable_results = prepare_for_json(results)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(serializable_results, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
