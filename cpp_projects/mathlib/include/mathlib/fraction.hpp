// File:    fraction.hpp
// Project: mathlib
// Purpose: Exact rational number type with arithmetic and comparison.
#pragma once

#include <cstdint>
#include <string>

namespace mathlib {

class Fraction {
public:
    // Creates numerator/denominator, always stored reduced with a positive
    // denominator. Throws std::invalid_argument if denominator is zero.
    Fraction(std::int64_t numerator = 0, std::int64_t denominator = 1);

    std::int64_t numerator() const { return num_; }
    std::int64_t denominator() const { return den_; }

    Fraction operator+(const Fraction& other) const;
    Fraction operator-(const Fraction& other) const;
    Fraction operator*(const Fraction& other) const;
    // Throws std::domain_error when dividing by zero.
    Fraction operator/(const Fraction& other) const;
    Fraction operator-() const;

    bool operator==(const Fraction& other) const;
    bool operator!=(const Fraction& other) const;
    bool operator<(const Fraction& other) const;

    double toDouble() const;
    // "3/4", or "2" when the denominator is 1.
    std::string toString() const;
    // Parses "a/b" or "a". Throws std::invalid_argument on bad input.
    static Fraction parse(const std::string& text);

private:
    void normalize();

    std::int64_t num_;
    std::int64_t den_;
};

}  // namespace mathlib
