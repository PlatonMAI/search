# Makefile для лабораторной работы №4

PYTHON = python3
TOKENS_DIR = tokenized_data
INDEX_DIR = index
INDEX_LEMMA_DIR = index_with_lemma
INDEX_NO_LEMMA_DIR = index_without_lemma
TEST_QUERIES = test_queries.json

.PHONY: all install index index_both search evaluate test clean help

# Установка зависимостей
install:
	@echo "Установка зависимостей..."
	$(PYTHON) -m pip install -r requirements.txt
	@echo "✓ Зависимости установлены"

# Построение индекса с лемматизацией
index:
	@echo "Построение индекса с лемматизацией..."
	$(PYTHON) run_indexing.py $(TOKENS_DIR) $(INDEX_LEMMA_DIR)

# Построение индекса без лемматизации
index_no_lemma:
	@echo "Построение индекса без лемматизации..."
	$(PYTHON) run_indexing.py $(TOKENS_DIR) $(INDEX_NO_LEMMA_DIR) --no-lemmatization

# Построение обоих индексов для сравнения
index_both: index index_no_lemma
	@echo "✓ Оба индекса построены"

# Интерактивный поиск
search:
	@if [ ! -d $(INDEX_LEMMA_DIR) ]; then \
		echo "Индекс не найден. Запустите: make index"; \
		exit 1; \
	fi
	$(PYTHON) run_search.py $(INDEX_LEMMA_DIR)

# Поиск без лемматизации
search_no_lemma:
	@if [ ! -d $(INDEX_NO_LEMMA_DIR) ]; then \
		echo "Индекс не найден. Запустите: make index_no_lemma"; \
		exit 1; \
	fi
	$(PYTHON) run_search.py $(INDEX_NO_LEMMA_DIR)

# Генерация тестовых запросов
generate_queries:
	@echo "Генерация тестовых запросов..."
	$(PYTHON) create_test_queries.py $(INDEX_LEMMA_DIR) $(TEST_QUERIES)

# Оценка качества
evaluate: index_both generate_queries
	@echo "Оценка качества поиска..."
	$(PYTHON) run_evaluation.py $(INDEX_LEMMA_DIR) $(INDEX_NO_LEMMA_DIR) $(TEST_QUERIES)

# Быстрый тест на небольшой выборке
test_quick:
	@echo "=== Быстрый тест системы ==="
	@echo "1. Тест индексации (10 документов)..."
	@mkdir -p test_tokens test_index
	@head -10 $(TOKENS_DIR)/*.txt > test_tokens/
	$(PYTHON) run_indexing.py test_tokens test_index
	@echo ""
	@echo "2. Тест поиска..."
	@echo "машинное обучение" | $(PYTHON) run_search.py test_index --query "машинное обучение"
	@echo ""
	@echo "✓ Быстрый тест пройден"

# Статистика индекса
stats:
	@if [ -d $(INDEX_LEMMA_DIR) ]; then \
		echo "Статистика индекса с лемматизацией:"; \
		cat $(INDEX_LEMMA_DIR)/stats.json; \
	fi
	@echo ""
	@if [ -d $(INDEX_NO_LEMMA_DIR) ]; then \
		echo "Статистика индекса без лемматизации:"; \
		cat $(INDEX_NO_LEMMA_DIR)/stats.json; \
	fi

# Примеры поисковых запросов
examples:
	@echo "=== Примеры поисковых запросов ==="
	@echo ""
	@echo "1. Простой запрос:"
	$(PYTHON) run_search.py $(INDEX_LEMMA_DIR) --query "машинное обучение" --top-k 5
	@echo ""
	@echo "2. Запрос с разными словоформами:"
	$(PYTHON) run_search.py $(INDEX_LEMMA_DIR) --query "алгоритмы сортировки данных" --top-k 5
	@echo ""
	@echo "3. Технический термин:"
	$(PYTHON) run_search.py $(INDEX_LEMMA_DIR) --query "нейронные сети глубокое обучение" --top-k 5

# Сравнение для конкретного запроса
compare:
	@if [ -z "$(QUERY)" ]; then \
		echo "Использование: make compare QUERY='ваш запрос'"; \
		exit 1; \
	fi
	@echo "Сравнение для запроса: $(QUERY)"
	@echo ""
	@echo "С лемматизацией:"
	@$(PYTHON) run_search.py $(INDEX_LEMMA_DIR) --query "$(QUERY)" --top-k 5
	@echo ""
	@echo "Без лемматизации:"
	@$(PYTHON) run_search.py $(INDEX_NO_LEMMA_DIR) --query "$(QUERY)" --top-k 5 --no-lemmatization

# Очистка
clean:
	rm -rf test_tokens test_index
	rm -f *.log
	rm -f lemma_cache.pkl
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

clean_index:
	rm -rf $(INDEX_LEMMA_DIR) $(INDEX_NO_LEMMA_DIR)

clean_all: clean clean_index
	rm -f $(TEST_QUERIES)

# Справка
help:
	@echo "Доступные команды:"
	@echo ""
	@echo "  make install          - Установка зависимостей"
	@echo "  make index            - Построение индекса с лемматизацией"
	@echo "  make index_no_lemma   - Построение индекса без лемматизации"
	@echo "  make index_both       - Построение обоих индексов"
	@echo "  make search           - Интерактивный поиск"
	@echo "  make generate_queries - Генерация тестовых запросов"
	@echo "  make evaluate         - Оценка качества"
	@echo "  make test_quick       - Быстрый тест"
	@echo "  make stats            - Статистика индексов"
	@echo "  make examples         - Примеры запросов"
	@echo "  make compare QUERY='...' - Сравнение для запроса"
	@echo "  make clean            - Очистка временных файлов"
	@echo "  make clean_all        - Полная очистка"
	@echo "  make help             - Эта справка"
	@echo ""
	@echo "Примеры:"
	@echo "  make index_both"
	@echo "  make search"
	@echo "  make compare QUERY='машинное обучение'"
	@echo "  make evaluate"
