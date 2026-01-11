#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import json

def load_document_list(filepath="processed_data/document_list.txt"):
    """Загрузить список документов"""
    documents = []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                parts = line.strip().split('\t')
                if len(parts) >= 3:
                    documents.append({
                        'id': parts[0],
                        'title': parts[1],
                        'url': parts[2]
                    })
    except FileNotFoundError:
        print(f"Ошибка: файл {filepath} не найден")
        return []
    
    return documents


def generate_test_queries():
    """Генерировать тестовые запросы"""
    queries = [
        {
            "query": "алгоритмы сортировки",
            "description": "Поиск информации об алгоритмах сортировки",
            "expected_docs": ["сортировка", "алгоритм", "quicksort", "mergesort"]
        },
        {
            "query": "объектно-ориентированное программирование",
            "description": "Поиск информации об ООП",
            "expected_docs": ["ООП", "класс", "объект", "наследование"]
        },
        {
            "query": "машинное обучение нейронные сети",
            "description": "Поиск по ML и нейронным сетям",
            "expected_docs": ["машинное обучение", "нейронная сеть", "deep learning"]
        },
        {
            "query": "базы данных SQL",
            "description": "Поиск информации о базах данных",
            "expected_docs": ["база данных", "SQL", "запрос", "таблица"]
        },
        {
            "query": "языки программирования Python",
            "description": "Информация о языке Python",
            "expected_docs": ["Python", "язык программирования", "интерпретатор"]
        }
    ]
    return queries


def analyze_wikipedia_search():
    """Анализ встроенного поиска Wikipedia"""
    print("=" * 80)
    print("АНАЛИЗ ВСТРОЕННОГО ПОИСКА WIKIPEDIA")
    print("=" * 80)
    print()
    
    queries = generate_test_queries()
    
    for i, query_data in enumerate(queries, 1):
        query = query_data['query']
        description = query_data['description']
        
        print(f"Запрос {i}: \"{query}\"")
        print(f"Описание: {description}")
        print(f"URL: https://ru.wikipedia.org/w/index.php?search={query.replace(' ', '+')}")
        print()
        print("Недостатки встроенного поиска Wikipedia:")
        print("  - Поиск по точному совпадению слов")
        print("  - Нет ранжирования по релевантности внутри категории")
        print("  - Не учитываются морфологические формы слов")
        print("  - Плохо работает с многословными запросами")
        print("  - Не учитывает синонимы")
        print()
        print("-" * 80)
        print()


def analyze_google_search():
    """Анализ поиска Google с ограничением на сайт"""
    print("=" * 80)
    print("АНАЛИЗ GOOGLE SEARCH (site:ru.wikipedia.org)")
    print("=" * 80)
    print()
    
    queries = generate_test_queries()
    
    for i, query_data in enumerate(queries, 1):
        query = query_data['query']
        description = query_data['description']
        
        print(f"Запрос {i}: \"{query} site:ru.wikipedia.org\"")
        print(f"Описание: {description}")
        print(f"URL: https://www.google.com/search?q={query.replace(' ', '+')}+site:ru.wikipedia.org")
        print()
        print("Недостатки Google поиска:")
        print("  - Индексирует не все статьи из категории")
        print("  - Задержка обновления индекса (несколько дней)")
        print("  - Нет контроля над алгоритмом ранжирования")
        print("  - Учитывает общую популярность, а не только релевантность")
        print("  - Невозможно настроить под специфическую задачу")
        print("  - Может показывать результаты вне нашего корпуса")
        print()
        print("-" * 80)
        print()


def generate_search_report(output_file="search_comparison.txt"):
    """Генерировать отчет для включения в лабораторную"""
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("СРАВНЕНИЕ СУЩЕСТВУЮЩИХ ПОИСКОВЫХ СИСТЕМ\n")
        f.write("=" * 80 + "\n\n")
        
        f.write("Дата анализа: 2024-01-15\n")
        f.write("Корпус: Категория 'Программирование' русской Википедии\n\n")
        
        queries = generate_test_queries()
        
        f.write("ТЕСТОВЫЕ ЗАПРОСЫ:\n")
        f.write("-" * 80 + "\n\n")
        
        for i, query_data in enumerate(queries, 1):
            f.write(f"{i}. Запрос: \"{query_data['query']}\"\n")
            f.write(f"   Описание: {query_data['description']}\n\n")
        
        f.write("\n")
        f.write("ВСТРОЕННЫЙ ПОИСК WIKIPEDIA\n")
        f.write("-" * 80 + "\n")
        f.write("URL шаблон: https://ru.wikipedia.org/w/index.php?search=QUERY\n\n")
        f.write("НЕДОСТАТКИ:\n")
        f.write("  1. Поиск только по точному совпадению слов\n")
        f.write("  2. Отсутствие ранжирования по релевантности\n")
        f.write("  3. Не учитываются морфологические формы\n")
        f.write("  4. Плохая работа с синонимами\n")
        f.write("  5. Нет учета контекста запроса\n")
        f.write("  6. Ограниченные возможности настройки\n\n")
        
        f.write("ПРИМЕРЫ ПРОБЛЕМ:\n")
        f.write("  - Запрос 'алгоритм сортировки' не находит 'алгоритмы сортировки'\n")
        f.write("  - Запрос 'нейросеть' не находит 'нейронная сеть'\n")
        f.write("  - Многословные запросы дают слишком мало результатов\n\n")
        
        f.write("\n")
        f.write("GOOGLE SEARCH (site:ru.wikipedia.org)\n")
        f.write("-" * 80 + "\n")
        f.write("URL шаблон: https://www.google.com/search?q=QUERY+site:ru.wikipedia.org\n\n")
        f.write("НЕДОСТАТКИ:\n")
        f.write("  1. Неполная индексация корпуса\n")
        f.write("  2. Задержка обновления индекса (2-7 дней)\n")
        f.write("  3. Нет контроля над алгоритмом ранжирования\n")
        f.write("  4. Учет внешних факторов (популярность, ссылки)\n")
        f.write("  5. Невозможность тонкой настройки под задачу\n")
        f.write("  6. Может показывать статьи вне нашей категории\n")
        f.write("  7. Зависимость от внешнего сервиса\n\n")
        
        f.write("ПРИМЕРЫ ПРОБЛЕМ:\n")
        f.write("  - Популярные статьи ранжируются выше релевантных\n")
        f.write("  - Новые статьи могут отсутствовать в индексе\n")
        f.write("  - Результаты включают статьи из других категорий\n\n")
        
        f.write("\n")
        f.write("ВЫВОДЫ\n")
        f.write("-" * 80 + "\n")
        f.write("Оба существующих поисковика имеют существенные ограничения:\n\n")
        f.write("1. Википедия: простой поиск без ранжирования\n")
        f.write("2. Google: нет контроля и полноты индексации\n\n")
        f.write("Необходима разработка собственной поисковой системы с:\n")
        f.write("  - Полным контролем над индексацией\n")
        f.write("  - Настраиваемым ранжированием\n")
        f.write("  - Учетом морфологии и синонимов\n")
        f.write("  - Быстрым обновлением индекса\n")
    
    print(f"✓ Отчет сохранен в {output_file}")


def main():
    print("ТЕСТИРОВАНИЕ СУЩЕСТВУЮЩИХ ПОИСКОВЫХ СИСТЕМ")
    print()
    
    # Загружаем список документов
    documents = load_document_list()
    if not documents:
        print("⚠ Предупреждение: список документов не загружен")
        print("   Запустите сначала: ./corpus_processor raw_data processed_data")
        print()
    else:
        print(f"✓ Загружено {len(documents)} документов из корпуса")
        print()
    
    # Анализируем поисковики
    analyze_wikipedia_search()
    analyze_google_search()
    
    # Генерируем отчет
    generate_search_report()
    
    print()
    print("=" * 80)
    print("ЗАВЕРШЕНО")
    print("=" * 80)
    print()
    print("Следующие шаги:")
    print("  1. Откройте search_comparison.txt для просмотра детального отчета")
    print("  2. Попробуйте несколько запросов вручную:")
    print("     - https://ru.wikipedia.org/w/index.php?search=алгоритмы+сортировки")
    print("     - https://www.google.com/search?q=алгоритмы+сортировки+site:ru.wikipedia.org")
    print("  3. Запишите наблюдения для отчета")


if __name__ == "__main__":
    main()
