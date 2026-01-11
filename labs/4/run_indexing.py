# run_indexing.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import logging
import argparse
from pathlib import Path

from index_builder import IndexBuilder
from lemmatizer import Lemmatizer

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('indexing.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description='Построение инвертированного индекса')
    
    parser.add_argument('tokens_dir', help='Директория с токенизированными документами')
    parser.add_argument('output_dir', help='Директория для сохранения индекса')
    parser.add_argument('--no-lemmatization', action='store_true',
                       help='Отключить лемматизацию')
    parser.add_argument('--no-dual-index', action='store_true',
                       help='Отключить двойной индекс')
    
    args = parser.parse_args()
    
    # Проверка существования директории
    if not Path(args.tokens_dir).exists():
        logger.error(f"Директория не найдена: {args.tokens_dir}")
        sys.exit(1)
    
    # Параметры
    use_lemmatization = not args.no_lemmatization
    dual_index = not args.no_dual_index
    
    logger.info("=" * 80)
    logger.info("ПОСТРОЕНИЕ ИНВЕРТИРОВАННОГО ИНДЕКСА")
    logger.info("=" * 80)
    logger.info(f"Входная директория: {args.tokens_dir}")
    logger.info(f"Выходная директория: {args.output_dir}")
    logger.info(f"Лемматизация: {'ВКЛ' if use_lemmatization else 'ВЫКЛ'}")
    logger.info(f"Двойной индекс: {'ВКЛ' if dual_index else 'ВЫКЛ'}")
    logger.info("=" * 80)
    
    try:
        # Создание билдера
        builder = IndexBuilder(config={})
        
        # Построение индекса
        index = builder.build_index(
            tokens_dir=args.tokens_dir,
            output_dir=args.output_dir,
            use_lemmatization=use_lemmatization,
            dual_index=dual_index
        )
        
        logger.info("\n✓ Индексация завершена успешно")
        logger.info(f"Индекс сохранен в: {args.output_dir}")
        
        # Сохранение кэша лемматизатора
        if use_lemmatization:
            lemmatizer = Lemmatizer()
            lemmatizer.save_cache()
        
    except KeyboardInterrupt:
        logger.info("\nИндексация прервана пользователем")
        sys.exit(0)
    
    except Exception as e:
        logger.error(f"Ошибка при индексации: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
