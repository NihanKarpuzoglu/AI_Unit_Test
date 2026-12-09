// File:    number_utils.hpp
// Project: mathlib
// Purpose: Free integer helper functions.
#pragma once

#include <cstdint>
#include <vector>

namespace mathlib {

// Greatest common divisor, always >= 0. gcd(0, 0) == 0.
std::int64_t gcd(std::int64_t a, std::int64_t b);

// Least common multiple, always >= 0. Returns 0 if either argument is 0.
std::int64_t lcm(std::int64_t a, std::int64_t b);

bool isPrime(std::int64_t n);

// n! for 0 <= n <= 20. Throws std::out_of_range otherwise.
std::uint64_t factorial(int n);

// Prime factors in ascending order, e.g. 12 -> {2, 2, 3}. Empty for n < 2.
std::vector<std::int64_t> primeFactors(std::int64_t n);

// Clamps value into [low, high]. Throws std::invalid_argument if low > high.
int clamp(int value, int low, int high);

}  // namespace mathlib
