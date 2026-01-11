#include <iostream>
#include <string>
#include <vector>
#include <sstream>

using namespace std;

class SimpleTokenizer {
private:
    bool isAlpha(unsigned char c) {
        return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= 0xC0);
    }
    
    bool isSeparator(unsigned char c) {
        return c == ' ' || c == '\t' || c == '\n' || c == '\r' ||
               c == ',' || c == '.' || c == ';' || c == ':' ||
               c == '!' || c == '?' || c == '"' || c == '\'' ||
               c == '(' || c == ')' || c == '[' || c == ']';
    }
    
    string toLowerCase(const string& str) {
        string result;
        for (size_t i = 0; i < str.length(); i++) {
            unsigned char c = str[i];
            if (c >= 'A' && c <= 'Z') {
                result += (c + 32);
            } else if (c == 0xD0 && i + 1 < str.length()) {
                unsigned char next = str[i + 1];
                if (next >= 0x90 && next <= 0x9F) {
                    result += (char)0xD0;
                    result += (char)(next + 0x20);
                    i++;
                } else if (next >= 0xA0 && next <= 0xAF) {
                    result += (char)0xD1;
                    result += (char)(next - 0x20);
                    i++;
                } else {
                    result += c;
                }
            } else if (c == 0xD1 && i + 1 < str.length()) {
                unsigned char next = str[i + 1];
                if (next == 0x81) {
                    result += (char)0xD1;
                    result += (char)0x91;
                    i++;
                } else {
                    result += c;
                }
            } else {
                result += c;
            }
        }
        return result;
    }
    
public:
    vector<string> tokenize(const string& text) {
        vector<string> tokens;
        string current_token;
        
        for (size_t i = 0; i < text.length(); i++) {
            unsigned char c = text[i];
            
            if (c >= 0x80) {
                current_token += c;
                if (i + 1 < text.length()) {
                    current_token += text[i + 1];
                    i++;
                }
            } else if (isSeparator(c)) {
                if (!current_token.empty() && current_token.length() >= 2) {
                    tokens.push_back(toLowerCase(current_token));
                    current_token.clear();
                } else {
                    current_token.clear();
                }
            } else {
                current_token += c;
            }
        }
        
        if (!current_token.empty() && current_token.length() >= 2) {
            tokens.push_back(toLowerCase(current_token));
        }
        
        return tokens;
    }
};

int main() {
    SimpleTokenizer tokenizer;
    string line;
    
    while (getline(cin, line)) {
        if (line.empty()) continue;
        
        vector<string> tokens = tokenizer.tokenize(line);
        
        for (size_t i = 0; i < tokens.size(); i++) {
            cout << tokens[i];
            if (i < tokens.size() - 1) {
                cout << " ";
            }
        }
        cout << endl;
    }
    
    return 0;
}
