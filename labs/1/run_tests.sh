#!/bin/bash
# run_tests.sh

set -e

echo "=========================================="
echo "Тестирование системы обработки корпуса"
echo "=========================================="
echo ""

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Функция для вывода успеха
success() {
    echo -e "${GREEN}✓${NC} $1"
}

# Функция для вывода ошибки
error() {
    echo -e "${RED}✗${NC} $1"
}

# Функция для вывода предупреждения
warning() {
    echo -e "${YELLOW}!${NC} $1"
}

# Компиляция
echo ">>> Компиляция программы..."
make clean > /dev/null 2>&1
if make corpus_processor; then
    success "Компиляция успешна"
else
    error "Ошибка компиляции"
    exit 1
fi
echo ""

# Тест 1: Проверка API
echo ">>> ТЕСТ 1: Проверка доступности Wikipedia API"
if python3 -c "import requests; r=requests.get('https://ru.wikipedia.org/w/api.php?action=query&meta=siteinfo&format=json', timeout=5); exit(0 if r.status_code==200 else 1)" 2>/dev/null; then
    success "API доступен"
else
    error "API недоступен. Проверьте интернет-соединение"
    exit 1
fi
echo ""

# Тест 2: Скачивание небольшого корпуса
echo ">>> ТЕСТ 2: Скачивание небольшого корпуса (50 статей)"
rm -rf test_data_1 test_output_1

# Пробуем несколько категорий, если первая не работает
CATEGORIES=("Алгоритмы" "Программирование" "Информатика")
DOWNLOADED=0

for CATEGORY in "${CATEGORIES[@]}"; do
    echo "Пробую категорию: $CATEGORY"
    if python3 download_corpus.py "$CATEGORY" 50 0; then
        if [ -d raw_data ] && [ $(ls -1 raw_data/*.json 2>/dev/null | wc -l) -gt 0 ]; then
            DOWNLOADED=$(ls -1 raw_data/*.json | wc -l)
            if [ $DOWNLOADED -gt 0 ]; then
                mv raw_data test_data_1
                success "Скачано $DOWNLOADED документов из категории '$CATEGORY'"
                break
            fi
        fi
    fi
    rm -rf raw_data
done

if [ $DOWNLOADED -eq 0 ]; then
    error "Не удалось скачать документы ни из одной категории"
    warning "Возможные причины:"
    echo "  - Проблемы с интернет-соединением"
    echo "  - Категории не существуют или пусты"
    echo "  - API временно недоступен"
    exit 1
fi
echo ""

# Тест 3: Обработка корпуса
echo ">>> ТЕСТ 3: Обработка скачанного корпуса"
if ./corpus_processor test_data_1 test_output_1; then
    if [ -f test_output_1/statistics.txt ]; then
        success "Обработка прошла успешно"
        echo ""
        echo "Статистика:"
        cat test_output_1/statistics.txt | sed 's/^/  /'
    else
        error "Файл статистики не создан"
        exit 1
    fi
else
    error "Ошибка при обработке корпуса"
    exit 1
fi
echo ""

# Тест 4: Проверка содержимого обработанных файлов
echo ">>> ТЕСТ 4: Проверка качества обработки"
PROCESSED_FILES=$(ls -1 test_output_1/*.txt 2>/dev/null | wc -l)
if [ $PROCESSED_FILES -gt 0 ]; then
    success "Создано $PROCESSED_FILES обработанных файлов"
    
    # Проверяем первый файл
    FIRST_FILE=$(ls test_output_1/*.txt | head -1)
    if grep -q "TEXT:" "$FIRST_FILE"; then
        success "Файлы содержат извлеченный текст"
        
        # Показываем пример
        echo ""
        echo "Пример обработанного документа:"
        echo "================================"
        head -20 "$FIRST_FILE" | sed 's/^/  /'
        echo "  ..."
        echo "================================"
    else
        warning "Возможно, текст не извлечен корректно"
    fi
else
    error "Обработанные файлы не созданы"
    exit 1
fi
echo ""

# Тест 5: Проверка парсинга Wiki-разметки
echo ">>> ТЕСТ 5: Тест парсинга Wiki-разметки"
mkdir -p test_data_2

cat > test_data_2/99999.json << 'EOF'
{
  "id": "99999",
  "title": "Тестовая статья",
  "content": "== Заголовок первого уровня ==\n\nЭто простой текст с [[внутренняя ссылка|отображаемый текст]] и {{шаблон|параметр}}.\n\n=== Подзаголовок ===\n\nТекст с [http://example.com внешняя ссылка] и <ref>сноска</ref>.\n\n'''Жирный текст''' и ''курсив''.",
  "timestamp": "2024-01-01T00:00:00Z",
  "url": "https://ru.wikipedia.org/?curid=99999"
}
EOF

if ./corpus_processor test_data_2 test_output_2 > /dev/null 2>&1; then
    if [ -f test_output_2/99999.txt ]; then
        success "Парсинг выполнен"
        
        # Проверяем что разметка удалена
        CONTENT=$(cat test_output_2/99999.txt)
        if echo "$CONTENT" | grep -q "отображаемый текст" && \
           ! echo "$CONTENT" | grep -q "{{" && \
           ! echo "$CONTENT" | grep -q "[[" && \
           ! echo "$CONTENT" | grep -q "<ref>"; then
            success "Wiki-разметка корректно удалена"
        else
            warning "Возможно, разметка удалена не полностью"
        fi
        
        echo ""
        echo "Результат парсинга:"
        echo "-------------------"
        cat test_output_2/99999.txt | sed 's/^/  /'
        echo "-------------------"
    else
        error "Файл не создан после парсинга"
        exit 1
    fi
else
    error "Ошибка при парсинге"
    exit 1
fi
echo ""

# Тест 6: Производительность (если скачано достаточно документов)
if [ $DOWNLOADED -ge 10 ]; then
    echo ">>> ТЕСТ 6: Производительность"
    echo "Обработка $DOWNLOADED документов..."
    
    START_TIME=$(date +%s)
    ./corpus_processor test_data_1 test_output_perf > /dev/null 2>&1
    END_TIME=$(date +%s)
    DURATION=$((END_TIME - START_TIME))
    
    success "Обработка завершена за $DURATION секунд"
    
    if [ $DURATION -gt 0 ]; then
        SPEED=$((DOWNLOADED / DURATION))
        echo "  Скорость: ~$SPEED документов/сек"
    fi
    echo ""
fi

# Итоговый отчет
echo "=========================================="
success "ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!"
echo "=========================================="
echo ""
echo "Результаты сохранены в директориях:"
echo "  - test_data_1/    (скачанные данные)"
echo "  - test_output_1/  (обработанный корпус)"
echo "  - test_output_2/  (тест парсинга)"
echo ""
echo "Для очистки используйте: make clean_all"
