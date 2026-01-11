# run_search.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import logging
import argparse
from pathlib import Path

from index_builder import InvertedIndex
from search_engine import SearchEngine

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def interactive_search(search_engine: SearchEngine):
    """
    Интерактивный поисковый интерфейс
    
    Args:
        search_engine: Поисковая система
    """
    print("\n" + "=" * 80)
    print("ПОИСКОВАЯ СИСТЕМА С ЛЕММАТИЗАЦИЕЙ")
    print("=" * 80)
    print("\nКоманды:")
    print("  <запрос>           - поиск с лемматизацией")
    print("  exact: <запрос>    - поиск без лемматизации")
    print("  compare: <запрос>  - сравнение с/без лемматизации")
    print("  stats              - статистика индекса")
    print("  quit / exit        - выход")
    print("=" * 80 + "\n")
    
    while True:
        try:
            query = input("Поиск> ").strip()
            
            if not query:
                continue
            
            if query.lower() in ['quit', 'exit', 'q']:
                print("До свидания!")
                break
            
            if query.lower() == 'stats':
                print_index_stats(search_engine.index)
                continue
            
            # Обработка команд
            if query.startswith('exact:'):
                # Поиск без лемматизации
                query = query[6:].strip()
                perform_search(search_engine, query, use_lemmatization=False)
            
            elif query.startswith('compare:'):
                # Сравнение
                query = query[8:].strip()
                compare_search(search_engine, query)
            
            else:
                # Обычный поиск с лемматизацией
                perform_search(search_engine, query, use_lemmatization=True)
        
        except KeyboardInterrupt:
            print("\n\nДо свидания!")
            break
        
        except Exception as e:
            print(f"Ошибка: {e}")


def perform_search(search_engine: SearchEngine, query: str, 
                  use_lemmatization: bool = True, top_k: int = 10):
    """
    Выполнение поиска
    
    Args:
        search_engine: Поисковая система
        query: Запрос
        use_lemmatization: Использовать ли лемматизацию
        top_k: Количество результатов
    """
    mode = "с лемматизацией" if use_lemmatization else "без лемматизации"
    print(f"\nПоиск ({mode}): '{query}'")
    print("-" * 80)
    
    results = search_engine.search(
        query,
        top_k=top_k,
        use_lemmatization=use_lemmatization,
        boost_exact_match=True
    )
    
    if not results:
        print("Ничего не найдено.")
        return
    
    print(f"Найдено документов: {len(results)}\n")
    
    for i, (doc_id, score, details) in enumerate(results, 1):
        print(f"{i}. Документ: {doc_id}")
        print(f"   Score: {score:.4f}")
        print(f"   Совпадений по леммам: {details['lemma_matches']}")
        if details['exact_matches'] > 0:
            print(f"   Точных совпадений: {details['exact_matches']} ⭐")
        print(f"   Длина документа: {details['doc_length']} токенов")
        print()


def compare_search(search_engine: SearchEngine, query: str, top_k: int = 5):
    """
    Сравнение результатов с лемматизацией и без
    
    Args:
        search_engine: Поисковая система
        query: Запрос
        top_k: Количество результатов
    """
    print(f"\nСравнение для запроса: '{query}'")
    print("=" * 80)
    
    comparison = search_engine.compare_with_without_lemmatization(query, top_k)
    
    # С лемматизацией
    print("\nС ЛЕММАТИЗАЦИЕЙ:")
    print("-" * 80)
    for i, (doc_id, score, details) in enumerate(comparison['with_lemmatization'], 1):
        print(f"{i}. {doc_id} (score: {score:.4f})")
    
    # Без лемматизации
    print("\nБЕЗ ЛЕММАТИЗАЦИИ:")
    print("-" * 80)
    for i, (doc_id, score, details) in enumerate(comparison['without_lemmatization'], 1):
        print(f"{i}. {doc_id} (score: {score:.4f})")
    
    # Анализ
    print("\nАНАЛИЗ:")
    print("-" * 80)
    print(f"Общих документов: {len(comparison['common_docs'])}")
    print(f"Только с лемматизацией: {len(comparison['only_with_lemma'])}")
    print(f"Только без лемматизации: {len(comparison['only_without_lemma'])}")
    print(f"Overlap ratio: {comparison['overlap_ratio']:.2%}")
    print()


def print_index_stats(index: InvertedIndex):
    """
    Вывод статистики индекса
    
    Args:
        index: Инвертированный индекс
    """
    print("\n" + "=" * 80)
    print("СТАТИСТИКА ИНДЕКСА")
    print("=" * 80)
    
    stats = index.stats
    
    print(f"Документов: {stats['total_documents']:,}")
    print(f"Всего терминов: {stats['total_terms']:,}")
    print(f"Уникальных терминов: {stats['unique_terms']:,}")
    
    if index.dual_index:
        print(f"Уникальных лемм: {stats.get('unique_lemmas', 0):,}")
        print(f"Уникальных оригиналов: {stats.get('unique_originals', 0):,}")
    
    print(f"Время индексации: {stats['indexing_time']:.2f} сек")
    
    avg_terms_per_doc = stats['total_terms'] / stats['total_documents']
    print(f"Средняя длина документа: {avg_terms_per_doc:.0f} терминов")
    
    print("=" * 80 + "\n")


def main():
    parser = argparse.ArgumentParser(description='Поисковая система')
    
    parser.add_argument('index_dir', help='Директория с индексом')
    parser.add_argument('--query', help='Поисковый запрос (для неинтерактивного режима)')
    parser.add_argument('--top-k', type=int, default=10, help='Количество результатов')
    parser.add_argument('--no-lemmatization', action='store_true',
                       help='Отключить лемматизацию')
    
    args = parser.parse_args()
    
    # Проверка существования индекса
    if not Path(args.index_dir).exists():
        logger.error(f"Индекс не найден: {args.index_dir}")
        sys.exit(1)
    
    try:
        # Загрузка индекса
        logger.info("Загрузка индекса...")
        index = InvertedIndex.load(args.index_dir)
        
        # Создание поисковой системы
        search_engine = SearchEngine(index)
        
        logger.info("Поисковая система готова")
        
        # Режим работы
        if args.query:
            # Неинтерактивный режим
            perform_search(
                search_engine,
                args.query,
                use_lemmatization=not args.no_lemmatization,
                top_k=args.top_k
            )
        else:
            # Интерактивный режим
            interactive_search(search_engine)
    
    except Exception as e:
        logger.error(f"Ошибка: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
