# C quick reference

A concise reference for C (C11/C17). For depth, add a docs folder (e.g. a local copy of cppreference) as a source.

## Types
- Integers: `char`, `short`, `int`, `long`, `long long`, plus `unsigned` versions. Fixed width in `<stdint.h>`: `int32_t`, `uint64_t`, `size_t` (for sizes/indices), `ptrdiff_t`.
- Floating: `float`, `double`, `long double`. Boolean: `#include <stdbool.h>` then `bool`, `true`, `false`.
- `sizeof(x)` gives size in bytes (type `size_t`). Use `%zu` to print `size_t`.

## Pointers and memory
- `int x = 5; int *p = &x; *p = 6;` — `&` address-of, `*` dereference.
- Arrays decay to pointers: `void f(int *a, size_t n)`. `a[i]` is `*(a+i)`.
- Heap: `int *a = malloc(n * sizeof *a); if (!a) { /* handle */ } ... free(a);`. `calloc(n, size)` zero-inits. `realloc(p, newsize)`.
- **Always** check malloc for NULL, free exactly once, and set freed pointers to NULL. Never use memory after free (use-after-free) or read past the end (buffer overflow).

## Strings
- C strings are `char` arrays ending in `'\0'`. `<string.h>`: `strlen`, `strcpy`/`strncpy`, `strcmp`, `strcat`/`strncat`, `memcpy`, `memmove`, `memset`.
- Prefer the bounded `strncpy`/`snprintf` to avoid overflow. `snprintf(buf, sizeof buf, "%d", n)`.

## I/O (`<stdio.h>`)
- `printf("%d %s %f\n", i, s, d);` — `%d` int, `%u` unsigned, `%ld` long, `%zu` size_t, `%f` double, `%s` string, `%p` pointer, `%x` hex, `%c` char.
- `scanf("%d", &i);` (check return value = items read). Safer line input: `fgets(buf, sizeof buf, stdin)`.
- Files: `FILE *f = fopen("p","r"); if (!f) ...; fgets/fread/fwrite; fclose(f);`.

## Control flow and functions
- `if/else`, `for (int i=0;i<n;i++)`, `while`, `do..while`, `switch(x){ case 1: ...; break; default: ... }`.
- Functions: `int add(int a, int b) { return a+b; }`. Declare prototypes in a `.h` header.
- `const` for read-only, `static` for file/function-local linkage/lifetime, `extern` to reference a global defined elsewhere.

## Structs, unions, enums
- `struct Point { int x, y; };` → `struct Point p = {1, 2}; p.x; ptr->x;`.
- `typedef struct { int x; } Point;` to drop the `struct` keyword.
- `enum Color { RED, GREEN=5, BLUE };`. `union` shares storage.

## Preprocessor
- `#include <stdio.h>` (system) / `#include "my.h"` (local). `#define MAX 100`. `#define SQ(x) ((x)*(x))` — parenthesize macro args.
- Header guards: `#ifndef MY_H` / `#define MY_H` / ... / `#endif`.

## Compiling (gcc/clang)
- `gcc -Wall -Wextra -O2 -std=c17 main.c -o app`. Add `-g` for debugging, `-fsanitize=address,undefined` to catch memory/UB bugs at runtime.
- Multiple files: `gcc -c a.c` → `a.o`, then `gcc a.o b.o -o app`. Link libs with `-lm` (math), `-lpthread`.
- Debug with `gdb ./app`; check leaks with `valgrind ./app`.

## Common pitfalls (undefined behaviour)
- Reading uninitialised variables; dereferencing NULL or dangling pointers; out-of-bounds array access; integer overflow of signed types; returning a pointer to a local variable; forgetting `break` in `switch`; comparing strings with `==` instead of `strcmp`.
- `=` is assignment, `==` is comparison. Enable warnings (`-Wall -Wextra`) and treat them as errors.
