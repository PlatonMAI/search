# generate_report.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import sys
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def generate_text_report(results_dir: str):
    """
    Генерация текстового отчета
    
    Args:
        results_dir: Директория с результатами
    """
    report = []
    report.append("=" * 80)
    report.append("ОТЧЕТ: АНАЛИЗ ЗАКОНА ЦИПФА")
    report.append("=" * 80)
    report.append("")
    
    # Загрузка статистики
    try:
        with open(f"{results_dir}/statistics.json", 'r') as f:
            stats = json.load(f)
        
        report.append("1. ОБЩАЯ СТАТИСТИКА")
        report.append("-" * 80)
        report.append(f"Размер словаря: {stats['vocabulary_size']:,} уникальных терминов")
        report.append(f"Всего вхождений: {stats['total_terms']:,}")
        report.append(f"Средняя частота: {stats['mean_frequency']:.2f}")
        report.append(f"Медианная частота: {stats['median_frequency']:.0f}")
        report.append(f"Стандартное отклонение: {stats['std_frequency']:.2f}")
        report.append("")
        report.append(f"Hapax legomena (частота=1): {stats['hapax_legomena']:,} ({stats['hapax_percentage']:.1f}%)")
        report.append("")
        
        # Покрытие
        report.append("2. ПОКРЫТИЕ КОРПУСА")
        report.append("-" * 80)
        for n in [10, 100, 1000, 10000]:
            key = f'coverage_top_{n}'
            if key in stats:
                report.append(f"Топ-{n:,} терминов покрывают: {stats[key]:.2f}% корпуса")
        report.append("")
        
    except FileNotFoundError:
        report.append("Статистика не найдена")
        report.append("")
    
    # Загрузка расхождений
    try:
        with open(f"{results_dir}/zipf_divergence.json", 'r') as f:
            divergence = json.load(f)
        
        report.append("3. СООТВЕТСТВИЕ ЗАКОНУ ЦИПФА")
        report.append("-" * 80)
        report.append(f"RMSE (log-шкала): {divergence['zipf']['rmse']:.4f}")
        report.append(f"Correlation: {divergence['zipf']['correlation']:.4f}")
        report.append("")
        
        report.append("4. ЗАКОН МАНДЕЛЬБРОТА")
        report.append("-" * 80)
        report.append(f"Оптимальные параметры:")
        report.append(f"  s = {divergence['mandelbrot']['s']:.4f}")
        report.append(f"  ρ = {divergence['mandelbrot']['rho']:.4f}")
        report.append(f"RMSE (log-шкала): {divergence['mandelbrot']['rmse']:.4f}")
        report.append(f"Correlation: {divergence['mandelbrot']['correlation']:.4f}")
        report.append("")
        
        # Сравнение
        improvement = (1 - divergence['mandelbrot']['rmse'] / divergence['zipf']['rmse']) * 100
        report.append(f"Улучшение RMSE: {improvement:.1f}%")
        report.append("")
        
    except FileNotFoundError:
        report.append("Данные о расхождении не найдены")
        report.append("")
    
    # Загрузка head-tail анализа
    try:
        with open(f"{results_dir}/head_tail_analysis.json", 'r') as f:
            head_tail = json.load(f)
        
        report.append("5. РАСПРЕДЕЛЕНИЕ ГОЛОВА-ТЕЛО-ХВОСТ")
        report.append("-" * 80)
        
        for section_name, section in [('Голова (1%)', 'head'), 
                                     ('Тело (98%)', 'body'), 
                                     ('Хвост (1%)', 'tail')]:
            data = head_tail[section]
            report.append(f"{section_name}:")
            report.append(f"  Размер: {data['size']:,} терминов")
            report.append(f"  Покрытие корпуса: {data['coverage']:.2f}%")
            report.append(f"  Средняя частота: {data['mean_freq']:.2f}")
            report.append("")
        
    except FileNotFoundError:
        report.append("Head-tail анализ не найден")
        report.append("")
    
    # Топ термины
    try:
        with open(f"{results_dir}/ranked_terms.json", 'r') as f:
            ranked_terms = json.load(f)
        
        report.append("6. ТОП-20 САМЫХ ЧАСТЫХ ТЕРМИНОВ")
        report.append("-" * 80)
        
        for i, term_data in enumerate(ranked_terms[:20], 1):
            report.append(f"{i:2d}. {term_data['term']:30s} {term_data['frequency']:8,}")
        
        report.append("")
        
    except FileNotFoundError:
        report.append("Список терминов не найден")
        report.append("")
    
    report.append("=" * 80)
    
    # Вывод отчета
    text = "\n".join(report)
    print(text)
    
    # Сохранение отчета
    output_file = f"{results_dir}/report.txt"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(text)
    
    logger.info(f"Отчет сохранен: {output_file}")


def main():
    if len(sys.argv) < 2:
        print("Использование: python3 generate_report.py <results_dir>")
        sys.exit(1)
    
    results_dir = sys.argv[1]
    generate_text_report(results_dir)


if __name__ == "__main__":
    main()
