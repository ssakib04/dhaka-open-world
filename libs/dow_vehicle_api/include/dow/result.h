#pragma once

#include <utility>
#include <variant>

namespace dow {

// No exceptions in libs (coding standards). Ok and err are the only constructors.
template <typename T, typename E>
class Result {
 public:
  static Result ok(T value) {
    Result out;
    out.data_ = std::move(value);
    return out;
  }

  static Result err(E error) {
    Result out;
    out.data_ = std::move(error);
    return out;
  }

  bool ok() const { return std::holds_alternative<T>(data_); }

  const T& value() const { return std::get<T>(data_); }

  const E& error() const { return std::get<E>(data_); }

 private:
  Result() : data_(T{}) {}

  std::variant<T, E> data_;
};

}  // namespace dow
