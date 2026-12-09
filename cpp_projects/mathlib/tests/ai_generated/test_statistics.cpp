// Unit tests written by the OFFLINE DEMO model of the AI Unit Test Generator.
// These are smoke tests: they call each function with sample values and only
// check that it runs. Choose a real AI model to get meaningful assertions.

#include <gtest/gtest.h>

#include <exception>
#include <string>
#include <vector>

#include "include/mathlib/statistics.hpp"

// Target: mathlib::mean(const std::vector<double>& values)
TEST(Statistics, mean_L11_Case1) {
  try {
    std::vector<double> arg0 = {};
    auto result = mathlib::mean(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::mean(const std::vector<double>& values)
TEST(Statistics, mean_L11_Case2) {
  try {
    std::vector<double> arg0 = {1.5};
    auto result = mathlib::mean(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::mean(const std::vector<double>& values)
TEST(Statistics, mean_L11_Case3) {
  try {
    std::vector<double> arg0 = {-2.5, 10.0};
    auto result = mathlib::mean(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::mean(const std::vector<double>& values)
TEST(Statistics, mean_L11_Case4) {
  try {
    std::vector<double> arg0 = {10.0, 150.0, 50.0};
    auto result = mathlib::mean(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::mean(const std::vector<double>& values)
TEST(Statistics, mean_L11_Case5) {
  try {
    std::vector<double> arg0 = {};
    auto result = mathlib::mean(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::mean(const std::vector<double>& values)
TEST(Statistics, mean_L11_Case6) {
  try {
    std::vector<double> arg0 = {50.0};
    auto result = mathlib::mean(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::median(std::vector<double> values)
TEST(Statistics, median_L12_Case1) {
  try {
    std::vector<double> arg0 = {};
    auto result = mathlib::median(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::median(std::vector<double> values)
TEST(Statistics, median_L12_Case2) {
  try {
    std::vector<double> arg0 = {1.5};
    auto result = mathlib::median(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::median(std::vector<double> values)
TEST(Statistics, median_L12_Case3) {
  try {
    std::vector<double> arg0 = {-2.5, 10.0};
    auto result = mathlib::median(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::median(std::vector<double> values)
TEST(Statistics, median_L12_Case4) {
  try {
    std::vector<double> arg0 = {10.0, 150.0, 50.0};
    auto result = mathlib::median(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::median(std::vector<double> values)
TEST(Statistics, median_L12_Case5) {
  try {
    std::vector<double> arg0 = {};
    auto result = mathlib::median(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::median(std::vector<double> values)
TEST(Statistics, median_L12_Case6) {
  try {
    std::vector<double> arg0 = {50.0};
    auto result = mathlib::median(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::variance(const std::vector<double>& values)
TEST(Statistics, variance_L14_Case1) {
  try {
    std::vector<double> arg0 = {};
    auto result = mathlib::variance(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::variance(const std::vector<double>& values)
TEST(Statistics, variance_L14_Case2) {
  try {
    std::vector<double> arg0 = {1.5};
    auto result = mathlib::variance(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::variance(const std::vector<double>& values)
TEST(Statistics, variance_L14_Case3) {
  try {
    std::vector<double> arg0 = {-2.5, 10.0};
    auto result = mathlib::variance(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::variance(const std::vector<double>& values)
TEST(Statistics, variance_L14_Case4) {
  try {
    std::vector<double> arg0 = {10.0, 150.0, 50.0};
    auto result = mathlib::variance(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::variance(const std::vector<double>& values)
TEST(Statistics, variance_L14_Case5) {
  try {
    std::vector<double> arg0 = {};
    auto result = mathlib::variance(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::variance(const std::vector<double>& values)
TEST(Statistics, variance_L14_Case6) {
  try {
    std::vector<double> arg0 = {50.0};
    auto result = mathlib::variance(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::standardDeviation(const std::vector<double>& values)
TEST(Statistics, standardDeviation_L15_Case1) {
  try {
    std::vector<double> arg0 = {};
    auto result = mathlib::standardDeviation(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::standardDeviation(const std::vector<double>& values)
TEST(Statistics, standardDeviation_L15_Case2) {
  try {
    std::vector<double> arg0 = {1.5};
    auto result = mathlib::standardDeviation(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::standardDeviation(const std::vector<double>& values)
TEST(Statistics, standardDeviation_L15_Case3) {
  try {
    std::vector<double> arg0 = {-2.5, 10.0};
    auto result = mathlib::standardDeviation(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::standardDeviation(const std::vector<double>& values)
TEST(Statistics, standardDeviation_L15_Case4) {
  try {
    std::vector<double> arg0 = {10.0, 150.0, 50.0};
    auto result = mathlib::standardDeviation(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::standardDeviation(const std::vector<double>& values)
TEST(Statistics, standardDeviation_L15_Case5) {
  try {
    std::vector<double> arg0 = {};
    auto result = mathlib::standardDeviation(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::standardDeviation(const std::vector<double>& values)
TEST(Statistics, standardDeviation_L15_Case6) {
  try {
    std::vector<double> arg0 = {50.0};
    auto result = mathlib::standardDeviation(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::minValue(const std::vector<double>& values)
TEST(Statistics, minValue_L16_Case1) {
  try {
    std::vector<double> arg0 = {};
    auto result = mathlib::minValue(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::minValue(const std::vector<double>& values)
TEST(Statistics, minValue_L16_Case2) {
  try {
    std::vector<double> arg0 = {1.5};
    auto result = mathlib::minValue(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::minValue(const std::vector<double>& values)
TEST(Statistics, minValue_L16_Case3) {
  try {
    std::vector<double> arg0 = {-2.5, 10.0};
    auto result = mathlib::minValue(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::minValue(const std::vector<double>& values)
TEST(Statistics, minValue_L16_Case4) {
  try {
    std::vector<double> arg0 = {10.0, 150.0, 50.0};
    auto result = mathlib::minValue(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::minValue(const std::vector<double>& values)
TEST(Statistics, minValue_L16_Case5) {
  try {
    std::vector<double> arg0 = {};
    auto result = mathlib::minValue(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::minValue(const std::vector<double>& values)
TEST(Statistics, minValue_L16_Case6) {
  try {
    std::vector<double> arg0 = {50.0};
    auto result = mathlib::minValue(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::maxValue(const std::vector<double>& values)
TEST(Statistics, maxValue_L17_Case1) {
  try {
    std::vector<double> arg0 = {};
    auto result = mathlib::maxValue(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::maxValue(const std::vector<double>& values)
TEST(Statistics, maxValue_L17_Case2) {
  try {
    std::vector<double> arg0 = {1.5};
    auto result = mathlib::maxValue(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::maxValue(const std::vector<double>& values)
TEST(Statistics, maxValue_L17_Case3) {
  try {
    std::vector<double> arg0 = {-2.5, 10.0};
    auto result = mathlib::maxValue(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::maxValue(const std::vector<double>& values)
TEST(Statistics, maxValue_L17_Case4) {
  try {
    std::vector<double> arg0 = {10.0, 150.0, 50.0};
    auto result = mathlib::maxValue(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::maxValue(const std::vector<double>& values)
TEST(Statistics, maxValue_L17_Case5) {
  try {
    std::vector<double> arg0 = {};
    auto result = mathlib::maxValue(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::maxValue(const std::vector<double>& values)
TEST(Statistics, maxValue_L17_Case6) {
  try {
    std::vector<double> arg0 = {50.0};
    auto result = mathlib::maxValue(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}
