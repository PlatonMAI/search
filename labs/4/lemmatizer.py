# lemmatizer.py
import pymorphy2
from typing import List, Tuple
import logging
import pickle
import os

logger = logging.getLogger(__name__)


class Lemmatizer:
    """Лемматизатор на основе pymorphy2"""
    
    def __init__(self, cache_file: str = 'lemma_cache.pkl'):
        """
        Инициализация лемматизатора
        
        Args:
            cache_file: Файл для кэширования лемм
        """
        self.morph = pymorphy2.MorphAnalyzer()
        self.cache_file = cache_file
        self.cache = {}
        
        # Загрузка кэша
        self.load_cache()
        
        logger.info("Лемматизатор инициализирован")
    
    def lemmatize_word(self, word: str) -> str:
        """
        Лемматизация одного слова
        
        Args:
            word: Слово для лемматизации
        
        Returns:
            Нормальная форма слова (лемма)
        """
        word_lower = word.lower()
        
        # Проверяем кэш
        if word_lower in self.cache:
            return self.cache[word_lower]
        
        # Лемматизируем
        parsed = self.morph.parse(word_lower)[0]
        lemma = parsed.normal_form
        
        # Сохраняем в кэш
        self.cache[word_lower] = lemma
        
        return lemma
    
    def lemmatize_text(self, text: str, return_original: bool = False) -> List[str]:
        """
        Лемматизация текста (списка токенов)
        
        Args:
            text: Текст (строка токенов через пробел)
            return_original: Возвращать ли пары (оригинал, лемма)
        
        Returns:
            Список лемм или список кортежей (токен, лемма)
        """
        tokens = text.split()
        
        if return_original:
            return [(token, self.lemmatize_word(token)) for token in tokens]
        else:
            return [self.lemmatize_word(token) for token in tokens]
    
    def lemmatize_tokens(self, tokens: List[str]) -> List[str]:
        """
        Лемматизация списка токенов
        
        Args:
            tokens: Список токенов
        
        Returns:
            Список лемм
        """
        return [self.lemmatize_word(token) for token in tokens]
    
    def get_word_info(self, word: str) -> dict:
        """
        Получить морфологическую информацию о слове
        
        Args:
            word: Слово
        
        Returns:
            Словарь с информацией
        """
        parsed = self.morph.parse(word.lower())[0]
        
        return {
            'word': word,
            'lemma': parsed.normal_form,
            'pos': parsed.tag.POS,  # Часть речи
            'case': parsed.tag.case,  # Падеж
            'gender': parsed.tag.gender,  # Род
            'number': parsed.tag.number,  # Число
            'score': parsed.score  # Уверенность разбора
        }
    
    def save_cache(self):
        """Сохранение кэша на диск"""
        try:
            with open(self.cache_file, 'wb') as f:
                pickle.dump(self.cache, f)
            logger.info(f"Кэш сохранен: {len(self.cache)} записей")
        except Exception as e:
            logger.error(f"Ошибка сохранения кэша: {e}")
    
    def load_cache(self):
        """Загрузка кэша с диска"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'rb') as f:
                    self.cache = pickle.load(f)
                logger.info(f"Кэш загружен: {len(self.cache)} записей")
            except Exception as e:
                logger.error(f"Ошибка загрузки кэша: {e}")
                self.cache = {}
        else:
            logger.info("Кэш не найден, создаю новый")
    
    def get_cache_stats(self) -> dict:
        """Статистика кэша"""
        return {
            'total_entries': len(self.cache),
            'cache_file': self.cache_file,
            'file_exists': os.path.exists(self.cache_file)
        }


class DualIndexLemmatizer:
    """
    Лемматизатор с поддержкой двойного индекса
    (оригинальные формы + леммы)
    """
    
    def __init__(self):
        self.lemmatizer = Lemmatizer()
    
    def process_for_indexing(self, tokens: List[str]) -> Tuple[List[str], List[Tuple[str, str]]]:
        """
        Обработка токенов для индексации
        
        Args:
            tokens: Список токенов
        
        Returns:
            (список лемм, список пар (токен, лемма))
        """
        lemmas = []
        pairs = []
        
        for token in tokens:
            lemma = self.lemmatizer.lemmatize_word(token)
            lemmas.append(lemma)
            pairs.append((token, lemma))
        
        return lemmas, pairs
    
    def process_for_search(self, query: str, use_lemmatization: bool = True) -> List[str]:
        """
        Обработка поискового запроса
        
        Args:
            query: Поисковый запрос
            use_lemmatization: Использовать ли лемматизацию
        
        Returns:
            Список терминов для поиска
        """
        tokens = query.lower().split()
        
        if use_lemmatization:
            return self.lemmatizer.lemmatize_tokens(tokens)
        else:
            return tokens
