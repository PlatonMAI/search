#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import json
import pickle
import logging
from typing import Dict, List, Tuple
from collections import Counter
import numpy as np
from pathlib import Path

logger = logging.getLogger(__name__)


class ZipfAnalyzer:
    """Анализатор распределения терминов по закону Ципфа"""
    
    def __init__(self, index_dir: str):
        """
        Инициализация анализатора
        
        Args:
            index_dir: Директория с инвертированным индексом
        """
        self.index_dir = index_dir
        self.term_frequencies = {}
        self.total_terms = 0
        self.vocabulary_size = 0
        
        # Загружаем индекс
        self._load_index()
    
    def _load_index(self):
        """Загрузка индекса и подсчет частот"""
        logger.info(f"Загрузка индекса из {self.index_dir}")
        
        # Загружаем основной индекс
        index_file = os.path.join(self.index_dir, 'index.pkl')
        
        with open(index_file, 'rb') as f:
            index = pickle.load(f)
        
        # Подсчитываем частоты терминов
        logger.info("Подсчет частот терминов...")
        
        for term, postings in index.items():
            # Частота = сумма вхождений по всем документам
            freq = sum(len(positions) for positions in postings.values())
            self.term_frequencies[term] = freq
            self.total_terms += freq
        
        self.vocabulary_size = len(self.term_frequencies)
        
        logger.info(f"Словарь: {self.vocabulary_size:,} уникальных терминов")
        logger.info(f"Всего вхождений: {self.total_terms:,}")
    
    def get_ranked_terms(self) -> List[Tuple[str, int, int]]:
        """
        Получение терминов, отсортированных по частоте
        
        Returns:
            Список кортежей (term, rank, frequency)
        """
        # Сортируем по убыванию частоты
        sorted_terms = sorted(
            self.term_frequencies.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        # Добавляем ранги
        ranked_terms = [
            (term, rank + 1, freq)
            for rank, (term, freq) in enumerate(sorted_terms)
        ]
        
        return ranked_terms
    
    def calculate_zipf_law(self, ranks: np.ndarray, C: float = None) -> np.ndarray:
        """
        Вычисление теоретических частот по закону Ципфа
        
        Закон Ципфа: f(r) = C / r
        
        Args:
            ranks: Массив рангов
            C: Константа (если None, вычисляется автоматически)
        
        Returns:
            Массив теоретических частот
        """
        if C is None:
            # C = частота самого частого термина
            ranked_terms = self.get_ranked_terms()
            C = ranked_terms[0][2]
        
        # f(r) = C / r
        frequencies = C / ranks
        
        return frequencies
    
    def calculate_mandelbrot_law(self, ranks: np.ndarray, 
                                 s: float = 1.0, 
                                 rho: float = 2.7) -> np.ndarray:
        """
        Вычисление теоретических частот по закону Мандельброта
        
        Закон Мандельброта: f(r) = C / (r + rho)^s
        
        Args:
            ranks: Массив рангов
            s: Параметр наклона
            rho: Параметр смещения
        
        Returns:
            Массив теоретических частот
        """
        ranked_terms = self.get_ranked_terms()
        C = ranked_terms[0][2] * (1 + rho) ** s
        
        # f(r) = C / (r + rho)^s
        frequencies = C / np.power(ranks + rho, s)
        
        return frequencies
    
    def fit_mandelbrot_parameters(self) -> Tuple[float, float]:
        """
        Подбор оптимальных параметров для закона Мандельброта
        
        Returns:
            Кортеж (s, rho)
        """
        from scipy.optimize import minimize
        
        ranked_terms = self.get_ranked_terms()
        ranks = np.array([r for _, r, _ in ranked_terms])
        actual_freqs = np.array([f for _, _, f in ranked_terms])
        
        # Функция ошибки (MSE в логарифмической шкале)
        def error_function(params):
            s, rho = params
            if s <= 0 or rho < 0:
                return 1e10
            
            predicted = self.calculate_mandelbrot_law(ranks, s, rho)
            
            # MSE в логарифмической шкале
            log_actual = np.log10(actual_freqs + 1)
            log_predicted = np.log10(predicted + 1)
            
            mse = np.mean((log_actual - log_predicted) ** 2)
            return mse
        
        # Начальные значения
        initial_params = [1.0, 2.7]
        
        # Оптимизация
        logger.info("Подбор параметров закона Мандельброта...")
        result = minimize(
            error_function,
            initial_params,
            method='Nelder-Mead',
            options={'maxiter': 1000}
        )
        
        s_opt, rho_opt = result.x
        
        logger.info(f"Оптимальные параметры: s={s_opt:.4f}, rho={rho_opt:.4f}")
        
        return s_opt, rho_opt
    
    def calculate_statistics(self) -> Dict:
        """
        Вычисление статистических характеристик
        
        Returns:
            Словарь со статистикой
        """
        ranked_terms = self.get_ranked_terms()
        frequencies = [f for _, _, f in ranked_terms]
        
        stats = {
            'vocabulary_size': self.vocabulary_size,
            'total_terms': self.total_terms,
            'max_frequency': max(frequencies),
            'min_frequency': min(frequencies),
            'mean_frequency': np.mean(frequencies),
            'median_frequency': np.median(frequencies),
            'std_frequency': np.std(frequencies)
        }
        
        # Распределение по частотам
        freq_counter = Counter(frequencies)
        stats['hapax_legomena'] = freq_counter[1]  # Слова, встречающиеся 1 раз
        stats['hapax_percentage'] = (stats['hapax_legomena'] / self.vocabulary_size) * 100
        
        # Покрытие корпуса топ-N терминами
        cumsum_freq = np.cumsum(frequencies)
        
        for n in [10, 100, 1000, 10000]:
            if n <= len(frequencies):
                coverage = (cumsum_freq[n-1] / self.total_terms) * 100
                stats[f'coverage_top_{n}'] = coverage
        
        return stats
    
    def calculate_zipf_divergence(self) -> Dict:
        """
        Вычисление расхождения с законом Ципфа
        
        Returns:
            Словарь с метриками расхождения
        """
        ranked_terms = self.get_ranked_terms()
        ranks = np.array([r for _, r, _ in ranked_terms])
        actual_freqs = np.array([f for _, _, f in ranked_terms])
        
        # Теоретические частоты по Ципфу
        zipf_freqs = self.calculate_zipf_law(ranks)
        
        # MSE в логарифмической шкале
        log_actual = np.log10(actual_freqs + 1)
        log_zipf = np.log10(zipf_freqs + 1)
        
        mse = np.mean((log_actual - log_zipf) ** 2)
        rmse = np.sqrt(mse)
        
        # Correlation coefficient
        correlation = np.corrcoef(log_actual, log_zipf)[0, 1]
        
        # Подбор Мандельброта
        s_opt, rho_opt = self.fit_mandelbrot_parameters()
        mandelbrot_freqs = self.calculate_mandelbrot_law(ranks, s_opt, rho_opt)
        
        log_mandelbrot = np.log10(mandelbrot_freqs + 1)
        mse_mandelbrot = np.mean((log_actual - log_mandelbrot) ** 2)
        rmse_mandelbrot = np.sqrt(mse_mandelbrot)
        correlation_mandelbrot = np.corrcoef(log_actual, log_mandelbrot)[0, 1]
        
        return {
            'zipf': {
                'mse': mse,
                'rmse': rmse,
                'correlation': correlation
            },
            'mandelbrot': {
                's': s_opt,
                'rho': rho_opt,
                'mse': mse_mandelbrot,
                'rmse': rmse_mandelbrot,
                'correlation': correlation_mandelbrot
            }
        }
    
    def analyze_head_tail_distribution(self) -> Dict:
        """
        Анализ распределения "головы" и "хвоста"
        
        Returns:
            Словарь с анализом
        """
        ranked_terms = self.get_ranked_terms()
        frequencies = [f for _, _, f in ranked_terms]
        
        # Разделение на голову, тело и хвост
        n = len(frequencies)
        
        head_threshold = int(n * 0.01)  # Топ 1%
        tail_threshold = int(n * 0.99)   # Последние 1%
        
        head_freqs = frequencies[:head_threshold]
        body_freqs = frequencies[head_threshold:tail_threshold]
        tail_freqs = frequencies[tail_threshold:]
        
        analysis = {
            'head': {
                'size': len(head_freqs),
                'percentage': 1.0,
                'total_frequency': sum(head_freqs),
                'coverage': (sum(head_freqs) / self.total_terms) * 100,
                'mean_freq': np.mean(head_freqs)
            },
            'body': {
                'size': len(body_freqs),
                'percentage': 98.0,
                'total_frequency': sum(body_freqs),
                'coverage': (sum(body_freqs) / self.total_terms) * 100,
                'mean_freq': np.mean(body_freqs)
            },
            'tail': {
                'size': len(tail_freqs),
                'percentage': 1.0,
                'total_frequency': sum(tail_freqs),
                'coverage': (sum(tail_freqs) / self.total_terms) * 100,
                'mean_freq': np.mean(tail_freqs)
            }
        }
        
        return analysis
    
    def save_results(self, output_dir: str):
        """
        Сохранение результатов анализа
        
        Args:
            output_dir: Директория для сохранения
        """
        os.makedirs(output_dir, exist_ok=True)
        
        # Ранжированные термины
        ranked_terms = self.get_ranked_terms()
        
        with open(f"{output_dir}/ranked_terms.json", 'w', encoding='utf-8') as f:
            data = [
                {'term': term, 'rank': rank, 'frequency': freq}
                for term, rank, freq in ranked_terms
            ]
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        # Статистика
        stats = self.calculate_statistics()
        
        with open(f"{output_dir}/statistics.json", 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=2)
        
        # Расхождение с Ципфом
        divergence = self.calculate_zipf_divergence()
        
        with open(f"{output_dir}/zipf_divergence.json", 'w', encoding='utf-8') as f:
            json.dump(divergence, f, indent=2)
        
        # Анализ head/tail
        head_tail = self.analyze_head_tail_distribution()
        
        with open(f"{output_dir}/head_tail_analysis.json", 'w', encoding='utf-8') as f:
            json.dump(head_tail, f, indent=2)
        
        logger.info(f"Результаты сохранены в {output_dir}")
    
    def print_summary(self):
        """Вывод краткой сводки"""
        stats = self.calculate_statistics()
        divergence = self.calculate_zipf_divergence()
        
        print("\n" + "=" * 80)
        print("АНАЛИЗ ЗАКОНА ЦИПФА")
        print("=" * 80)
        
        print(f"\nОбщая статистика:")
        print(f"  Размер словаря: {stats['vocabulary_size']:,}")
        print(f"  Всего терминов: {stats['total_terms']:,}")
        print(f"  Средняя частота: {stats['mean_frequency']:.2f}")
        print(f"  Hapax legomena: {stats['hapax_legomena']:,} ({stats['hapax_percentage']:.1f}%)")
        
        print(f"\nПокрытие корпуса:")
        for n in [10, 100, 1000, 10000]:
            key = f'coverage_top_{n}'
            if key in stats:
                print(f"  Топ-{n:,}: {stats[key]:.2f}%")
        
        print(f"\nРасхождение с законом Ципфа:")
        print(f"  RMSE: {divergence['zipf']['rmse']:.4f}")
        print(f"  Correlation: {divergence['zipf']['correlation']:.4f}")
        
        print(f"\nЗакон Мандельброта:")
        print(f"  s = {divergence['mandelbrot']['s']:.4f}")
        print(f"  rho = {divergence['mandelbrot']['rho']:.4f}")
        print(f"  RMSE: {divergence['mandelbrot']['rmse']:.4f}")
        print(f"  Correlation: {divergence['mandelbrot']['correlation']:.4f}")
        
        print("\n" + "=" * 80)
