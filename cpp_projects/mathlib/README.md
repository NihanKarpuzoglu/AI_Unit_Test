# mathlib

A small C++17 static library for trying the AI Unit Test Generator. It has no dependencies.

| Header | Contents |
| --- | --- |
| `include/mathlib/fraction.hpp` | `Fraction` class: arithmetic, comparison, `toString`, `parse` |
| `include/mathlib/number_utils.hpp` | `gcd`, `lcm`, `isPrime`, `factorial`, `primeFactors`, `clamp` |
| `include/mathlib/statistics.hpp` | `mean`, `median`, `variance`, `standardDeviation`, `minValue`, `maxValue` |

Build:

```bash
cmake -S . -B build && cmake --build build
```
