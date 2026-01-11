#include <iostream>
#include <fstream>
#include <string>
#include <vector>
#include <map>
#include <sstream>
#include <cstring>
#include <sys/stat.h>
#include <dirent.h>
#include <algorithm>

// Простой JSON парсер (без внешних библиотек)
class SimpleJSON {
private:
    std::string data;
    size_t pos;
    
    void skipWhitespace() {
        while (pos < data.length() && 
               (data[pos] == ' ' || data[pos] == '\n' || 
                data[pos] == '\r' || data[pos] == '\t')) {
            pos++;
        }
    }
    
    std::string parseString() {
        std::string result;
        pos++; // Skip opening quote
        
        while (pos < data.length() && data[pos] != '"') {
            if (data[pos] == '\\' && pos + 1 < data.length()) {
                pos++;
                switch (data[pos]) {
                    case 'n': result += '\n'; break;
                    case 't': result += '\t'; break;
                    case 'r': result += '\r'; break;
                    case '\\': result += '\\'; break;
                    case '"': result += '"'; break;
                    default: result += data[pos];
                }
            } else {
                result += data[pos];
            }
            pos++;
        }
        pos++; // Skip closing quote
        return result;
    }
    
public:
    SimpleJSON(const std::string& json_data) : data(json_data), pos(0) {}
    
    std::string getStringValue(const std::string& key) {
        size_t key_pos = data.find("\"" + key + "\"");
        if (key_pos == std::string::npos) return "";
        
        pos = key_pos + key.length() + 2;
        skipWhitespace();
        
        if (pos >= data.length() || data[pos] != ':') return "";
        pos++;
        skipWhitespace();
        
        if (pos >= data.length() || data[pos] != '"') return "";
        
        return parseString();
    }
};

// Структура для хранения информации о документе
struct Document {
    std::string id;
    std::string title;
    std::string text;
    std::string url;
    size_t raw_size;
    size_t text_size;
};

// Класс для обработки Wiki-разметки
class WikiMarkupParser {
private:
    // Удаление шаблонов {{...}}
    std::string removeTemplates(const std::string& text) {
        std::string result;
        int depth = 0;
        size_t i = 0;
        
        while (i < text.length()) {
            if (i + 1 < text.length() && text[i] == '{' && text[i+1] == '{') {
                depth++;
                i += 2;
            } else if (i + 1 < text.length() && text[i] == '}' && text[i+1] == '}') {
                depth--;
                i += 2;
            } else if (depth == 0) {
                result += text[i];
                i++;
            } else {
                i++;
            }
        }
        
        return result;
    }
    
    // Удаление ссылок [[...]]
    std::string removeLinks(const std::string& text) {
        std::string result;
        size_t i = 0;
        
        while (i < text.length()) {
            if (i + 1 < text.length() && text[i] == '[' && text[i+1] == '[') {
                size_t end = text.find("]]", i);
                if (end != std::string::npos) {
                    std::string link_content = text.substr(i + 2, end - i - 2);
                    size_t pipe = link_content.find('|');
                    
                    if (pipe != std::string::npos) {
                        result += link_content.substr(pipe + 1);
                    } else {
                        result += link_content;
                    }
                    
                    i = end + 2;
                } else {
                    result += text[i];
                    i++;
                }
            } else {
                result += text[i];
                i++;
            }
        }
        
        return result;
    }
    
    // Удаление заголовков == ... ==
    std::string processHeadings(const std::string& text) {
        std::string result;
        size_t i = 0;
        
        while (i < text.length()) {
            if (text[i] == '=' && (i == 0 || text[i-1] == '\n')) {
                size_t end = i;
                while (end < text.length() && text[end] != '\n') {
                    end++;
                }
                
                std::string line = text.substr(i, end - i);
                size_t first_non_eq = line.find_first_not_of('=');
                size_t last_non_eq = line.find_last_not_of('=');
                
                if (first_non_eq != std::string::npos && last_non_eq != std::string::npos) {
                    result += line.substr(first_non_eq, last_non_eq - first_non_eq + 1);
                    result += '\n';
                }
                
                i = end;
            } else {
                result += text[i];
                i++;
            }
        }
        
        return result;
    }
    
    // Удаление HTML тегов
    std::string removeHTMLTags(const std::string& text) {
        std::string result;
        bool in_tag = false;
        
        for (size_t i = 0; i < text.length(); i++) {
            if (text[i] == '<') {
                in_tag = true;
            } else if (text[i] == '>') {
                in_tag = false;
            } else if (!in_tag) {
                result += text[i];
            }
        }
        
        return result;
    }
    
    // Удаление внешних ссылок [http://...]
    std::string removeExternalLinks(const std::string& text) {
        std::string result;
        size_t i = 0;
        
        while (i < text.length()) {
            if (text[i] == '[' && i + 4 < text.length() && 
                text.substr(i+1, 4) == "http") {
                size_t end = text.find(']', i);
                if (end != std::string::npos) {
                    i = end + 1;
                } else {
                    i++;
                }
            } else {
                result += text[i];
                i++;
            }
        }
        
        return result;
    }
    
    // Очистка множественных пробелов и переносов строк
    std::string cleanWhitespace(const std::string& text) {
        std::string result;
        bool prev_space = false;
        
        for (char c : text) {
            if (c == ' ' || c == '\n' || c == '\r' || c == '\t') {
                if (!prev_space) {
                    result += ' ';
                    prev_space = true;
                }
            } else {
                result += c;
                prev_space = false;
            }
        }
        
        return result;
    }
    
public:
    std::string parse(const std::string& wiki_text) {
        std::string result = wiki_text;
        
        // Последовательно применяем все преобразования
        result = removeTemplates(result);
        result = removeLinks(result);
        result = removeExternalLinks(result);
        result = processHeadings(result);
        result = removeHTMLTags(result);
        result = cleanWhitespace(result);
        
        return result;
    }
};

// Класс для обработки корпуса
class CorpusProcessor {
private:
    std::string input_dir;
    std::string output_dir;
    WikiMarkupParser parser;
    std::vector<Document> documents;
    
    bool fileExists(const std::string& path) {
        struct stat buffer;
        return (stat(path.c_str(), &buffer) == 0);
    }
    
    void createDirectory(const std::string& path) {
        mkdir(path.c_str(), 0755);
    }
    
    std::vector<std::string> listFiles(const std::string& directory) {
        std::vector<std::string> files;
        DIR* dir = opendir(directory.c_str());
        
        if (dir) {
            struct dirent* entry;
            while ((entry = readdir(dir)) != nullptr) {
                std::string filename = entry->d_name;
                if (filename != "." && filename != ".." && 
                    filename.length() > 5 && 
                    filename.substr(filename.length() - 5) == ".json") {
                    files.push_back(filename);
                }
            }
            closedir(dir);
        }
        
        return files;
    }
    
    std::string readFile(const std::string& filepath) {
        std::ifstream file(filepath);
        if (!file.is_open()) return "";
        
        std::stringstream buffer;
        buffer << file.rdbuf();
        return buffer.str();
    }
    
    bool writeFile(const std::string& filepath, const std::string& content) {
        std::ofstream file(filepath);
        if (!file.is_open()) return false;
        
        file << content;
        return true;
    }
    
public:
    CorpusProcessor(const std::string& input, const std::string& output) 
        : input_dir(input), output_dir(output) {
        if (!fileExists(output_dir)) {
            createDirectory(output_dir);
        }
    }
    
    void processCorpus() {
        std::cout << "Начинаю обработку корпуса..." << std::endl;
        std::cout << "Входная директория: " << input_dir << std::endl;
        std::cout << "Выходная директория: " << output_dir << std::endl;
        
        std::vector<std::string> files = listFiles(input_dir);
        std::cout << "Найдено файлов: " << files.size() << std::endl;
        
        size_t processed = 0;
        size_t errors = 0;
        
        for (const auto& filename : files) {
            std::string filepath = input_dir + "/" + filename;
            std::string content = readFile(filepath);
            
            if (content.empty()) {
                errors++;
                continue;
            }
            
            SimpleJSON json(content);
            
            Document doc;
            doc.id = json.getStringValue("id");
            doc.title = json.getStringValue("title");
            std::string raw_content = json.getStringValue("content");
            doc.url = json.getStringValue("url");
            doc.raw_size = raw_content.length();
            
            // Парсим Wiki-разметку
            doc.text = parser.parse(raw_content);
            doc.text_size = doc.text.length();
            
            // Пропускаем слишком короткие документы (меньше 100 символов)
            if (doc.text_size < 100) {
                errors++;
                continue;
            }
            
            documents.push_back(doc);
            
            // Сохраняем обработанный текст
            std::string out_filename = output_dir + "/" + doc.id + ".txt";
            std::string out_content = "ID: " + doc.id + "\n";
            out_content += "TITLE: " + doc.title + "\n";
            out_content += "URL: " + doc.url + "\n";
            out_content += "TEXT:\n" + doc.text + "\n";
            
            if (writeFile(out_filename, out_content)) {
                processed++;
            } else {
                errors++;
            }
            
            if (processed % 1000 == 0) {
                std::cout << "Обработано: " << processed << std::endl;
            }
        }
        
        std::cout << "\nОбработка завершена!" << std::endl;
        std::cout << "Успешно обработано: " << processed << std::endl;
        std::cout << "Ошибок: " << errors << std::endl;
    }
    
    void printStatistics() {
        if (documents.empty()) {
            std::cout << "Нет данных для статистики" << std::endl;
            return;
        }
        
        size_t total_raw_size = 0;
        size_t total_text_size = 0;
        size_t total_docs = documents.size();
        
        for (const auto& doc : documents) {
            total_raw_size += doc.raw_size;
            total_text_size += doc.text_size;
        }
        
        std::cout << "\n=== СТАТИСТИКА КОРПУСА ===" << std::endl;
        std::cout << "Количество документов: " << total_docs << std::endl;
        std::cout << "Размер сырых данных: " << total_raw_size << " байт ("
                  << total_raw_size / 1024.0 / 1024.0 << " МБ)" << std::endl;
        std::cout << "Размер текста: " << total_text_size << " байт ("
                  << total_text_size / 1024.0 / 1024.0 << " МБ)" << std::endl;
        std::cout << "Средний размер документа (сырой): " 
                  << total_raw_size / total_docs << " байт" << std::endl;
        std::cout << "Средний размер текста: " 
                  << total_text_size / total_docs << " байт" << std::endl;
        std::cout << "Коэффициент сжатия: " 
                  << (double)total_text_size / total_raw_size * 100.0 << "%" << std::endl;
        
        // Сохраняем статистику в файл
        std::ofstream stats_file(output_dir + "/statistics.txt");
        if (stats_file.is_open()) {
            stats_file << "Количество документов: " << total_docs << "\n";
            stats_file << "Размер сырых данных (байт): " << total_raw_size << "\n";
            stats_file << "Размер текста (байт): " << total_text_size << "\n";
            stats_file << "Средний размер документа (байт): " << total_raw_size / total_docs << "\n";
            stats_file << "Средний размер текста (байт): " << total_text_size / total_docs << "\n";
            stats_file.close();
            std::cout << "\nСтатистика сохранена в: " << output_dir << "/statistics.txt" << std::endl;
        }
    }
    
    void saveDocumentList() {
        std::ofstream list_file(output_dir + "/document_list.txt");
        if (!list_file.is_open()) {
            std::cerr << "Не удалось создать файл списка документов" << std::endl;
            return;
        }
        
        for (const auto& doc : documents) {
            list_file << doc.id << "\t" << doc.title << "\t" << doc.url << "\n";
        }
        
        list_file.close();
        std::cout << "Список документов сохранен в: " << output_dir << "/document_list.txt" << std::endl;
    }
};

int main(int argc, char* argv[]) {
    if (argc < 3) {
        std::cout << "Использование: " << argv[0] << " <input_dir> <output_dir>" << std::endl;
        std::cout << "Пример: " << argv[0] << " raw_data processed_data" << std::endl;
        return 1;
    }
    
    std::string input_dir = argv[1];
    std::string output_dir = argv[2];
    
    CorpusProcessor processor(input_dir, output_dir);
    processor.processCorpus();
    processor.printStatistics();
    processor.saveDocumentList();
    
    return 0;
}
