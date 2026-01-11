#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import warnings
warnings.filterwarnings('ignore', message='.*OpenSSL.*')

import requests
import json
import time
import os
import sys
from urllib.parse import quote
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class WikipediaCorpusDownloader:
    def __init__(self, category, output_dir="raw_data", lang="ru"):
        self.category = category
        self.output_dir = output_dir
        self.lang = lang
        self.base_url = f"https://{lang}.wikipedia.org/w/api.php"
        self.session = requests.Session()
        
        # Улучшенные заголовки для обхода блокировки
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json',
            'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Referer': f'https://{lang}.wikipedia.org/'
        })
        
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
    
    def make_request(self, params, retries=3):
        """Универсальный метод для выполнения запросов с повторами"""
        for attempt in range(retries):
            try:
                response = self.session.get(
                    self.base_url, 
                    params=params, 
                    timeout=30,
                    verify=True
                )
                
                if response.status_code == 403:
                    print(f"  Получен 403 (попытка {attempt + 1}/{retries}), пауза...", file=sys.stderr)
                    time.sleep(2 ** attempt)  # Экспоненциальная задержка
                    continue
                
                if response.status_code == 200:
                    try:
                        return response.json()
                    except json.JSONDecodeError:
                        if attempt < retries - 1:
                            time.sleep(1)
                            continue
                        return None
                
                if attempt < retries - 1:
                    time.sleep(1)
                    continue
                    
            except requests.exceptions.RequestException as e:
                if attempt < retries - 1:
                    time.sleep(2)
                    continue
                print(f"  Ошибка сети: {e}", file=sys.stderr)
                
        return None
    
    def get_category_members(self, category, limit=500):
        """Получить список статей в категории"""
        members = []
        cmcontinue = None
        
        while True:
            params = {
                'action': 'query',
                'list': 'categorymembers',
                'cmtitle': f'Category:{category}',
                'cmlimit': min(limit, 500),
                'cmtype': 'page',
                'format': 'json'
            }
            
            if cmcontinue:
                params['cmcontinue'] = cmcontinue
            
            data = self.make_request(params)
            
            if not data:
                break
            
            if 'error' in data:
                print(f"  Ошибка API: {data['error']}", file=sys.stderr)
                break
            
            if 'query' in data and 'categorymembers' in data['query']:
                new_members = data['query']['categorymembers']
                members.extend(new_members)
                if new_members:
                    print(f"  Получено статей: {len(new_members)}, всего: {len(members)}")
            
            if 'continue' in data and 'cmcontinue' in data['continue']:
                cmcontinue = data['continue']['cmcontinue']
                time.sleep(0.3)
            else:
                break
        
        return members
    
    def get_subcategories(self, category):
        """Получить подкатегории"""
        subcats = []
        cmcontinue = None
        
        while True:
            params = {
                'action': 'query',
                'list': 'categorymembers',
                'cmtitle': f'Category:{category}',
                'cmlimit': 500,
                'cmtype': 'subcat',
                'format': 'json'
            }
            
            if cmcontinue:
                params['cmcontinue'] = cmcontinue
            
            data = self.make_request(params)
            
            if not data or 'error' in data:
                break
            
            if 'query' in data and 'categorymembers' in data['query']:
                subcats.extend(data['query']['categorymembers'])
            
            if 'continue' in data and 'cmcontinue' in data['continue']:
                cmcontinue = data['continue']['cmcontinue']
                time.sleep(0.3)
            else:
                break
        
        return subcats
    
    def get_all_pages_recursive(self, category, max_depth=2, current_depth=0, visited=None):
        """Рекурсивно получить все статьи из категории и подкатегорий"""
        if visited is None:
            visited = set()
        
        if current_depth > max_depth:
            return []
        
        if category in visited:
            return []
        
        visited.add(category)
        print(f"{'  ' * current_depth}Обрабатываю категорию: {category} (глубина {current_depth})")
        
        all_pages = []
        
        # Получаем статьи в текущей категории
        pages = self.get_category_members(category)
        all_pages.extend(pages)
        print(f"{'  ' * current_depth}Найдено статей: {len(pages)}")
        
        # Получаем подкатегории
        if current_depth < max_depth:
            subcats = self.get_subcategories(category)
            print(f"{'  ' * current_depth}Найдено подкатегорий: {len(subcats)}")
            
            for subcat in subcats:
                subcat_name = subcat['title'].replace('Категория:', '').replace('Category:', '')
                subcat_pages = self.get_all_pages_recursive(
                    subcat_name, max_depth, current_depth + 1, visited
                )
                all_pages.extend(subcat_pages)
                time.sleep(0.5)  # Пауза между подкатегориями
        
        return all_pages
    
    def download_page_content(self, page_id, title):
        """Скачать содержимое страницы"""
        params = {
            'action': 'query',
            'pageids': page_id,
            'prop': 'revisions|info',
            'rvprop': 'content|timestamp',
            'rvslots': 'main',
            'format': 'json',
            'formatversion': 2
        }
        
        data = self.make_request(params)
        
        if data and 'query' in data and 'pages' in data['query']:
            page = data['query']['pages'][0]
            
            if 'revisions' in page and len(page['revisions']) > 0:
                content = page['revisions'][0]['slots']['main']['content']
                timestamp = page['revisions'][0]['timestamp']
                
                return {
                    'id': str(page_id),
                    'title': title,
                    'content': content,
                    'timestamp': timestamp,
                    'url': f"https://{self.lang}.wikipedia.org/?curid={page_id}"
                }
        
        return None
    
    def save_page(self, page_data):
        """Сохранить страницу в файл"""
        filename = os.path.join(self.output_dir, f"{page_data['id']}.json")
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(page_data, f, ensure_ascii=False, indent=2)
            return True
        except Exception:
            return False
    
    def download_corpus(self, max_pages=None, max_depth=2):
        """Скачать корпус документов"""
        print(f"Начинаю скачивание корпуса из категории: {self.category}")
        print(f"Язык: {self.lang}")
        print(f"Максимальная глубина: {max_depth}")
        
        # Проверяем доступность API
        print("Проверяю доступность API...")
        test_data = self.make_request({
            'action': 'query',
            'meta': 'siteinfo',
            'format': 'json'
        })
        
        if not test_data:
            print("❌ ОШИБКА: API недоступен")
            print("Возможные причины:")
            print("  - Блокировка по IP")
            print("  - Проблемы с сетью")
            print("  - Временные проблемы на стороне Wikipedia")
            return 0
        
        print("✓ API доступен\n")
        
        # Получаем список всех страниц
        all_pages = self.get_all_pages_recursive(self.category, max_depth=max_depth)
        
        if not all_pages:
            print("\n❌ Не найдено ни одной страницы!")
            print("Возможные причины:")
            print("1. Неправильное название категории")
            print("2. Категория пустая")
            print("3. Проблемы с доступом к API")
            print(f"\nПроверьте категорию вручную:")
            print(f"https://{self.lang}.wikipedia.org/wiki/Категория:{self.category}")
            return 0
        
        # Убираем дубликаты
        unique_pages = {page['pageid']: page for page in all_pages}
        pages_list = list(unique_pages.values())
        
        print(f"\nВсего уникальных страниц найдено: {len(pages_list)}")
        
        if max_pages and len(pages_list) > max_pages:
            pages_list = pages_list[:max_pages]
            print(f"Ограничиваю до {max_pages} страниц")
        
        # Скачиваем содержимое
        downloaded = 0
        failed = 0
        
        print("\nНачинаю скачивание содержимого статей...")
        for i, page in enumerate(pages_list, 1):
            title_short = page['title'][:50] if len(page['title']) > 50 else page['title']
            print(f"\r[{i}/{len(pages_list)}] {title_short}...".ljust(80), end='', flush=True)
            
            page_data = self.download_page_content(page['pageid'], page['title'])
            
            if page_data and self.save_page(page_data):
                downloaded += 1
            else:
                failed += 1
            
            # Делаем паузу чтобы не перегружать API
            if i % 10 == 0:
                time.sleep(1)
            else:
                time.sleep(0.2)
        
        print(f"\n\nГотово!")
        print(f"✓ Успешно скачано: {downloaded}")
        if failed > 0:
            print(f"⚠ Ошибок: {failed}")
        print(f"📁 Данные сохранены в: {self.output_dir}")
        
        return downloaded


def test_category_exists(lang, category):
    """Проверить существование категории (упрощенная версия)"""
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'application/json',
        'Accept-Language': 'ru-RU,ru;q=0.9',
        'Referer': f'https://{lang}.wikipedia.org/'
    })
    
    url = f"https://{lang}.wikipedia.org/w/api.php"
    params = {
        'action': 'query',
        'titles': f'Category:{category}',
        'format': 'json'
    }
    
    for attempt in range(3):
        try:
            response = session.get(url, params=params, timeout=10)
            
            if response.status_code == 403:
                time.sleep(2 ** attempt)
                continue
            
            if response.status_code == 200:
                data = response.json()
                if 'query' in data and 'pages' in data['query']:
                    page = list(data['query']['pages'].values())[0]
                    if 'missing' not in page:
                        print(f"✓ Категория '{category}' найдена")
                        return True
                    else:
                        print(f"⚠ Категория '{category}' не существует")
                        return False
                        
        except Exception as e:
            if attempt < 2:
                time.sleep(1)
                continue
            print(f"⚠ Не удалось проверить категорию: {e}")
            # Продолжаем работу даже если проверка не удалась
            return True
    
    return True  # Пропускаем проверку если не удалось


def suggest_categories(lang="ru"):
    """Предложить популярные категории"""
    suggestions = {
        "ru": [
            "Информатика",
            "Программирование", 
            "Алгоритмы",
            "Языки_программирования",
            "Компьютерные_науки",
            "Программное_обеспечение",
            "Базы_данных",
            "Веб-разработка"
        ],
        "en": [
            "Computer_science",
            "Programming_languages",
            "Algorithms",
            "Software",
            "Databases"
        ]
    }
    
    print(f"\n💡 Популярные категории для {lang}.wikipedia.org:")
    for cat in suggestions.get(lang, suggestions["ru"]):
        print(f"   • {cat}")


def main():
    if len(sys.argv) < 2:
        print("Использование: python3 download_corpus.py <категория> [max_pages] [max_depth] [язык]")
        print("\n📖 Примеры:")
        print("  python3 download_corpus.py 'Информатика' 100 0")
        print("  python3 download_corpus.py 'Программирование' 1000 1")
        print("  python3 download_corpus.py 'Computer_science' 5000 1 en")
        suggest_categories("ru")
        sys.exit(1)
    
    category = sys.argv[1]
    max_pages = int(sys.argv[2]) if len(sys.argv) > 2 else None
    max_depth = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    lang = sys.argv[4] if len(sys.argv) > 4 else "ru"
    
    print(f"🔍 Проверяю категорию '{category}' в {lang}.wikipedia.org...")
    
    # Проверяем категорию (не критично если не удастся)
    if not test_category_exists(lang, category):
        print("\n⚠ Предупреждение: Категория может не существовать")
        print("💡 Подсказка: используйте подчеркивания вместо пробелов")
        print("   Например: 'Искусственный_интеллект' вместо 'Искусственный интеллект'")
        suggest_categories(lang)
        
        response = input("\nПродолжить в любом случае? (y/n): ")
        if response.lower() != 'y':
            sys.exit(1)
    
    print()
    downloader = WikipediaCorpusDownloader(category, lang=lang)
    downloaded = downloader.download_corpus(max_pages=max_pages, max_depth=max_depth)
    
    if downloaded == 0:
        print("\n❌ Не удалось скачать документы")
        suggest_categories(lang)
        sys.exit(1)
    
    print(f"\n✅ Успешно скачано {downloaded} документов!")


if __name__ == "__main__":
    main()
