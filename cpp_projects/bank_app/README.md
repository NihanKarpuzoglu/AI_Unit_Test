# bank_app

A small C++17 console application for trying the AI Unit Test Generator. It has no dependencies.

| File | Contents |
| --- | --- |
| `include/account.hpp` | `Account` class (deposit, withdraw, freeze) and `formatCents` |
| `include/bank.hpp` | `Bank` class (open/close accounts, transfer, totals) |
| `include/command_parser.hpp` | `tokenize`, `parseAmount`, `executeCommand` |
| `src/main.cpp` | interactive loop (left out by the test generator because it has `main()`) |

Build and run:

```bash
cmake -S . -B build && cmake --build build
./build/bank_app
```

Example session:

```
> open a1 alice 100
> open b1 bob
> transfer a1 b1 25.50
> balance b1
b1 (bob) 25.50
> total
total 100.00 in 2 accounts
```
