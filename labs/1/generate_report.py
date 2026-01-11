#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import json
from datetime import datetime

def load_statistics(stats_file="processed_data/statistics.txt"):
    """Загрузить статистику корпуса"""
    stats = {}
    try:
        with open(stats_file, 'r', encoding='utf-8') as f:
            for line in f:
                if ':' in line:
                    key, value = line.strip().split(':', 1)
                    stats[key.strip()] = value.strip()
    except FileNotFoundError:
        print(f"⚠ Файл статистики не найден: {stats_file}")
    return stats


def count_files(directory, extension):
    """Подсчитать количество файлов с заданным расширением"""
    if not os.path.exists(directory):
        return 0
    return len([f for f in os.listdir(directory) if f.endswith(extension)])


def generate_latex_results(stats, output_file="report_results.tex"):
    """Генерировать секцию результатов для LaTeX отчета"""
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("\\section{Результаты}\n\n")
        
        f.write("\\subsection{Статистика корпуса}\n\n")
        f.write("После скачивания и обработки получен следующий корпус документов:\n\n")
        
        f.write("\\begin{table}[h]\n")
        f.write("\\centering\n")
        f.write("\\begin{tabular}{|l|r|}\n")
        f.write("\\hline\n")
        f.write("\\textbf{Метрика} & \\textbf{Значение} \\\\\n")
        f.write("\\hline\n")
        
        if stats:
            num_docs = stats.get('Количество документов', 'N/A')
            raw_size = stats.get('Размер сырых данных (байт)', 'N/A')
            text_size = stats.get('Размер текста (байт)', 'N/A')
            avg_doc = stats.get('Средний размер документа (байт)', 'N/A')
            avg_text = stats.get('Средний размер текста (байт)', 'N/A')
            
            try:
                raw_mb = int(raw_size) / 1024 / 1024
                text_mb = int(text_size) / 1024 / 1024
                compression = (int(text_size) / int(raw_size)) * 100
                
                f.write(f"Количество документов & {num_docs} \\\\\n")
                f.write("\\hline\n")
                f.write(f"Размер сырых данных & {raw_size} байт ({raw_mb:.2f} МБ) \\\\\n")
                f.write("\\hline\n")
                f.write(f"Размер текста & {text_size} байт ({text_mb:.2f} МБ) \\\\\n")
                f.write("\\hline\n")
                f.write(f"Средний размер документа & {avg_doc} байт \\\\\n")
                f.write("\\hline\n")
                f.write(f"Средний размер текста & {avg_text} байт \\\\\n")
                f.write("\\hline\n")
                f.write(f"Коэффициент сжатия & {compression:.1f}\\% \\\\\n")
                f.write("\\hline\n")
            except:
                f.write("Ошибка обработки статистики & - \\\\\n")
                f.write("\\hline\n")
        
        f.write("\\end{tabular}\n")
        f.write("\\caption{Статистика обработанного корпуса}\n")
        f.write("\\end{table}\n\n")
        
        f.write("\\subsection{Примеры запросов к существующим поисковикам}\n\n")
        f.write("\\subsubsection{Встроенный поиск Википедии}\n\n")
        
        f.write("\\textbf{Запрос 1:} ``алгоритмы сортировки''\n\n")
        f.write("\\textit{URL:} \\url{https://ru.wikipedia.org/w/index.php?search=алгоритмы+сортировки}\n\n")
        f.write("\\textit{Недостатки:}\n")
        f.write("\\begin{itemize}\n")
        f.write("    \\item Поиск только по точному совпадению слов\n")
        f.write("    \\item Отсутствие ранжирования по релевантности\n")
        f.write("    \\item Не учитываются морфологические формы\n")
        f.write("\\end{itemize}\n\n")
        
        f.write("\\textbf{Запрос 2:} ``машинное обучение''\n\n")
        f.write("\\textit{URL:} \\url{https://ru.wikipedia.org/w/index.php?search=машинное+обучение}\n\n")
        f.write("\\textit{Недостатки:}\n")
        f.write("\\begin{itemize}\n")
        f.write("    \\item Плохо работает с синонимами\n")
        f.write("    \\item Нет учета контекста запроса\n")
        f.write("    \\item Низкая полнота (recall)\n")
        f.write("\\end{itemize}\n\n")
        
        f.write("\\subsubsection{Google (site:ru.wikipedia.org)}\n\n")
        
        f.write("\\textbf{Запрос 1:} ``объектно-ориентированное программирование site:ru.wikipedia.org''\n\n")
        f.write("\\textit{Недостатки:}\n")
        f.write("\\begin{itemize}\n")
        f.write("    \\item Неполная индексация корпуса\n")
        f.write("    \\item Задержка обновления индекса (2-7 дней)\n")
        f.write("    \\item Нет контроля над алгоритмом ранжирования\n")
        f.write("    \\item Показывает статьи вне нашей категории\n")
        f.write("\\end{itemize}\n\n")
        
        f.write("\\pagebreak\n\n")
    
    print(f"✓ Секция результатов сохранена в {output_file}")


def generate_full_report():
    """Генерировать полный отчет"""
    
    print("=" * 80)
    print("ГЕНЕРАЦИЯ ОТЧЕТА ПО ЛАБОРАТОРНОЙ РАБОТЕ №1")
    print("=" * 80)
    print()
    
    # Проверяем наличие необходимых файлов
    raw_files = count_files("raw_data", ".json")
    processed_files = count_files("processed_data", ".txt")
    
    print(f"Скачанных документов: {raw_files}")
    print(f"Обработанных документов: {processed_files}")
    print()
    
    if raw_files == 0:
        print("⚠ ПРЕДУПРЕЖДЕНИЕ: Нет скачанных документов!")
        print("   Запустите: python3 download_corpus.py 'Программирование' 50000 2")
        print()
    
    if processed_files == 0:
        print("⚠ ПРЕДУПРЕЖДЕНИЕ: Нет обработанных документов!")
        print("   Запустите: ./corpus_processor raw_data processed_data")
        print()
    
    # Загружаем статистику
    stats = load_statistics()
    
    # Генерируем секцию результатов
    generate_latex_results(stats)
    
    # Создаем summary
    summary_file = "lab1_summary.txt"
    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write("ЛАБОРАТОРНАЯ РАБОТА №1: ДОБЫЧА КОРПУСА ДОКУМЕНТОВ\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Дата: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        f.write("ВЫПОЛНЕННЫЕ ЗАДАЧИ:\n")
        f.write("  ✓ Выбор источника данных (Википедия)\n")
        f.write("  ✓ Скачивание корпуса документов\n")
        f.write("  ✓ Разработка парсера Wiki-разметки\n")
        f.write("  ✓ Извлечение чистого текста\n")
        f.write("  ✓ Сбор статистики\n")
        f.write("  ✓ Анализ существующих поисковиков\n\n")
        
        f.write("СТАТИСТИКА:\n")
        for key, value in stats.items():
            f.write(f"  {key}: {value}\n")
        f.write("\n")
        
        f.write("ФАЙЛЫ:\n")
        f.write(f"  - Скачанных документов: {raw_files}\n")
        f.write(f"  - Обработанных документов: {processed_files}\n")
        f.write(f"  - Список документов: processed_data/document_list.txt\n")
        f.write(f"  - Статистика: processed_data/statistics.txt\n")
        f.write(f"  - Сравнение поисковиков: search_comparison.txt\n\n")
        
        f.write("СЛЕДУЮЩИЕ ЛАБОРАТОРНЫЕ:\n")
        f.write("  - ЛР №2: Построение инвертированного индекса\n")
        f.write("  - ЛР №3: Булев поиск\n")
        f.write("  - ЛР №4: Ранжирование (TF-IDF, BM25)\n")
        f.write("  - ЛР №5: Сжатие индекса\n")
        f.write("  - ЛР №6: Толерантный поиск\n")
        f.write("  - ЛР №7: Веб-интерфейс\n")
    
    print(f"✓ Summary сохранен в {summary_file}")
    print()
    print("=" * 80)
    print("ОТЧЕТ СГЕНЕРИРОВАН")
    print("=" * 80)
    print()
    print("Файлы для отчета:")
    print("  1. report_results.tex - секция результатов для LaTeX")
    print("  2. lab1_summary.txt - краткое резюме")
    print("  3. search_comparison.txt - сравнение поисковиков")
    print("  4. processed_data/statistics.txt - статистика корпуса")
    print()


if __name__ == "__main__":
    generate_full_report()
