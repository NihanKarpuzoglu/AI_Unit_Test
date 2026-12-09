// File:    number_utils.cpp
// Project: mathlib
// Purpose: Implementation of the integer helper functions.
#include "mathlib/number_utils.hpp"

#include <stdexcept>

namespace mathlib {

std::int64_t gcd(std::int64_t a, std::int64_t b) {
    if (a < 0) a = -a;
    if (b < 0) b = -b;
    while (b != 0) {
        std::int64_t t = a % b;
        a = b;
        b = t;
    }
    return a;
}

std::int64_t lcm(std::int64_t a, std::int64_t b) {
    if (a == 0 || b == 0) {
        return 0;
    }
    std::int64_t result = (a / gcd(a, b)) * b;
    return result < 0 ? -result : result;
}

bool isPrime(std::int64_t n) {
    if (n < 2) return false;
    if (n < 4) return true;
    if (n % 2 == 0 || n % 3 == 0) return false;
    for (std::int64_t i = 5; i * i <= n; i += 6) {
        if (n % i == 0 || n % (i + 2) == 0) {
            return false;
        }
    }
    return true;
}

std::uint64_t factorial(int n) {
    if (n < 0 || n > 20) {
        throw std::out_of_range("factorial argument must be in [0, 20]");
    }
    std::uint64_t result = 1;
    for (int i = 2; i <= n; ++i) {
        result *= static_cast<std::uint64_t>(i);
    }
    return result;
}

std::vector<std::int64_t> primeFactors(std::int64_t n) {
    std::vector<std::int64_t> factors;
    if (n < 2) {
        return factors;
    }
    for (std::int64_t p = 2; p * p <= n; ++p) {
        while (n % p == 0) {
            factors.push_back(p);
            n /= p;
        }
    }
    if (n > 1) {
        factors.push_back(n);
    }
    return factors;
}

int clamp(int value, int low, int high) {
    if (low > high) {
        throw std::invalid_argument("low must not be greater than high");
    }
    if (value < low) return low;
    if (value > high) return high;
    return value;
}

}  // namespace mathlib
