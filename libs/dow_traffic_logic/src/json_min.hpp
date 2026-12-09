#pragma once

// Minimal JSON reader for the road-graph fixture subset. Not a platform API.

#include <cctype>
#include <cstdlib>
#include <map>
#include <string>
#include <utility>
#include <vector>

namespace dow::json {

struct Value {
  enum class Kind { Null, Bool, Number, String, Array, Object };
  Kind kind = Kind::Null;
  bool b = false;
  double n = 0;
  std::string s;
  std::vector<Value> a;
  std::map<std::string, Value> o;

  const Value* find(const std::string& key) const {
    const auto it = o.find(key);
    return it == o.end() ? nullptr : &it->second;
  }
};

class Parser {
 public:
  explicit Parser(std::string text) : text_(std::move(text)) {}

  bool parse(Value& out, std::string& error) {
    skip();
    if (!parse_value(out, error)) {
      return false;
    }
    skip();
    if (i_ != text_.size()) {
      error = "trailing data";
      return false;
    }
    return true;
  }

 private:
  void skip() {
    while (i_ < text_.size() && std::isspace(static_cast<unsigned char>(text_[i_]))) {
      ++i_;
    }
  }

  bool parse_value(Value& out, std::string& error) {
    skip();
    if (i_ >= text_.size()) {
      error = "unexpected end";
      return false;
    }
    const char c = text_[i_];
    if (c == 'n') {
      return literal("null", out, error);
    }
    if (c == 't' || c == 'f') {
      return literal(c == 't' ? "true" : "false", out, error);
    }
    if (c == '"') {
      return parse_string(out, error);
    }
    if (c == '-' || std::isdigit(static_cast<unsigned char>(c))) {
      return parse_number(out, error);
    }
    if (c == '[') {
      return parse_array(out, error);
    }
    if (c == '{') {
      return parse_object(out, error);
    }
    error = "bad value";
    return false;
  }

  bool literal(const char* word, Value& out, std::string& error) {
    const std::string w(word);
    if (text_.compare(i_, w.size(), w) != 0) {
      error = "bad literal";
      return false;
    }
    i_ += w.size();
    if (w == "null") {
      out = Value{};
    } else {
      out.kind = Value::Kind::Bool;
      out.b = w == "true";
    }
    return true;
  }

  bool parse_string(Value& out, std::string& error) {
    ++i_;
    std::string s;
    while (i_ < text_.size()) {
      const char c = text_[i_++];
      if (c == '"') {
        out.kind = Value::Kind::String;
        out.s = std::move(s);
        return true;
      }
      if (c == '\\') {
        if (i_ >= text_.size()) {
          error = "bad escape";
          return false;
        }
        const char e = text_[i_++];
        if (e == '"' || e == '\\' || e == '/') {
          s.push_back(e);
        } else if (e == 'n') {
          s.push_back('\n');
        } else if (e == 't') {
          s.push_back('\t');
        } else {
          error = "unsupported escape";
          return false;
        }
      } else {
        s.push_back(c);
      }
    }
    error = "unterminated string";
    return false;
  }

  bool parse_number(Value& out, std::string& error) {
    const std::size_t start = i_;
    if (text_[i_] == '-') {
      ++i_;
    }
    while (i_ < text_.size() && std::isdigit(static_cast<unsigned char>(text_[i_]))) {
      ++i_;
    }
    if (i_ < text_.size() && text_[i_] == '.') {
      ++i_;
      while (i_ < text_.size() && std::isdigit(static_cast<unsigned char>(text_[i_]))) {
        ++i_;
      }
    }
    if (i_ < text_.size() && (text_[i_] == 'e' || text_[i_] == 'E')) {
      ++i_;
      if (i_ < text_.size() && (text_[i_] == '+' || text_[i_] == '-')) {
        ++i_;
      }
      while (i_ < text_.size() && std::isdigit(static_cast<unsigned char>(text_[i_]))) {
        ++i_;
      }
    }
    const std::string token = text_.substr(start, i_ - start);
    char* end = nullptr;
    out.kind = Value::Kind::Number;
    out.n = std::strtod(token.c_str(), &end);
    if (end == token.c_str()) {
      error = "bad number";
      return false;
    }
    return true;
  }

  bool parse_array(Value& out, std::string& error) {
    ++i_;
    out.kind = Value::Kind::Array;
    skip();
    if (i_ < text_.size() && text_[i_] == ']') {
      ++i_;
      return true;
    }
    while (i_ < text_.size()) {
      Value item;
      if (!parse_value(item, error)) {
        return false;
      }
      out.a.push_back(std::move(item));
      skip();
      if (i_ < text_.size() && text_[i_] == ',') {
        ++i_;
        continue;
      }
      if (i_ < text_.size() && text_[i_] == ']') {
        ++i_;
        return true;
      }
      error = "bad array";
      return false;
    }
    error = "unterminated array";
    return false;
  }

  bool parse_object(Value& out, std::string& error) {
    ++i_;
    out.kind = Value::Kind::Object;
    skip();
    if (i_ < text_.size() && text_[i_] == '}') {
      ++i_;
      return true;
    }
    while (i_ < text_.size()) {
      Value key;
      if (!parse_string(key, error)) {
        return false;
      }
      skip();
      if (i_ >= text_.size() || text_[i_] != ':') {
        error = "expected colon";
        return false;
      }
      ++i_;
      Value item;
      if (!parse_value(item, error)) {
        return false;
      }
      out.o.emplace(key.s, std::move(item));
      skip();
      if (i_ < text_.size() && text_[i_] == ',') {
        ++i_;
        skip();
        continue;
      }
      if (i_ < text_.size() && text_[i_] == '}') {
        ++i_;
        return true;
      }
      error = "bad object";
      return false;
    }
    error = "unterminated object";
    return false;
  }

  std::string text_;
  std::size_t i_ = 0;
};

}  // namespace dow::json
