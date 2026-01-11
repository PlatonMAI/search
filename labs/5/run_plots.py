# run_plots.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import logging
import argparse

from zipf_analyzer import ZipfAnalyzer
from plot_zipf import ZipfPlotter

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description='Построение графиков для закона Ципфа')
    
    parser.add_argument('index_dir', help='Директория с инвертированным индексом')
    parser.add_argument('output_dir', help='Директория для сохранения графиков')
    parser.add_argument('--main-only', action='store_true',
                       help='Построить только основной график')
    
    args = parser.parse_args()
    
    try:
        logger.info("Загрузка индекса...")
        analyzer = ZipfAnalyzer(args.index_dir)
        
        logger.info("Создание графиков...")
        plotter = ZipfPlotter(analyzer)
        
        if args.main_only:
            plotter.plot_zipf_distribution(f"{args.output_dir}/zipf_distribution.png")
        else:
            plotter.generate_all_plots(args.output_dir)
        
        logger.info(f"\n✓ Графики сохранены в: {args.output_dir}")
        
    except Exception as e:
        logger.error(f"Ошибка: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
