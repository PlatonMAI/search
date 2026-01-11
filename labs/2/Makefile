CXX = g++
CXXFLAGS = -std=c++11 -Wall -O2
PYTHON = python3

# Цели сборки
all: tokenizer tokenize_query

tokenizer: tokenizer.cpp
	$(CXX) $(CXXFLAGS) -o tokenizer tokenizer.cpp

tokenize_query: tokenize_query.cpp
	$(CXX) $(CXXFLAGS) -o tokenize_query tokenize_query.cpp

# Токенизация корпуса
tokenize: tokenizer
	./tokenizer processed_data tokenized_data

# Тестирование
test: test_tokenizer test_query test_performance

test_tokenizer: tokenizer
	@echo "=== Тест 1: Токенизация тестового текста ==="
	@mkdir -p test_input test_output
	@echo "Это тестовый текст. Он содержит слова, числа 123, и пунктуацию!" > test_input/test1.txt
	@echo "Машинное обучение - это подобласть искусственного интеллекта." > test_input/test2.txt
	@echo "C++ и Python - популярные языки программирования." > test_input/test3.txt
	./tokenizer test_input test_output
	@echo ""
	@echo "Результат первого файла:"
	@head -20 test_output/test1.txt
	@echo ""

test_query: tokenize_query
	@echo "=== Тест 2: Токенизация запроса ==="
	@echo "машинное обучение и нейронные сети" | ./tokenize_query
	@echo "алгоритмы сортировки данных" | ./tokenize_query
	@echo "объектно-ориентированное программирование" | ./tokenize_query
	@echo ""

test_performance: tokenizer
	@echo "=== Тест 3: Производительность ==="
	@if [ -d processed_data ] && [ $$(ls processed_data/*.txt 2>/dev/null | wc -l) -gt 0 ]; then \
		echo "Токенизация корпуса..."; \
		time ./tokenizer processed_data tokenized_data; \
	else \
		echo "⚠ Корпус не найден. Запустите сначала лабораторную №1"; \
	fi

# Анализ результатов
analyze: tokenizer
	@if [ -f tokenized_data/tokenization_stats.txt ]; then \
		echo "=== Статистика токенизации ==="; \
		cat tokenized_data/tokenization_stats.txt; \
	else \
		echo "⚠ Статистика не найдена. Запустите: make tokenize"; \
	fi

# Очистка
clean:
	rm -f tokenizer tokenize_query
	rm -rf test_input test_output

clean_data:
	rm -rf tokenized_data

clean_all: clean clean_data

.PHONY: all tokenize test test_tokenizer test_query test_performance analyze clean clean_data clean_all
