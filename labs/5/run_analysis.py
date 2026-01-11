# run_analysis.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import logging
import argparse

from zipf_analyzer import ZipfAnalyzer

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('zipf_analysis.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description='Анализ распределения терминов по закону Ципфа')
    
    parser.add_argument('index_dir', help='Директория с инвертированным индексом')
    parser.add_argument('output_dir', help='Директория для сохранения результатов')
    
    args = parser.parse_args()
    
    try:
        logger.info("=" * 80)
        logger.info("АНАЛИЗ ЗАКОНА ЦИПФА")
        logger.info("=" * 80)
        
        # Создание анализатора
        analyzer = ZipfAnalyzer(args.index_dir)
        
        # Анализ
        analyzer.print_summary()
        
        # Сохранение результатов
        analyzer.save_results(args.output_dir)
        
        logger.info("\n✓ Анализ завершен успешно")
        logger.info(f"Результаты сохранены в: {args.output_dir}")
        
    except Exception as e:
        logger.error(f"Ошибка: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
