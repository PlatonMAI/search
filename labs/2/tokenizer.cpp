#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <map>
#include <algorithm>
#include <cctype>
#include <cstring>
#include <sys/stat.h>
#include <dirent.h>
#include <chrono>

// Можем использовать STL для токенизации
using namespace std;

// Структура для хранения токена
struct Token {
    string text;
    int position;
    string doc_id;
};

// Структура для статистики
struct TokenizationStats {
    size_t total_tokens;
    size_t unique_tokens;
    size_t total_chars;
    double avg_token_length;
    double processing_time_ms;
    size_t total_bytes_processed;
    map<string, int> token_frequency;
};

// Класс токенизатора
class Tokenizer {
private:
    // Настройки токенизации
    bool to_lowercase;
    bool remove_punctuation;
    bool remove_numbers;
    int min_token_length;
    int max_token_length;
    
    // Проверка, является ли символ буквой (поддержка UTF-8)
    bool isAlpha(unsigned char c) {
        // Латиница
        if ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z')) {
            return true;
        }
        // Кириллица (UTF-8)
        // В UTF-8 русские буквы занимают 2 байта
        if (c >= 0xC0 && c <= 0xFF) {
            return true;
        }
        return false;
    }
    
    // Проверка, является ли символ цифрой
    bool isDigit(unsigned char c) {
        return c >= '0' && c <= '9';
    }
    
    // Проверка, является ли символ разделителем
    bool isSeparator(unsigned char c) {
        return c == ' ' || c == '\t' || c == '\n' || c == '\r' ||
               c == ',' || c == '.' || c == ';' || c == ':' ||
               c == '!' || c == '?' || c == '"' || c == '\'' ||
               c == '(' || c == ')' || c == '[' || c == ']' ||
               c == '{' || c == '}' || c == '<' || c == '>' ||
               c == '/' || c == '\\' || c == '|' || c == '-' ||
               c == '_' || c == '+' || c == '=' || c == '*' ||
               c == '&' || c == '%' || c == '$' || c == '#' ||
               c == '@' || c == '`' || c == '~';
    }
    
    // Преобразование в нижний регистр (UTF-8)
    string toLowerCase(const string& str) {
        string result;
        for (size_t i = 0; i < str.length(); i++) {
            unsigned char c = str[i];
            
            // Латиница
            if (c >= 'A' && c <= 'Z') {
                result += (c + 32);
            }
            // Кириллица (UTF-8): А-Я -> а-я
            else if (c == 0xD0 && i + 1 < str.length()) {
                unsigned char next = str[i + 1];
                if (next >= 0x90 && next <= 0x9F) {
                    // А-П
                    result += (char)0xD0;
                    result += (char)(next + 0x20);
                    i++;
                } else if (next >= 0xA0 && next <= 0xAF) {
                    // Р-Я
                    result += (char)0xD1;
                    result += (char)(next - 0x20);
                    i++;
                } else {
                    result += c;
                }
            }
            else if (c == 0xD1 && i + 1 < str.length()) {
                unsigned char next = str[i + 1];
                if (next == 0x81) {
                    // Ё -> ё
                    result += (char)0xD1;
                    result += (char)0x91;
                    i++;
                } else {
                    result += c;
                }
            }
            else {
                result += c;
            }
        }
        return result;
    }
    
    // Удаление пунктуации из токена
    string removePunctuation(const string& token) {
        string result;
        for (unsigned char c : token) {
            if (isAlpha(c) || isDigit(c)) {
                result += c;
            }
        }
        return result;
    }
    
    // Проверка валидности токена
    bool isValidToken(const string& token) {
        if (token.empty()) return false;
        if ((int)token.length() < min_token_length) return false;
        if (max_token_length > 0 && (int)token.length() > max_token_length) return false;
        
        // Проверяем, что токен содержит хотя бы одну букву
        bool has_letter = false;
        for (size_t i = 0; i < token.length(); i++) {
            if (isAlpha(token[i])) {
                has_letter = true;
                break;
            }
        }
        
        if (!has_letter) return false;
        
        // Если нужно удалить числа, проверяем
        if (remove_numbers) {
            bool is_number = true;
            for (size_t i = 0; i < token.length(); i++) {
                if (!isDigit(token[i])) {
                    is_number = false;
                    break;
                }
            }
            if (is_number) return false;
        }
        
        return true;
    }
    
public:
    Tokenizer(bool lowercase = true, bool rem_punct = true, 
              bool rem_nums = true, int min_len = 2, int max_len = 50) 
        : to_lowercase(lowercase), remove_punctuation(rem_punct),
          remove_numbers(rem_nums), min_token_length(min_len),
          max_token_length(max_len) {}
    
    // Токенизация текста
    vector<Token> tokenize(const string& text, const string& doc_id = "") {
        vector<Token> tokens;
        string current_token;
        int position = 0;
        
        for (size_t i = 0; i < text.length(); i++) {
            unsigned char c = text[i];
            
            // Проверяем UTF-8 последовательность
            if (c >= 0x80) {
                // Многобайтовый символ
                current_token += c;
                if (i + 1 < text.length()) {
                    current_token += text[i + 1];
                    i++;
                }
            }
            else if (isSeparator(c)) {
                // Конец токена
                if (!current_token.empty()) {
                    string processed_token = current_token;
                    
                    if (remove_punctuation) {
                        processed_token = removePunctuation(processed_token);
                    }
                    
                    if (to_lowercase) {
                        processed_token = toLowerCase(processed_token);
                    }
                    
                    if (isValidToken(processed_token)) {
                        Token token;
                        token.text = processed_token;
                        token.position = position;
                        token.doc_id = doc_id;
                        tokens.push_back(token);
                        position++;
                    }
                    
                    current_token.clear();
                }
            }
            else {
                current_token += c;
            }
        }
        
        // Обработка последнего токена
        if (!current_token.empty()) {
            string processed_token = current_token;
            
            if (remove_punctuation) {
                processed_token = removePunctuation(processed_token);
            }
            
            if (to_lowercase) {
                processed_token = toLowerCase(processed_token);
            }
            
            if (isValidToken(processed_token)) {
                Token token;
                token.text = processed_token;
                token.position = position;
                token.doc_id = doc_id;
                tokens.push_back(token);
            }
        }
        
        return tokens;
    }
    
    // Токенизация файла
    vector<Token> tokenizeFile(const string& filepath, const string& doc_id = "") {
        ifstream file(filepath);
        if (!file.is_open()) {
            cerr << "Ошибка открытия файла: " << filepath << endl;
            return vector<Token>();
        }
        
        stringstream buffer;
        buffer << file.rdbuf();
        string content = buffer.str();
        
        return tokenize(content, doc_id);
    }
};

// Класс для обработки корпуса
class CorpusTokenizer {
private:
    Tokenizer tokenizer;
    TokenizationStats stats;
    string input_dir;
    string output_dir;
    
    vector<string> listFiles(const string& directory, const string& extension) {
        vector<string> files;
        DIR* dir = opendir(directory.c_str());
        
        if (dir) {
            struct dirent* entry;
            while ((entry = readdir(dir)) != nullptr) {
                string filename = entry->d_name;
                if (filename.length() > extension.length() &&
                    filename.substr(filename.length() - extension.length()) == extension) {
                    files.push_back(filename);
                }
            }
            closedir(dir);
        }
        
        sort(files.begin(), files.end());
        return files;
    }
    
    size_t getFileSize(const string& filepath) {
        struct stat st;
        if (stat(filepath.c_str(), &st) == 0) {
            return st.st_size;
        }
        return 0;
    }
    
    void saveTokens(const vector<Token>& tokens, const string& output_file) {
        ofstream out(output_file);
        if (!out.is_open()) {
            cerr << "Ошибка создания файла: " << output_file << endl;
            return;
        }
        
        for (const auto& token : tokens) {
            out << token.text << "\n";
        }
    }
    
public:
    CorpusTokenizer(const string& input, const string& output)
        : input_dir(input), output_dir(output) {
        stats.total_tokens = 0;
        stats.unique_tokens = 0;
        stats.total_chars = 0;
        stats.processing_time_ms = 0;
        stats.total_bytes_processed = 0;
        
        // Создаем выходную директорию
        mkdir(output_dir.c_str(), 0755);
    }
    
    void processCorpus() {
        cout << "Начинаю токенизацию корпуса..." << endl;
        cout << "Входная директория: " << input_dir << endl;
        cout << "Выходная директория: " << output_dir << endl;
        
        vector<string> files = listFiles(input_dir, ".txt");
        cout << "Найдено файлов: " << files.size() << endl;
        
        auto start_time = chrono::high_resolution_clock::now();
        
        size_t processed = 0;
        
        for (const auto& filename : files) {
            string input_path = input_dir + "/" + filename;
            string doc_id = filename.substr(0, filename.length() - 4); // Убираем .txt
            
            // Получаем размер файла
            size_t file_size = getFileSize(input_path);
            stats.total_bytes_processed += file_size;
            
            // Токенизируем
            vector<Token> tokens = tokenizer.tokenizeFile(input_path, doc_id);
            
            // Сохраняем токены
            string output_path = output_dir + "/" + filename;
            saveTokens(tokens, output_path);
            
            // Обновляем статистику
            stats.total_tokens += tokens.size();
            for (const auto& token : tokens) {
                stats.token_frequency[token.text]++;
                stats.total_chars += token.text.length();
            }
            
            processed++;
            if (processed % 100 == 0) {
                cout << "\rОбработано: " << processed << "/" << files.size() << flush;
            }
        }
        
        auto end_time = chrono::high_resolution_clock::now();
        auto duration = chrono::duration_cast<chrono::milliseconds>(end_time - start_time);
        stats.processing_time_ms = duration.count();
        
        cout << "\n\nТоkenization завершена!" << endl;
        cout << "Обработано файлов: " << processed << endl;
        
        // Вычисляем финальную статистику
        stats.unique_tokens = stats.token_frequency.size();
        if (stats.total_tokens > 0) {
            stats.avg_token_length = (double)stats.total_chars / stats.total_tokens;
        }
    }
    
    void printStatistics() {
        cout << "\n=== СТАТИСТИКА ТОКЕНИЗАЦИИ ===" << endl;
        cout << "Всего токенов: " << stats.total_tokens << endl;
        cout << "Уникальных токенов: " << stats.unique_tokens << endl;
        cout << "Средняя длина токена: " << fixed << stats.avg_token_length << " символов" << endl;
        cout << "Обработано байт: " << stats.total_bytes_processed 
             << " (" << stats.total_bytes_processed / 1024.0 / 1024.0 << " МБ)" << endl;
        cout << "Время обработки: " << stats.processing_time_ms << " мс" << endl;
        
        if (stats.total_bytes_processed > 0) {
            double kb_per_sec = (stats.total_bytes_processed / 1024.0) / (stats.processing_time_ms / 1000.0);
            cout << "Скорость: " << fixed << kb_per_sec << " КБ/сек" << endl;
        }
        
        cout << "\nТоп-20 самых частых токенов:" << endl;
        
        // Сортируем токены по частоте
        vector<pair<string, int>> sorted_tokens(
            stats.token_frequency.begin(), 
            stats.token_frequency.end()
        );
        sort(sorted_tokens.begin(), sorted_tokens.end(),
             [](const pair<string, int>& a, const pair<string, int>& b) {
                 return a.second > b.second;
             });
        
        for (size_t i = 0; i < min(size_t(20), sorted_tokens.size()); i++) {
            cout << i + 1 << ". " << sorted_tokens[i].first 
                 << " (" << sorted_tokens[i].second << ")" << endl;
        }
    }
    
    void saveStatistics(const string& filename) {
        ofstream out(filename);
        if (!out.is_open()) {
            cerr << "Ошибка создания файла статистики" << endl;
            return;
        }
        
        out << "Всего токенов: " << stats.total_tokens << "\n";
        out << "Уникальных токенов: " << stats.unique_tokens << "\n";
        out << "Средняя длина токена: " << stats.avg_token_length << "\n";
        out << "Обработано байт: " << stats.total_bytes_processed << "\n";
        out << "Время обработки (мс): " << stats.processing_time_ms << "\n";
        
        if (stats.total_bytes_processed > 0) {
            double kb_per_sec = (stats.total_bytes_processed / 1024.0) / (stats.processing_time_ms / 1000.0);
            out << "Скорость (КБ/сек): " << kb_per_sec << "\n";
        }
        
        out << "\nЧастотный словарь (топ-100):\n";
        
        vector<pair<string, int>> sorted_tokens(
            stats.token_frequency.begin(), 
            stats.token_frequency.end()
        );
        sort(sorted_tokens.begin(), sorted_tokens.end(),
             [](const pair<string, int>& a, const pair<string, int>& b) {
                 return a.second > b.second;
             });
        
        for (size_t i = 0; i < min(size_t(100), sorted_tokens.size()); i++) {
            out << sorted_tokens[i].first << "\t" << sorted_tokens[i].second << "\n";
        }
        
        out.close();
        cout << "\n✓ Статистика сохранена в " << filename << endl;
    }
    
    TokenizationStats getStats() const {
        return stats;
    }
};

int main(int argc, char* argv[]) {
    if (argc < 3) {
        cout << "Использование: " << argv[0] << " <input_dir> <output_dir>" << endl;
        cout << "Пример: " << argv[0] << " processed_data tokenized_data" << endl;
        return 1;
    }
    
    string input_dir = argv[1];
    string output_dir = argv[2];
    
    CorpusTokenizer corpus_tokenizer(input_dir, output_dir);
    corpus_tokenizer.processCorpus();
    corpus_tokenizer.printStatistics();
    corpus_tokenizer.saveStatistics(output_dir + "/tokenization_stats.txt");
    
    return 0;
}
