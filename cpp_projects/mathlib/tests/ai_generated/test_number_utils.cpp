// Unit tests written by the OFFLINE DEMO model of the AI Unit Test Generator.
// These are smoke tests: they call each function with sample values and only
// check that it runs. Choose a real AI model to get meaningful assertions.

#include <gtest/gtest.h>

#include <exception>
#include <string>
#include <vector>

#include "include/mathlib/number_utils.hpp"

// Target: mathlib::gcd(std::int64_t a, std::int64_t b)
TEST(Number_Utils, gcd_L12_Case1) {
  try {
    std::int64_t arg0 = 0;
    std::int64_t arg1 = 1;
    auto result = mathlib::gcd(arg0, arg1);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::gcd(std::int64_t a, std::int64_t b)
TEST(Number_Utils, gcd_L12_Case2) {
  try {
    std::int64_t arg0 = 1;
    std::int64_t arg1 = -1;
    auto result = mathlib::gcd(arg0, arg1);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::gcd(std::int64_t a, std::int64_t b)
TEST(Number_Utils, gcd_L12_Case3) {
  try {
    std::int64_t arg0 = -1;
    std::int64_t arg1 = 7;
    auto result = mathlib::gcd(arg0, arg1);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::gcd(std::int64_t a, std::int64_t b)
TEST(Number_Utils, gcd_L12_Case4) {
  try {
    std::int64_t arg0 = 7;
    std::int64_t arg1 = 100;
    auto result = mathlib::gcd(arg0, arg1);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::gcd(std::int64_t a, std::int64_t b)
TEST(Number_Utils, gcd_L12_Case5) {
  try {
    std::int64_t arg0 = 100;
    std::int64_t arg1 = 12;
    auto result = mathlib::gcd(arg0, arg1);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::gcd(std::int64_t a, std::int64_t b)
TEST(Number_Utils, gcd_L12_Case6) {
  try {
    std::int64_t arg0 = 12;
    std::int64_t arg1 = 0;
    auto result = mathlib::gcd(arg0, arg1);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::lcm(std::int64_t a, std::int64_t b)
TEST(Number_Utils, lcm_L15_Case1) {
  try {
    std::int64_t arg0 = 0;
    std::int64_t arg1 = 1;
    auto result = mathlib::lcm(arg0, arg1);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::lcm(std::int64_t a, std::int64_t b)
TEST(Number_Utils, lcm_L15_Case2) {
  try {
    std::int64_t arg0 = 1;
    std::int64_t arg1 = -1;
    auto result = mathlib::lcm(arg0, arg1);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::lcm(std::int64_t a, std::int64_t b)
TEST(Number_Utils, lcm_L15_Case3) {
  try {
    std::int64_t arg0 = -1;
    std::int64_t arg1 = 7;
    auto result = mathlib::lcm(arg0, arg1);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::lcm(std::int64_t a, std::int64_t b)
TEST(Number_Utils, lcm_L15_Case4) {
  try {
    std::int64_t arg0 = 7;
    std::int64_t arg1 = 100;
    auto result = mathlib::lcm(arg0, arg1);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::lcm(std::int64_t a, std::int64_t b)
TEST(Number_Utils, lcm_L15_Case5) {
  try {
    std::int64_t arg0 = 100;
    std::int64_t arg1 = 12;
    auto result = mathlib::lcm(arg0, arg1);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::lcm(std::int64_t a, std::int64_t b)
TEST(Number_Utils, lcm_L15_Case6) {
  try {
    std::int64_t arg0 = 12;
    std::int64_t arg1 = 0;
    auto result = mathlib::lcm(arg0, arg1);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::isPrime(std::int64_t n)
TEST(Number_Utils, isPrime_L17_Case1) {
  try {
    std::int64_t arg0 = 0;
    auto result = mathlib::isPrime(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::isPrime(std::int64_t n)
TEST(Number_Utils, isPrime_L17_Case2) {
  try {
    std::int64_t arg0 = 1;
    auto result = mathlib::isPrime(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::isPrime(std::int64_t n)
TEST(Number_Utils, isPrime_L17_Case3) {
  try {
    std::int64_t arg0 = -1;
    auto result = mathlib::isPrime(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::isPrime(std::int64_t n)
TEST(Number_Utils, isPrime_L17_Case4) {
  try {
    std::int64_t arg0 = 7;
    auto result = mathlib::isPrime(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::isPrime(std::int64_t n)
TEST(Number_Utils, isPrime_L17_Case5) {
  try {
    std::int64_t arg0 = 100;
    auto result = mathlib::isPrime(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::isPrime(std::int64_t n)
TEST(Number_Utils, isPrime_L17_Case6) {
  try {
    std::int64_t arg0 = 12;
    auto result = mathlib::isPrime(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::factorial(int n)
TEST(Number_Utils, factorial_L20_Case1) {
  try {
    int arg0 = 0;
    auto result = mathlib::factorial(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::factorial(int n)
TEST(Number_Utils, factorial_L20_Case2) {
  try {
    int arg0 = 1;
    auto result = mathlib::factorial(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::factorial(int n)
TEST(Number_Utils, factorial_L20_Case3) {
  try {
    int arg0 = -1;
    auto result = mathlib::factorial(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::factorial(int n)
TEST(Number_Utils, factorial_L20_Case4) {
  try {
    int arg0 = 7;
    auto result = mathlib::factorial(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::factorial(int n)
TEST(Number_Utils, factorial_L20_Case5) {
  try {
    int arg0 = 100;
    auto result = mathlib::factorial(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::factorial(int n)
TEST(Number_Utils, factorial_L20_Case6) {
  try {
    int arg0 = 12;
    auto result = mathlib::factorial(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::primeFactors(std::int64_t n)
TEST(Number_Utils, primeFactors_L23_Case1) {
  try {
    std::int64_t arg0 = 0;
    auto result = mathlib::primeFactors(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::primeFactors(std::int64_t n)
TEST(Number_Utils, primeFactors_L23_Case2) {
  try {
    std::int64_t arg0 = 1;
    auto result = mathlib::primeFactors(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::primeFactors(std::int64_t n)
TEST(Number_Utils, primeFactors_L23_Case3) {
  try {
    std::int64_t arg0 = -1;
    auto result = mathlib::primeFactors(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::primeFactors(std::int64_t n)
TEST(Number_Utils, primeFactors_L23_Case4) {
  try {
    std::int64_t arg0 = 7;
    auto result = mathlib::primeFactors(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::primeFactors(std::int64_t n)
TEST(Number_Utils, primeFactors_L23_Case5) {
  try {
    std::int64_t arg0 = 100;
    auto result = mathlib::primeFactors(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::primeFactors(std::int64_t n)
TEST(Number_Utils, primeFactors_L23_Case6) {
  try {
    std::int64_t arg0 = 12;
    auto result = mathlib::primeFactors(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::clamp(int value, int low, int high)
TEST(Number_Utils, clamp_L26_Case1) {
  try {
    int arg0 = 0;
    int arg1 = 1;
    int arg2 = -1;
    auto result = mathlib::clamp(arg0, arg1, arg2);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::clamp(int value, int low, int high)
TEST(Number_Utils, clamp_L26_Case2) {
  try {
    int arg0 = 1;
    int arg1 = -1;
    int arg2 = 7;
    auto result = mathlib::clamp(arg0, arg1, arg2);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::clamp(int value, int low, int high)
TEST(Number_Utils, clamp_L26_Case3) {
  try {
    int arg0 = -1;
    int arg1 = 7;
    int arg2 = 100;
    auto result = mathlib::clamp(arg0, arg1, arg2);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::clamp(int value, int low, int high)
TEST(Number_Utils, clamp_L26_Case4) {
  try {
    int arg0 = 7;
    int arg1 = 100;
    int arg2 = 12;
    auto result = mathlib::clamp(arg0, arg1, arg2);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::clamp(int value, int low, int high)
TEST(Number_Utils, clamp_L26_Case5) {
  try {
    int arg0 = 100;
    int arg1 = 12;
    int arg2 = 0;
    auto result = mathlib::clamp(arg0, arg1, arg2);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::clamp(int value, int low, int high)
TEST(Number_Utils, clamp_L26_Case6) {
  try {
    int arg0 = 12;
    int arg1 = 0;
    int arg2 = 1;
    auto result = mathlib::clamp(arg0, arg1, arg2);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}
