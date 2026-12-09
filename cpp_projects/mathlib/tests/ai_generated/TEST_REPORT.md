# Unit test report

Written by the AI Unit Test Generator.

- Date: 2026-11-22 14:43
- Project: `/home/nihan/cpp_projects/mathlib`
- Option: source code based
- AI model: demo / smoke-tests
- Goals: pass rate 100%, coverage 85% -> NOT met
- Tests: 102 of 102 pass (100%)
- Line coverage of the targets (gcov): 76.06% (108 of 142 lines)

## Targets

| Target | Kind | Coverage | Lines |
| --- | --- | --- | --- |
| `include/mathlib/fraction.hpp` | file | 52.31% | 34/65 |
| `include/mathlib/number_utils.hpp` | file | 93.48% | 43/46 |
| `include/mathlib/statistics.hpp` | file | 100% | 27/27 |
| `src/fraction.cpp` | file | 50.79% | 32/63 |
| `src/number_utils.cpp` | file | 93.48% | 43/46 |
| `src/statistics.cpp` | file | 100% | 31/31 |

## Test cases

| Test | File | Result |
| --- | --- | --- |
| Fraction_Fraction.numerator_L17_Case1 | test_fraction.cpp | passed |
| Fraction_Fraction.numerator_L17_Case2 | test_fraction.cpp | passed |
| Fraction_Fraction.numerator_L17_Case3 | test_fraction.cpp | passed |
| Fraction_Fraction.numerator_L17_Case4 | test_fraction.cpp | passed |
| Fraction_Fraction.numerator_L17_Case5 | test_fraction.cpp | passed |
| Fraction_Fraction.numerator_L17_Case6 | test_fraction.cpp | passed |
| Fraction_Fraction.denominator_L18_Case1 | test_fraction.cpp | passed |
| Fraction_Fraction.denominator_L18_Case2 | test_fraction.cpp | passed |
| Fraction_Fraction.denominator_L18_Case3 | test_fraction.cpp | passed |
| Fraction_Fraction.denominator_L18_Case4 | test_fraction.cpp | passed |
| Fraction_Fraction.denominator_L18_Case5 | test_fraction.cpp | passed |
| Fraction_Fraction.denominator_L18_Case6 | test_fraction.cpp | passed |
| Fraction_Fraction.toDouble_L31_Case1 | test_fraction.cpp | passed |
| Fraction_Fraction.toDouble_L31_Case2 | test_fraction.cpp | passed |
| Fraction_Fraction.toDouble_L31_Case3 | test_fraction.cpp | passed |
| Fraction_Fraction.toDouble_L31_Case4 | test_fraction.cpp | passed |
| Fraction_Fraction.toDouble_L31_Case5 | test_fraction.cpp | passed |
| Fraction_Fraction.toDouble_L31_Case6 | test_fraction.cpp | passed |
| Fraction_Fraction.toString_L33_Case1 | test_fraction.cpp | passed |
| Fraction_Fraction.toString_L33_Case2 | test_fraction.cpp | passed |
| Fraction_Fraction.toString_L33_Case3 | test_fraction.cpp | passed |
| Fraction_Fraction.toString_L33_Case4 | test_fraction.cpp | passed |
| Fraction_Fraction.toString_L33_Case5 | test_fraction.cpp | passed |
| Fraction_Fraction.toString_L33_Case6 | test_fraction.cpp | passed |
| Fraction_Fraction.parse_L35_Case1 | test_fraction.cpp | passed |
| Fraction_Fraction.parse_L35_Case2 | test_fraction.cpp | passed |
| Fraction_Fraction.parse_L35_Case3 | test_fraction.cpp | passed |
| Fraction_Fraction.parse_L35_Case4 | test_fraction.cpp | passed |
| Fraction_Fraction.parse_L35_Case5 | test_fraction.cpp | passed |
| Fraction_Fraction.parse_L35_Case6 | test_fraction.cpp | passed |
| Number_Utils.gcd_L12_Case1 | test_number_utils.cpp | passed |
| Number_Utils.gcd_L12_Case2 | test_number_utils.cpp | passed |
| Number_Utils.gcd_L12_Case3 | test_number_utils.cpp | passed |
| Number_Utils.gcd_L12_Case4 | test_number_utils.cpp | passed |
| Number_Utils.gcd_L12_Case5 | test_number_utils.cpp | passed |
| Number_Utils.gcd_L12_Case6 | test_number_utils.cpp | passed |
| Number_Utils.lcm_L15_Case1 | test_number_utils.cpp | passed |
| Number_Utils.lcm_L15_Case2 | test_number_utils.cpp | passed |
| Number_Utils.lcm_L15_Case3 | test_number_utils.cpp | passed |
| Number_Utils.lcm_L15_Case4 | test_number_utils.cpp | passed |
| Number_Utils.lcm_L15_Case5 | test_number_utils.cpp | passed |
| Number_Utils.lcm_L15_Case6 | test_number_utils.cpp | passed |
| Number_Utils.isPrime_L17_Case1 | test_number_utils.cpp | passed |
| Number_Utils.isPrime_L17_Case2 | test_number_utils.cpp | passed |
| Number_Utils.isPrime_L17_Case3 | test_number_utils.cpp | passed |
| Number_Utils.isPrime_L17_Case4 | test_number_utils.cpp | passed |
| Number_Utils.isPrime_L17_Case5 | test_number_utils.cpp | passed |
| Number_Utils.isPrime_L17_Case6 | test_number_utils.cpp | passed |
| Number_Utils.factorial_L20_Case1 | test_number_utils.cpp | passed |
| Number_Utils.factorial_L20_Case2 | test_number_utils.cpp | passed |
| Number_Utils.factorial_L20_Case3 | test_number_utils.cpp | passed |
| Number_Utils.factorial_L20_Case4 | test_number_utils.cpp | passed |
| Number_Utils.factorial_L20_Case5 | test_number_utils.cpp | passed |
| Number_Utils.factorial_L20_Case6 | test_number_utils.cpp | passed |
| Number_Utils.primeFactors_L23_Case1 | test_number_utils.cpp | passed |
| Number_Utils.primeFactors_L23_Case2 | test_number_utils.cpp | passed |
| Number_Utils.primeFactors_L23_Case3 | test_number_utils.cpp | passed |
| Number_Utils.primeFactors_L23_Case4 | test_number_utils.cpp | passed |
| Number_Utils.primeFactors_L23_Case5 | test_number_utils.cpp | passed |
| Number_Utils.primeFactors_L23_Case6 | test_number_utils.cpp | passed |
| Number_Utils.clamp_L26_Case1 | test_number_utils.cpp | passed |
| Number_Utils.clamp_L26_Case2 | test_number_utils.cpp | passed |
| Number_Utils.clamp_L26_Case3 | test_number_utils.cpp | passed |
| Number_Utils.clamp_L26_Case4 | test_number_utils.cpp | passed |
| Number_Utils.clamp_L26_Case5 | test_number_utils.cpp | passed |
| Number_Utils.clamp_L26_Case6 | test_number_utils.cpp | passed |
| Statistics.mean_L11_Case1 | test_statistics.cpp | passed |
| Statistics.mean_L11_Case2 | test_statistics.cpp | passed |
| Statistics.mean_L11_Case3 | test_statistics.cpp | passed |
| Statistics.mean_L11_Case4 | test_statistics.cpp | passed |
| Statistics.mean_L11_Case5 | test_statistics.cpp | passed |
| Statistics.mean_L11_Case6 | test_statistics.cpp | passed |
| Statistics.median_L12_Case1 | test_statistics.cpp | passed |
| Statistics.median_L12_Case2 | test_statistics.cpp | passed |
| Statistics.median_L12_Case3 | test_statistics.cpp | passed |
| Statistics.median_L12_Case4 | test_statistics.cpp | passed |
| Statistics.median_L12_Case5 | test_statistics.cpp | passed |
| Statistics.median_L12_Case6 | test_statistics.cpp | passed |
| Statistics.variance_L14_Case1 | test_statistics.cpp | passed |
| Statistics.variance_L14_Case2 | test_statistics.cpp | passed |
| Statistics.variance_L14_Case3 | test_statistics.cpp | passed |
| Statistics.variance_L14_Case4 | test_statistics.cpp | passed |
| Statistics.variance_L14_Case5 | test_statistics.cpp | passed |
| Statistics.variance_L14_Case6 | test_statistics.cpp | passed |
| Statistics.standardDeviation_L15_Case1 | test_statistics.cpp | passed |
| Statistics.standardDeviation_L15_Case2 | test_statistics.cpp | passed |
| Statistics.standardDeviation_L15_Case3 | test_statistics.cpp | passed |
| Statistics.standardDeviation_L15_Case4 | test_statistics.cpp | passed |
| Statistics.standardDeviation_L15_Case5 | test_statistics.cpp | passed |
| Statistics.standardDeviation_L15_Case6 | test_statistics.cpp | passed |
| Statistics.minValue_L16_Case1 | test_statistics.cpp | passed |
| Statistics.minValue_L16_Case2 | test_statistics.cpp | passed |
| Statistics.minValue_L16_Case3 | test_statistics.cpp | passed |
| Statistics.minValue_L16_Case4 | test_statistics.cpp | passed |
| Statistics.minValue_L16_Case5 | test_statistics.cpp | passed |
| Statistics.minValue_L16_Case6 | test_statistics.cpp | passed |
| Statistics.maxValue_L17_Case1 | test_statistics.cpp | passed |
| Statistics.maxValue_L17_Case2 | test_statistics.cpp | passed |
| Statistics.maxValue_L17_Case3 | test_statistics.cpp | passed |
| Statistics.maxValue_L17_Case4 | test_statistics.cpp | passed |
| Statistics.maxValue_L17_Case5 | test_statistics.cpp | passed |
| Statistics.maxValue_L17_Case6 | test_statistics.cpp | passed |

## How to run

```
cmake -S . -B build && cmake --build build
ctest --test-dir build --output-on-failure
```
