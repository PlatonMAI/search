# Makefile для лабораторной работы №5

PYTHON = python3
INDEX_DIR = index_with_lemma
OUTPUT_DIR = zipf_results
PLOTS_DIR = $(OUTPUT_DIR)/plots

.PHONY: all install analyze plot report clean help

# Установка зависимостей
install:
	@echo "Установка зависимостей..."
	$(PYTHON) -m pip install -r requirements.txt
	@echo "✓ Зависимости установлены"

# Полный анализ
all: analyze plot report
	@echo "✓ Анализ завершен"

# Анализ распределения
analyze:
	@echo "Анализ распределения терминов..."
	$(PYTHON) run_analysis.py $(INDEX_DIR) $(OUTPUT_DIR)

# Построение графиков
plot:
	@echo "Построение графиков..."
	$(PYTHON) run_plots.py $(INDEX_DIR) $(PLOTS_DIR)

# Генерация отчета
report:
	@echo "Генерация отчета..."
	$(PYTHON) generate_report.py $(OUTPUT_DIR)

# Просмотр результатов
show_stats:
	@if [ -f $(OUTPUT_DIR)/statistics.json ]; then \
		cat $(OUTPUT_DIR)/statistics.json | $(PYTHON) -m json.tool; \
	else \
		echo "Статистика не найдена. Запустите: make analyze"; \
	fi

show_divergence:
	@if [ -f $(OUTPUT_DIR)/zipf_divergence.json ]; then \
		cat $(OUTPUT_DIR)/zipf_divergence.json | $(PYTHON) -m json.tool; \
	else \
		echo "Данные о расхождении не найдены. Запустите: make analyze"; \
	fi

# Просмотр топ терминов
top_terms:
	@if [ -f $(OUTPUT_DIR)/ranked_terms.json ]; then \
		$(PYTHON) -c "import json; data=json.load(open('$(OUTPUT_DIR)/ranked_terms.json')); \
		print('Топ-20 терминов:'); \
		[print(f\"{i+1:2d}. {t['term']:20s} {t['frequency']:8d}\") for i,t in enumerate(data[:20])]"; \
	else \
		echo "Данные не найдены. Запустите: make analyze"; \
	fi

# Быстрый тест
test:
	@echo "=== Быстрый тест анализа ==="
	@if [ ! -d $(INDEX_DIR) ]; then \
		echo "Ошибка: Индекс не найден в $(INDEX_DIR)"; \
		echo "Сначала выполните лабораторную работу №4"; \
		exit 1; \
	fi
	@echo "1. Анализ распределения..."
	$(PYTHON) run_analysis.py $(INDEX_DIR) test_output
	@echo ""
	@echo "2. Построение основного графика..."
	$(PYTHON) run_plots.py $(INDEX_DIR) test_output/plots --main-only
	@echo ""
	@echo "✓ Тест успешен"
	@echo "Результаты в: test_output/"

# Очистка
clean:
	rm -rf test_output
	rm -f *.log
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

clean_results:
	rm -rf $(OUTPUT_DIR)

clean_all: clean clean_results

# Справка
help:
	@echo "Доступные команды:"
	@echo ""
	@echo "  make install        - Установка зависимостей"
	@echo "  make all            - Полный анализ (analyze + plot + report)"
	@echo "  make analyze        - Анализ распределения"
	@echo "  make plot           - Построение графиков"
	@echo "  make report         - Генерация отчета"
	@echo "  make show_stats     - Просмотр статистики"
	@echo "  make show_divergence - Просмотр расхождений"
	@echo "  make top_terms      - Топ-20 терминов"
	@echo "  make test           - Быстрый тест"
	@echo "  make clean          - Очистка временных файлов"
	@echo "  make clean_all      - Полная очистка"
	@echo "  make help           - Эта справка"
