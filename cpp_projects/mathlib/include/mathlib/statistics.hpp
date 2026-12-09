// File:    statistics.hpp
// Project: mathlib
// Purpose: Descriptive statistics over a list of numbers.
#pragma once

#include <vector>

namespace mathlib {

// All functions throw std::invalid_argument for an empty input.
double mean(const std::vector<double>& values);
double median(std::vector<double> values);
// Population variance and standard deviation.
double variance(const std::vector<double>& values);
double standardDeviation(const std::vector<double>& values);
double minValue(const std::vector<double>& values);
double maxValue(const std::vector<double>& values);

}  // namespace mathlib
