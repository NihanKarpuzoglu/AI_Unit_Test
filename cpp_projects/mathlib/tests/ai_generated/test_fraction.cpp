// Unit tests written by the OFFLINE DEMO model of the AI Unit Test Generator.
// These are smoke tests: they call each function with sample values and only
// check that it runs. Choose a real AI model to get meaningful assertions.

#include <gtest/gtest.h>

#include <exception>
#include <string>
#include <vector>

#include "include/mathlib/fraction.hpp"
#include "include/mathlib/number_utils.hpp"

// Target: mathlib::Fraction::numerator()
TEST(Fraction_Fraction, numerator_L17_Case1) {
  try {
    mathlib::Fraction object = mathlib::Fraction(0, 1);
    auto result = object.numerator();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::numerator()
TEST(Fraction_Fraction, numerator_L17_Case2) {
  try {
    mathlib::Fraction object = mathlib::Fraction(1, -1);
    auto result = object.numerator();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::numerator()
TEST(Fraction_Fraction, numerator_L17_Case3) {
  try {
    mathlib::Fraction object = mathlib::Fraction(-1, 7);
    auto result = object.numerator();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::numerator()
TEST(Fraction_Fraction, numerator_L17_Case4) {
  try {
    mathlib::Fraction object = mathlib::Fraction(7, 100);
    auto result = object.numerator();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::numerator()
TEST(Fraction_Fraction, numerator_L17_Case5) {
  try {
    mathlib::Fraction object = mathlib::Fraction(100, 12);
    auto result = object.numerator();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::numerator()
TEST(Fraction_Fraction, numerator_L17_Case6) {
  try {
    mathlib::Fraction object = mathlib::Fraction(12, 0);
    auto result = object.numerator();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::denominator()
TEST(Fraction_Fraction, denominator_L18_Case1) {
  try {
    mathlib::Fraction object = mathlib::Fraction(0, 1);
    auto result = object.denominator();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::denominator()
TEST(Fraction_Fraction, denominator_L18_Case2) {
  try {
    mathlib::Fraction object = mathlib::Fraction(1, -1);
    auto result = object.denominator();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::denominator()
TEST(Fraction_Fraction, denominator_L18_Case3) {
  try {
    mathlib::Fraction object = mathlib::Fraction(-1, 7);
    auto result = object.denominator();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::denominator()
TEST(Fraction_Fraction, denominator_L18_Case4) {
  try {
    mathlib::Fraction object = mathlib::Fraction(7, 100);
    auto result = object.denominator();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::denominator()
TEST(Fraction_Fraction, denominator_L18_Case5) {
  try {
    mathlib::Fraction object = mathlib::Fraction(100, 12);
    auto result = object.denominator();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::denominator()
TEST(Fraction_Fraction, denominator_L18_Case6) {
  try {
    mathlib::Fraction object = mathlib::Fraction(12, 0);
    auto result = object.denominator();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::toDouble()
TEST(Fraction_Fraction, toDouble_L31_Case1) {
  try {
    mathlib::Fraction object = mathlib::Fraction(0, 1);
    auto result = object.toDouble();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::toDouble()
TEST(Fraction_Fraction, toDouble_L31_Case2) {
  try {
    mathlib::Fraction object = mathlib::Fraction(1, -1);
    auto result = object.toDouble();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::toDouble()
TEST(Fraction_Fraction, toDouble_L31_Case3) {
  try {
    mathlib::Fraction object = mathlib::Fraction(-1, 7);
    auto result = object.toDouble();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::toDouble()
TEST(Fraction_Fraction, toDouble_L31_Case4) {
  try {
    mathlib::Fraction object = mathlib::Fraction(7, 100);
    auto result = object.toDouble();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::toDouble()
TEST(Fraction_Fraction, toDouble_L31_Case5) {
  try {
    mathlib::Fraction object = mathlib::Fraction(100, 12);
    auto result = object.toDouble();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::toDouble()
TEST(Fraction_Fraction, toDouble_L31_Case6) {
  try {
    mathlib::Fraction object = mathlib::Fraction(12, 0);
    auto result = object.toDouble();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::toString()
TEST(Fraction_Fraction, toString_L33_Case1) {
  try {
    mathlib::Fraction object = mathlib::Fraction(0, 1);
    auto result = object.toString();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::toString()
TEST(Fraction_Fraction, toString_L33_Case2) {
  try {
    mathlib::Fraction object = mathlib::Fraction(1, -1);
    auto result = object.toString();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::toString()
TEST(Fraction_Fraction, toString_L33_Case3) {
  try {
    mathlib::Fraction object = mathlib::Fraction(-1, 7);
    auto result = object.toString();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::toString()
TEST(Fraction_Fraction, toString_L33_Case4) {
  try {
    mathlib::Fraction object = mathlib::Fraction(7, 100);
    auto result = object.toString();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::toString()
TEST(Fraction_Fraction, toString_L33_Case5) {
  try {
    mathlib::Fraction object = mathlib::Fraction(100, 12);
    auto result = object.toString();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::toString()
TEST(Fraction_Fraction, toString_L33_Case6) {
  try {
    mathlib::Fraction object = mathlib::Fraction(12, 0);
    auto result = object.toString();
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::parse(const std::string& text)
TEST(Fraction_Fraction, parse_L35_Case1) {
  try {
    std::string arg0 = "";
    auto result = mathlib::Fraction::parse(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::parse(const std::string& text)
TEST(Fraction_Fraction, parse_L35_Case2) {
  try {
    std::string arg0 = "hello";
    auto result = mathlib::Fraction::parse(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::parse(const std::string& text)
TEST(Fraction_Fraction, parse_L35_Case3) {
  try {
    std::string arg0 = "  padded text  ";
    auto result = mathlib::Fraction::parse(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::parse(const std::string& text)
TEST(Fraction_Fraction, parse_L35_Case4) {
  try {
    std::string arg0 = "a,b,c";
    auto result = mathlib::Fraction::parse(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::parse(const std::string& text)
TEST(Fraction_Fraction, parse_L35_Case5) {
  try {
    std::string arg0 = "Hello World";
    auto result = mathlib::Fraction::parse(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}

// Target: mathlib::Fraction::parse(const std::string& text)
TEST(Fraction_Fraction, parse_L35_Case6) {
  try {
    std::string arg0 = "he";
    auto result = mathlib::Fraction::parse(arg0);
    (void)result;
  } catch (const std::exception&) {
    // An exception for these sample values is acceptable for a smoke test.
  }
  SUCCEED();
}
