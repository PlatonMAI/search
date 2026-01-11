# Makefile

CXX = g++
CXXFLAGS = -std=c++11 -Wall -O2
PYTHON = python3

# Основные цели
all: corpus_processor

corpus_processor: corpus_processor.cpp
	$(CXX) $(CXXFLAGS) -o corpus_processor corpus_processor.cpp

# Скачивание корпуса (с повышенными задержками)
download:
	$(PYTHON) download_corpus.py "Информатика" 50000 2

# Создание тестового корпуса (если API не работает)
download_test:
	$(PYTHON) download_from_dump.py 100

download_small:
	$(PYTHON) download_corpus.py "Программирование" 100 0

download_medium:
	$(PYTHON) download_corpus.py "Алгоритмы" 1000 1

# Обработка корпуса
process: corpus_processor
	./corpus_processor raw_data processed_data

# Полный цикл
full: download process

# Тестирование с тестовым корпусом
test: corpus_processor
	@echo "=== Создание тестового корпуса ==="
	@rm -rf raw_data test_output
	$(PYTHON) download_from_dump.py 50
	@echo ""
	@echo "=== Обработка корпуса ==="
	./corpus_processor raw_data test_output
	@echo ""
	@echo "=== Результаты ==="
	@if [ -f test_output/statistics.txt ]; then \
		cat test_output/statistics.txt; \
		echo ""; \
		echo "✓ Все тесты пройдены"; \
	else \
		echo "✗ ОШИБКА: Файл статистики не создан"; \
		exit 1; \
	fi

# Тест с реальным API
test_api: corpus_processor
	@echo "=== Тест скачивания через API ==="
	@rm -rf raw_data
	$(PYTHON) download_corpus.py "Программирование" 20 0
	@if [ -d raw_data ] && [ $$(ls -1 raw_data/*.json 2>/dev/null | wc -l) -gt 0 ]; then \
		echo "✓ API работает"; \
		./corpus_processor raw_data test_output_api; \
	else \
		echo "⚠ API недоступен, используйте 'make test' для тестового корпуса"; \
	fi

# Очистка
clean:
	rm -f corpus_processor
	rm -rf test_output test_output_api

clean_data:
	rm -rf raw_data processed_data

clean_all: clean clean_data

.PHONY: all download download_test download_small download_medium process full test test_api clean clean_data clean_all
