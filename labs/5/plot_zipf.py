#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # Для работы без GUI
import numpy as np
import logging
from zipf_analyzer import ZipfAnalyzer

logger = logging.getLogger(__name__)

# Настройка шрифтов для кириллицы
plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False


class ZipfPlotter:
    """Построение графиков для закона Ципфа"""
    
    def __init__(self, analyzer: ZipfAnalyzer):
        """
        Инициализация
        
        Args:
            analyzer: Анализатор Ципфа
        """
        self.analyzer = analyzer
    
    def plot_zipf_distribution(self, output_file: str = 'zipf_distribution.png'):
        """
        Построение основного графика распределения
        
        Args:
            output_file: Файл для сохранения
        """
        logger.info("Построение графика распределения Ципфа...")
        
        # Получаем данные
        ranked_terms = self.analyzer.get_ranked_terms()
        ranks = np.array([r for _, r, _ in ranked_terms])
        actual_freqs = np.array([f for _, _, f in ranked_terms])
        
        # Теоретические распределения
        zipf_freqs = self.analyzer.calculate_zipf_law(ranks)
        
        s_opt, rho_opt = self.analyzer.fit_mandelbrot_parameters()
        mandelbrot_freqs = self.analyzer.calculate_mandelbrot_law(ranks, s_opt, rho_opt)
        
        # Построение графика
        plt.figure(figsize=(12, 8))
        
        # Фактическое распределение
        plt.loglog(ranks, actual_freqs, 'b.', alpha=0.5, markersize=3, 
                  label='Фактическое распределение')
        
        # Закон Ципфа
        plt.loglog(ranks, zipf_freqs, 'r-', linewidth=2, 
                  label='Закон Ципфа: f(r) = C/r')
        
        # Закон Мандельброта
        plt.loglog(ranks, mandelbrot_freqs, 'g--', linewidth=2,
                  label=f'Закон Мандельброта: s={s_opt:.3f}, ρ={rho_opt:.3f}')
        
        plt.xlabel('Ранг термина (log)', fontsize=12)
        plt.ylabel('Частота (log)', fontsize=12)
        plt.title('Распределение терминов по закону Ципфа', fontsize=14)
        plt.legend(fontsize=10)
        plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"График сохранен: {output_file}")
    
    def plot_divergence_analysis(self, output_file: str = 'divergence_analysis.png'):
        """
        График анализа расхождений
        
        Args:
            output_file: Файл для сохранения
        """
        logger.info("Построение графика анализа расхождений...")
        
        ranked_terms = self.analyzer.get_ranked_terms()
        ranks = np.array([r for _, r, _ in ranked_terms])
        actual_freqs = np.array([f for _, _, f in ranked_terms])
        
        # Теоретические распределения
        zipf_freqs = self.analyzer.calculate_zipf_law(ranks)
        s_opt, rho_opt = self.analyzer.fit_mandelbrot_parameters()
        mandelbrot_freqs = self.analyzer.calculate_mandelbrot_law(ranks, s_opt, rho_opt)
        
        # Относительные ошибки
        zipf_error = (actual_freqs - zipf_freqs) / actual_freqs * 100
        mandelbrot_error = (actual_freqs - mandelbrot_freqs) / actual_freqs * 100
        
        # Построение
        fig, axes = plt.subplots(2, 1, figsize=(12, 10))
        
        # График 1: Относительная ошибка
        axes[0].semilogx(ranks, zipf_error, 'r-', alpha=0.7, linewidth=1,
                        label='Ошибка Ципфа')
        axes[0].semilogx(ranks, mandelbrot_error, 'g-', alpha=0.7, linewidth=1,
                        label='Ошибка Мандельброта')
        axes[0].axhline(y=0, color='k', linestyle='--', alpha=0.3)
        axes[0].set_xlabel('Ранг термина (log)')
        axes[0].set_ylabel('Относительная ошибка (%)')
        axes[0].set_title('Относительная ошибка предсказания')
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)
        
        # График 2: Абсолютная ошибка в log-шкале
        log_actual = np.log10(actual_freqs + 1)
        log_zipf = np.log10(zipf_freqs + 1)
        log_mandelbrot = np.log10(mandelbrot_freqs + 1)
        
        axes[1].semilogx(ranks, np.abs(log_actual - log_zipf), 'r-', 
                        alpha=0.7, linewidth=1, label='|log(факт) - log(Ципф)|')
        axes[1].semilogx(ranks, np.abs(log_actual - log_mandelbrot), 'g-',
                        alpha=0.7, linewidth=1, label='|log(факт) - log(Манд)|')
        axes[1].set_xlabel('Ранг термина (log)')
        axes[1].set_ylabel('Абсолютная ошибка (log)')
        axes[1].set_title('Абсолютная ошибка в логарифмической шкале')
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"График сохранен: {output_file}")
    
    def plot_head_tail_distribution(self, output_file: str = 'head_tail.png'):
        """
        График распределения "голова-тело-хвост"
        
        Args:
            output_file: Файл для сохранения
        """
        logger.info("Построение графика head-tail распределения...")
        
        analysis = self.analyzer.analyze_head_tail_distribution()
        
        # Данные для графика
        sections = ['Голова\n(1%)', 'Тело\n(98%)', 'Хвост\n(1%)']
        coverages = [
            analysis['head']['coverage'],
            analysis['body']['coverage'],
            analysis['tail']['coverage']
        ]
        colors = ['#ff6b6b', '#4ecdc4', '#45b7d1']
        
        # Построение
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        
        # График 1: Покрытие корпуса
        bars = ax1.bar(sections, coverages, color=colors, alpha=0.7, edgecolor='black')
        ax1.set_ylabel('Покрытие корпуса (%)', fontsize=12)
        ax1.set_title('Покрытие корпуса разными частями словаря', fontsize=13)
        ax1.set_ylim(0, 100)
        
        # Добавляем значения на столбцы
        for bar, coverage in zip(bars, coverages):
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height,
                    f'{coverage:.1f}%',
                    ha='center', va='bottom', fontsize=11)
        
        # График 2: Размеры секций
        sizes = [
            analysis['head']['size'],
            analysis['body']['size'],
            analysis['tail']['size']
        ]
        
        ax2.pie(sizes, labels=sections, colors=colors, autopct='%1.1f%%',
               startangle=90, textprops={'fontsize': 11})
        ax2.set_title('Распределение терминов по секциям', fontsize=13)
        
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"График сохранен: {output_file}")
    
    def plot_coverage_curve(self, output_file: str = 'coverage_curve.png'):
        """
        График кумулятивного покрытия
        
        Args:
            output_file: Файл для сохранения
        """
        logger.info("Построение кривой покрытия...")
        
        ranked_terms = self.analyzer.get_ranked_terms()
        frequencies = [f for _, _, f in ranked_terms]
        
        # Кумулятивная сумма
        cumsum = np.cumsum(frequencies)
        coverage = (cumsum / self.analyzer.total_terms) * 100
        
        ranks = np.arange(1, len(frequencies) + 1)
        
        # Построение
        plt.figure(figsize=(12, 7))
        
        plt.semilogx(ranks, coverage, 'b-', linewidth=2)
        
        # Отмечаем важные точки
        for n, label in [(10, '10'), (100, '100'), (1000, '1K'), (10000, '10K')]:
            if n <= len(ranks):
                plt.axvline(x=n, color='r', linestyle='--', alpha=0.5)
                plt.text(n, coverage[n-1] + 2, f'{coverage[n-1]:.1f}%',
                        ha='center', fontsize=9)
        
        plt.xlabel('Количество терминов (log)', fontsize=12)
        plt.ylabel('Покрытие корпуса (%)', fontsize=12)
        plt.title('Кумулятивное покрытие корпуса', fontsize=14)
        plt.grid(True, alpha=0.3)
        plt.ylim(0, 105)
        
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"График сохранен: {output_file}")
    
    def plot_top_terms(self, top_n: int = 30, output_file: str = 'top_terms.png'):
        """
        График топ-N терминов
        
        Args:
            top_n: Количество терминов
            output_file: Файл для сохранения
        """
        logger.info(f"Построение графика топ-{top_n} терминов...")
        
        ranked_terms = self.analyzer.get_ranked_terms()[:top_n]
        
        terms = [term for term, _, _ in ranked_terms]
        frequencies = [freq for _, _, freq in ranked_terms]
        
        # Построение
        plt.figure(figsize=(12, 10))
        
        y_pos = np.arange(len(terms))
        plt.barh(y_pos, frequencies, color='steelblue', alpha=0.7)
        
        plt.yticks(y_pos, terms, fontsize=9)
        plt.xlabel('Частота', fontsize=12)
        plt.title(f'Топ-{top_n} самых частых терминов', fontsize=14)
        plt.gca().invert_yaxis()
        plt.grid(True, axis='x', alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"График сохранен: {output_file}")
    
    def generate_all_plots(self, output_dir: str = 'plots'):
        """
        Генерация всех графиков
        
        Args:
            output_dir: Директория для сохранения
        """
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        self.plot_zipf_distribution(f"{output_dir}/zipf_distribution.png")
        self.plot_divergence_analysis(f"{output_dir}/divergence_analysis.png")
        self.plot_head_tail_distribution(f"{output_dir}/head_tail.png")
        self.plot_coverage_curve(f"{output_dir}/coverage_curve.png")
        self.plot_top_terms(30, f"{output_dir}/top_terms.png")
        
        logger.info(f"Все графики сохранены в {output_dir}")
