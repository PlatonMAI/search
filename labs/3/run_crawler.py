#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import yaml
import logging
from pathlib import Path

from crawler import WebCrawler


def setup_logging(config: dict):
    """
    Настройка логирования
    
    Args:
        config: Конфигурация логирования
    """
    log_level = config.get('level', 'INFO')
    log_file = config.get('file', 'crawler.log')
    log_format = config.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # Настройка для файла
    logging.basicConfig(
        level=getattr(logging, log_level),
        format=log_format,
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Отключаем излишний вывод от библиотек
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)


def load_config(config_path: str) -> dict:
    """
    Загрузка конфигурации из YAML
    
    Args:
        config_path: Путь к файлу конфигурации
    
    Returns:
        Словарь с конфигурацией
    """
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        print(f"Ошибка: Файл конфигурации не найден: {config_path}")
        sys.exit(1)
    except yaml.YAMLError as e:
        print(f"Ошибка парсинга YAML: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Ошибка загрузки конфигурации: {e}")
        sys.exit(1)


def validate_config(config: dict) -> bool:
    """
    Валидация конфигурации
    
    Args:
        config: Конфигурация
    
    Returns:
        True если конфигурация валидна
    """
    required_sections = ['db', 'logic', 'extraction', 'logging']
    
    for section in required_sections:
        if section not in config:
            print(f"Ошибка: Отсутствует обязательная секция '{section}' в конфигурации")
            return False
    
    # Проверка наличия начальных URL
    if not config['logic'].get('seed_urls'):
        print("Предупреждение: Не указаны начальные URL (seed_urls)")
    
    return True


def main():
    """Главная функция"""
    
    # Проверка аргументов
    if len(sys.argv) < 2:
        print("Использование: python3 run_crawler.py <путь_к_config.yaml>")
        print("\nПример:")
        print("  python3 run_crawler.py config.yaml")
        sys.exit(1)
    
    config_path = sys.argv[1]
    
    # Проверка существования файла
    if not Path(config_path).exists():
        print(f"Ошибка: Файл конфигурации не найден: {config_path}")
        sys.exit(1)
    
    # Загрузка конфигурации
    print(f"Загрузка конфигурации из {config_path}...")
    config = load_config(config_path)
    
    # Валидация
    if not validate_config(config):
        sys.exit(1)
    
    # Настройка логирования
    setup_logging(config.get('logging', {}))
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 80)
    logger.info("ПОИСКОВЫЙ РОБОТ")
    logger.info("=" * 80)
    logger.info(f"Конфигурация загружена: {config_path}")
    
    try:
        # Создание и запуск робота
        crawler = WebCrawler(config)
        crawler.crawl()
        
    except KeyboardInterrupt:
        logger.info("\nРабота прервана пользователем")
        sys.exit(0)
        
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
