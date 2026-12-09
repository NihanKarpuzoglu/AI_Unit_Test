// File:    fraction.cpp
// Project: mathlib
// Purpose: Implementation of mathlib::Fraction.
#include "mathlib/fraction.hpp"

#include "mathlib/number_utils.hpp"

#include <stdexcept>

namespace mathlib {

Fraction::Fraction(std::int64_t numerator, std::int64_t denominator)
    : num_(numerator), den_(denominator) {
    if (den_ == 0) {
        throw std::invalid_argument("denominator must not be zero");
    }
    normalize();
}

void Fraction::normalize() {
    if (den_ < 0) {
        num_ = -num_;
        den_ = -den_;
    }
    std::int64_t g = gcd(num_, den_);
    if (g > 1) {
        num_ /= g;
        den_ /= g;
    }
}

Fraction Fraction::operator+(const Fraction& other) const {
    return Fraction(num_ * other.den_ + other.num_ * den_, den_ * other.den_);
}

Fraction Fraction::operator-(const Fraction& other) const {
    return *this + (-other);
}

Fraction Fraction::operator*(const Fraction& other) const {
    return Fraction(num_ * other.num_, den_ * other.den_);
}

Fraction Fraction::operator/(const Fraction& other) const {
    if (other.num_ == 0) {
        throw std::domain_error("division by zero fraction");
    }
    return Fraction(num_ * other.den_, den_ * other.num_);
}

Fraction Fraction::operator-() const {
    return Fraction(-num_, den_);
}

bool Fraction::operator==(const Fraction& other) const {
    return num_ == other.num_ && den_ == other.den_;
}

bool Fraction::operator!=(const Fraction& other) const {
    return !(*this == other);
}

bool Fraction::operator<(const Fraction& other) const {
    return num_ * other.den_ < other.num_ * den_;
}

double Fraction::toDouble() const {
    return static_cast<double>(num_) / static_cast<double>(den_);
}

std::string Fraction::toString() const {
    if (den_ == 1) {
        return std::to_string(num_);
    }
    return std::to_string(num_) + "/" + std::to_string(den_);
}

Fraction Fraction::parse(const std::string& text) {
    if (text.empty()) {
        throw std::invalid_argument("empty fraction text");
    }
    std::size_t slash = text.find('/');
    try {
        std::size_t used = 0;
        if (slash == std::string::npos) {
            std::int64_t n = std::stoll(text, &used);
            if (used != text.size()) {
                throw std::invalid_argument("trailing characters");
            }
            return Fraction(n, 1);
        }
        std::string left = text.substr(0, slash);
        std::string right = text.substr(slash + 1);
        std::int64_t n = std::stoll(left, &used);
        if (used != left.size()) {
            throw std::invalid_argument("bad numerator");
        }
        std::int64_t d = std::stoll(right, &used);
        if (used != right.size()) {
            throw std::invalid_argument("bad denominator");
        }
        return Fraction(n, d);
    } catch (const std::out_of_range&) {
        throw std::invalid_argument("number out of range: " + text);
    } catch (const std::invalid_argument&) {
        throw std::invalid_argument("cannot parse fraction: " + text);
    }
}

}  // namespace mathlib
