#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
from collections import Counter
import matplotlib.pyplot as plt

def load_tokens(directory):
    """Загрузить все токены из директории"""
    tokens = []
    
    if not os.path.exists(directory):
        print(f"Директория {directory} не найдена")
        return tokens
    
    files = [f for f in os.listdir(directory) if f.endswith('.txt') and f != 'tokenization_stats.txt']
    
    for filename in files:
        filepath = os.path.join(directory, filename)
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                file_tokens = [line.strip() for line in f if line.strip()]
                tokens.extend(file_tokens)
        except Exception as e:
            print(f"Ошибка чтения {filepath}: {e}")
    
    return tokens


def analyze_tokens(tokens):
    """Анализ токенов"""
    print("=" * 80)
    print("АНАЛИЗ ТОКЕНОВ")
    print("=" * 80)
    print()
    
    # Основная статистика
    total_tokens = len(tokens)
    unique_tokens = len(set(tokens))
    avg_length = sum(len(t) for t in tokens) / total_tokens if total_tokens > 0 else 0
    
    print(f"Всего токенов: {total_tokens:,}")
    print(f"Уникальных токенов: {unique_tokens:,}")
    print(f"Средняя длина токена: {avg_length:.2f} символов")
    print()
    
    # Частотный анализ
    frequency = Counter(tokens)
    
    print("Топ-30 самых частых токенов:")
    print("-" * 80)
    for i, (token, count) in enumerate(frequency.most_common(30), 1):
        percentage = (count / total_tokens) * 100
        print(f"{i:2d}. {token:30s} {count:8d} ({percentage:5.2f}%)")
    print()
    
    # Распределение длин токенов
    length_dist = Counter(len(t) for t in tokens)
    print("Распределение по длине токенов:")
    print("-" * 80)
    for length in sorted(length_dist.keys()):
        count = length_dist[length]
        percentage = (count / total_tokens) * 100
        bar = '#' * int(percentage)
        print(f"{length:2d} символов: {count:8d} ({percentage:5.2f}%) {bar}")
    print()
    
    # Токены содержащие цифры
    tokens_with_digits = [t for t in tokens if any(c.isdigit() for c in t)]
    print(f"Токенов с цифрами: {len(tokens_with_digits)} ({len(tokens_with_digits)/total_tokens*100:.2f}%)")
    if tokens_with_digits:
        print("Примеры:", ', '.join(tokens_with_digits[:10]))
    print()
    
    # Очень длинные токены
    long_tokens = [t for t in tokens if len(t) > 20]
    print(f"Токенов длиннее 20 символов: {len(long_tokens)}")
    if long_tokens:
        print("Примеры:")
        for token in long_tokens[:10]:
            print(f"  - {token} ({len(token)} симв.)")
    print()
    
    # Короткие токены
    short_tokens = [t for t in tokens if len(t) <= 2]
    print(f"Токенов 1-2 символа: {len(short_tokens)}")
    if short_tokens:
        unique_short = list(set(short_tokens))[:20]
        print("Примеры:", ', '.join(unique_short))
    print()
    
    return frequency, length_dist


def find_problematic_tokens(tokens):
    """Найти проблемные токены"""
    print("=" * 80)
    print("АНАЛИЗ ПРОБЛЕМНЫХ ТОКЕНОВ")
    print("=" * 80)
    print()
    
    problems = {
        'С цифрами': [],
        'Очень длинные': [],
        'Смешанный язык': [],
        'Спецсимволы': []
    }
    
    for token in set(tokens):
        # Токены с цифрами
        if any(c.isdigit() for c in token):
            problems['С цифрами'].append(token)
        
        # Очень длинные
        if len(token) > 25:
            problems['Очень длинные'].append(token)
        
        # Смешанный язык (латиница + кириллица)
        has_cyrillic = any('\u0400' <= c <= '\u04FF' for c in token)
        has_latin = any('a' <= c.lower() <= 'z' for c in token)
        if has_cyrillic and has_latin:
            problems['Смешанный язык'].append(token)
        
        # Спецсимволы
        if any(not c.isalnum() and not '\u0400' <= c <= '\u04FF' for c in token):
            problems['Спецсимволы'].append(token)
    
    for category, tokens_list in problems.items():
        if tokens_list:
            print(f"\n{category} ({len(tokens_list)} токенов):")
            for token in tokens_list[:10]:
                print(f"  - {token}")
    
    print()
    
    # Рекомендации
    print("=" * 80)
    print("РЕКОМЕНДАЦИИ ПО УЛУЧШЕНИЮ")
    print("=" * 80)
    print()
    
    if problems['С цифрами']:
        print("✓ Токены с цифрами:")
        print("  Решение: добавить фильтрацию альфанумериков или разделять буквы и цифры")
        print()
    
    if problems['Очень длинные']:
        print("✓ Очень длинные токены:")
        print("  Решение: установить максимальную длину токена (например, 30 символов)")
        print()
    
    if problems['Смешанный язык']:
        print("✓ Смешанный язык:")
        print("  Решение: разделять токены по языку или оставлять только один язык")
        print()
    
    if problems['Спецсимволы']:
        print("✓ Токены со спецсимволами:")
        print("  Решение: улучшить удаление пунктуации и спецсимволов")
        print()


def generate_plots(frequency, length_dist, output_dir='plots'):
    """Генерация графиков"""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    # График частоты топ-30 токенов
    plt.figure(figsize=(12, 6))
    top_tokens = frequency.most_common(30)
    tokens_text = [t[0] for t in top_tokens]
    tokens_count = [t[1] for t in top_tokens]
    
    plt.barh(range(len(tokens_text)), tokens_count)
    plt.yticks(range(len(tokens_text)), tokens_text)
    plt.xlabel('Частота')
    plt.title('Топ-30 самых частых токенов')
    plt.tight_layout()
    plt.savefig(f'{output_dir}/top_tokens.png', dpi=150, bbox_inches='tight')
    plt.close()
    print(f"✓ График сохранен: {output_dir}/top_tokens.png")
    
    # График распределения длин
    plt.figure(figsize=(10, 6))
    lengths = sorted(length_dist.keys())
    counts = [length_dist[l] for l in lengths]
    
    plt.bar(lengths, counts)
    plt.xlabel('Длина токена (символов)')
    plt.ylabel('Количество токенов')
    plt.title('Распределение токенов по длине')
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(f'{output_dir}/length_distribution.png', dpi=150, bbox_inches='tight')
    plt.close()
    print(f"✓ График сохранен: {output_dir}/length_distribution.png")


def main():
    if len(sys.argv) < 2:
        print("Использование: python3 analyze_tokens.py <tokenized_dir>")
        print("Пример: python3 analyze_tokens.py tokenized_data")
        sys.exit(1)
    
    directory = sys.argv[1]
    
    print("Загрузка токенов...")
    tokens = load_tokens(directory)
    
    if not tokens:
        print("Токены не найдены!")
        sys.exit(1)
    
    print(f"Загружено {len(tokens)} токенов\n")
    
    # Анализ
    frequency, length_dist = analyze_tokens(tokens)
    find_problematic_tokens(tokens)
    
    # Графики
    try:
        generate_plots(frequency, length_dist)
        print("\n✓ Графики сгенерированы в директории plots/")
    except ImportError:
        print("\n⚠ matplotlib не установлен, графики не созданы")
        print("  Установите: pip3 install matplotlib")


if __name__ == "__main__":
    main()
