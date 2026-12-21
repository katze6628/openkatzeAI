# C++ quick reference

A concise reference for modern C++ (C++17/20). Builds on C. For depth, add a docs folder (e.g. cppreference offline) as a source.

## Basics
- `#include <iostream>` then `std::cout << "hi" << x << "\n";`, input `std::cin >> x;`.
- `auto x = 5;` deduces the type. `const`, `constexpr` (compile-time), references `int& r = x;`.
- Range-for: `for (auto& e : container) ...` (use `const auto&` to avoid copies).
- Namespaces: `std::`. A local `using namespace std;` is fine in a .cpp but avoid it in headers.

## RAII and memory (prefer over new/delete)
- **RAII**: resources are owned by objects and freed in destructors. Rarely write raw `new`/`delete`.
- Smart pointers (`<memory>`): `std::unique_ptr<T> p = std::make_unique<T>(args);` (sole owner), `std::shared_ptr<T>` (ref-counted), `std::weak_ptr` (non-owning). They free automatically.
- Rule of zero: let the compiler generate special members; if you manage a resource, follow the rule of five (destructor, copy ctor/assign, move ctor/assign).

## Strings and containers (STL)
- `std::string s = "hi"; s += "!"; s.size(); s.substr(1,2); s.find("i"); std::stoi("3"); std::to_string(3);`.
- `std::vector<int> v{1,2,3}; v.push_back(4); v.size(); v[i]; v.at(i); for (auto x : v)`. Reserve with `v.reserve(n)`.
- `std::map<K,V>` (ordered), `std::unordered_map<K,V>` (hash, faster average). `m[k]`, `m.count(k)`, `m.find(k) != m.end()`, `m.emplace(k,v)`.
- `std::set`/`std::unordered_set`, `std::array<int,N>`, `std::pair`, `std::tuple`, `std::optional<T>`, `std::variant`.

## Algorithms (`<algorithm>`, `<numeric>`)
- `std::sort(v.begin(), v.end())`, with comparator `std::sort(b, e, [](auto a, auto b){ return a>b; })`.
- `std::find`, `std::count`, `std::accumulate(b,e,0)`, `std::transform`, `std::for_each`, `std::max_element`, `std::any_of`.
- Ranges (C++20): `std::ranges::sort(v); v | std::views::filter(pred)`.

## Functions, lambdas, templates
- Lambdas: `auto f = [capture](int x) { return x+1; };`. Capture by value `[=]`, by reference `[&]`, specific `[x, &y]`.
- Templates: `template<typename T> T max(T a, T b){ return a>b?a:b; }`. `template<class T> class Box { ... };`.
- Overloading and default args supported. `constexpr` functions run at compile time.

## Classes
- `class C { public: C(int x): x_(x) {} int get() const { return x_; } private: int x_; };`.
- Member init list `: x_(x)` is preferred over assignment in the body.
- `virtual` for polymorphism; give base classes a `virtual ~Base()`. `override` and `final` keywords. Pure virtual `= 0` makes an abstract class.
- Move semantics: `std::move(x)` casts to an rvalue so resources can be stolen; implement move ctor/assign for owning types.

## Error handling
- Exceptions: `throw std::runtime_error("msg");` / `try { } catch (const std::exception& e) { e.what(); }`.
- `std::optional<T>` for "maybe a value"; `std::expected<T,E>` (C++23) or error codes for expected failures.

## Compiling
- `g++ -std=c++20 -Wall -Wextra -O2 main.cpp -o app` (or `clang++`). `-g` for debug, `-fsanitize=address,undefined` to catch bugs.
- Build systems: CMake (`cmake -B build && cmake --build build`) or Make. Format with `clang-format`, lint with `clang-tidy`.

## Common pitfalls
- Dangling references/iterators after a container reallocates (e.g. `push_back` can invalidate `vector` iterators/pointers).
- Copying large objects by value in loops — take `const auto&`.
- Forgetting `virtual ~Base()` on a polymorphic base → undefined behaviour on delete.
- Object slicing when passing derived objects by value as a base. Prefer references/pointers.
- Narrowing conversions; prefer brace-init `{}` which warns on narrowing.
