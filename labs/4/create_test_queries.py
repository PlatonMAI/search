# create_test_queries.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import logging
import argparse

from evaluation import TestQueryGenerator

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description='Генерация тестовых запросов')
    
    parser.add_argument('index_dir', help='Директория с индексом')
    parser.add_argument('output_file', help='Файл для сохранения запросов')
    parser.add_argument('--num-queries', type=int, default=50,
                       help='Количество запросов (по умолчанию: 50)')
    
    args = parser.parse_args()
    
    try:
        logger.info("Генерация тестовых запросов...")
        
        # Создание генератора
        generator = TestQueryGenerator(args.index_dir)
        
        # Генерация запросов
        test_queries = generator.generate_test_queries(num_queries=args.num_queries)
        
        # Сохранение
        generator.save_test_queries(test_queries, args.output_file)
        
        logger.info(f"✓ Сгенерировано {len(test_queries)} запросов")
        
        # Вывод примеров
        logger.info("\nПримеры запросов:")
        for i, query in enumerate(test_queries[:5], 1):
            logger.info(f"{i}. '{query['query']}' ({query['description']})")
            logger.info(f"   Релевантных документов: {len(query['relevant_docs'])}")
    
    except Exception as e:
        logger.error(f"Ошибка: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
