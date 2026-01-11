#!/bin/bash
# complete_lab1.sh

set -e

echo "=========================================="
echo "ЛАБОРАТОРНАЯ РАБОТА №1"
echo "Добыча корпуса документов"
echo "=========================================="
echo ""

# Параметры
CATEGORY=${1:-"Программирование"}
NUM_DOCS=${2:-5000}
DEPTH=${3:-1}

echo "Параметры:"
echo "  Категория: $CATEGORY"
echo "  Документов: $NUM_DOCS"
echo "  Глубина: $DEPTH"
echo ""

read -p "Продолжить? (y/n): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    exit 1
fi

echo ""
echo ">>> ШАГ 1: Компиляция программы обработки"
make clean
make corpus_processor
echo "✓ Компиляция завершена"
echo ""

echo ">>> ШАГ 2: Скачивание корпуса"
echo "Это может занять некоторое время..."
python3 download_corpus.py "$CATEGORY" $NUM_DOCS $DEPTH
echo "✓ Скачивание завершено"
echo ""

echo ">>> ШАГ 3: Обработка корпуса"
./corpus_processor raw_data processed_data
echo "✓ Обработка завершена"
echo ""

echo ">>> ШАГ 4: Анализ существующих поисковиков"
python3 test_existing_search.py
echo "✓ Анализ завершен"
echo ""

echo ">>> ШАГ 5: Генерация отчета"
python3 generate_report.py
echo "✓ Отчет сгенерирован"
echo ""

echo "=========================================="
echo "ЛАБОРАТОРНАЯ РАБОТА ВЫПОЛНЕНА"
echo "=========================================="
echo ""
echo "Результаты:"
cat lab1_summary.txt
echo ""
echo "Для компиляции LaTeX отчета:"
echo "  cd latex_report"
echo "  make pdf"
