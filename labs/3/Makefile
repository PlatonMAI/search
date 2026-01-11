# Makefile для лабораторной работы №3

PYTHON = python3
CRAWLER = run_crawler.py
CONFIG = config.yaml
TEST_CONFIG = config_test.yaml

.PHONY: all install run test clean help

# Установка зависимостей
install:
	@echo "Установка зависимостей..."
	$(PYTHON) -m pip install -r requirements.txt
	@echo "✓ Зависимости установлены"

# Проверка MongoDB
check_mongo:
	@echo "Проверка MongoDB..."
	@$(PYTHON) -c "from pymongo import MongoClient; \
		client = MongoClient('localhost', 27017, serverSelectionTimeoutMS=2000); \
		client.server_info(); \
		print('✓ MongoDB доступен')" || \
		(echo "✗ MongoDB недоступен. Запустите: brew services start mongodb-community" && exit 1)

# Запуск робота
run: check_mongo
	@echo "Запуск поискового робота..."
	$(PYTHON) $(CRAWLER) $(CONFIG)

# Запуск с тестовой конфигурацией
run_test: check_mongo
	@echo "Запуск с тестовой конфигурацией..."
	$(PYTHON) $(CRAWLER) $(TEST_CONFIG)

# Тестирование компонентов
test:
	@echo "Запуск тестов..."
	$(PYTHON) test_crawler.py

# Просмотр логов
logs:
	@if [ -f crawler.log ]; then \
		tail -f crawler.log; \
	else \
		echo "Файл логов не найден"; \
	fi

# Статистика из БД
stats:
	@$(PYTHON) -c "from db_manager import DatabaseManager; \
		import yaml; \
		with open('$(CONFIG)') as f: config = yaml.safe_load(f); \
		db = DatabaseManager(config['db']); \
		stats = db.get_statistics(); \
		print(f\"Всего документов: {stats['total_documents']}\"); \
		print(f\"Общий размер: {stats['total_content_size'] / 1024 / 1024:.2f} МБ\"); \
		db.close()"

# Очистка
clean:
	rm -f crawler.log
	rm -f crawler_checkpoint.json
	rm -rf __pycache__
	rm -rf *.pyc
	find . -type d -name __pycache__ -exec rm -rf {} +

# Очистка БД (осторожно!)
clean_db:
	@echo "⚠️  ВНИМАНИЕ: Это удалит все данные из MongoDB!"
	@read -p "Продолжить? (yes/no): " answer; \
	if [ "$$answer" = "yes" ]; then \
		$(PYTHON) -c "from db_manager import DatabaseManager; \
			import yaml; \
			with open('$(CONFIG)') as f: config = yaml.safe_load(f); \
			db = DatabaseManager(config['db']); \
			db.collection.delete_many({}); \
			print('✓ База данных очищена'); \
			db.close()"; \
	else \
		echo "Отменено"; \
	fi

# Удаление checkpoint
clean_checkpoint:
	rm -f crawler_checkpoint.json
	@echo "✓ Checkpoint удален"

# Полная очистка
clean_all: clean clean_checkpoint

# Справка
help:
	@echo "Доступные команды:"
	@echo "  make install         - Установка зависимостей"
	@echo "  make check_mongo     - Проверка MongoDB"
	@echo "  make run             - Запуск робота"
	@echo "  make run_test        - Запуск с тестовой конфигурацией"
	@echo "  make test            - Запуск тестов"
	@echo "  make logs            - Просмотр логов"
	@echo "  make stats           - Статистика из БД"
	@echo "  make clean           - Очистка временных файлов"
	@echo "  make clean_checkpoint - Удаление checkpoint"
	@echo "  make clean_db        - Очистка БД (осторожно!)"
	@echo "  make clean_all       - Полная очистка"
	@echo "  make help            - Эта справка"
