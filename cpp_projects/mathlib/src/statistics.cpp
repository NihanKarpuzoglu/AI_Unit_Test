// File:    statistics.cpp
// Project: mathlib
// Purpose: Implementation of the descriptive statistics functions.
#include "mathlib/statistics.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace mathlib {

namespace {

void requireNonEmpty(const std::vector<double>& values) {
    if (values.empty()) {
        throw std::invalid_argument("values must not be empty");
    }
}

}  // namespace

double mean(const std::vector<double>& values) {
    requireNonEmpty(values);
    double sum = 0.0;
    for (double v : values) {
        sum += v;
    }
    return sum / static_cast<double>(values.size());
}

double median(std::vector<double> values) {
    requireNonEmpty(values);
    std::sort(values.begin(), values.end());
    std::size_t mid = values.size() / 2;
    if (values.size() % 2 == 0) {
        return (values[mid - 1] + values[mid]) / 2.0;
    }
    return values[mid];
}

double variance(const std::vector<double>& values) {
    double m = mean(values);
    double sum = 0.0;
    for (double v : values) {
        sum += (v - m) * (v - m);
    }
    return sum / static_cast<double>(values.size());
}

double standardDeviation(const std::vector<double>& values) {
    return std::sqrt(variance(values));
}

double minValue(const std::vector<double>& values) {
    requireNonEmpty(values);
    return *std::min_element(values.begin(), values.end());
}

double maxValue(const std::vector<double>& values) {
    requireNonEmpty(values);
    return *std::max_element(values.begin(), values.end());
}

}  // namespace mathlib
