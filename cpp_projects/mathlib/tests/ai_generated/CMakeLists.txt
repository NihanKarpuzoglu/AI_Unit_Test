# ------------------------------------------------------------------
# File:    CMakeLists.txt
# Purpose: Builds and runs the unit tests in this folder with GoogleTest
#          and gcov coverage. Written by the AI Unit Test Generator.
#
# Usage:   cmake -S . -B build && cmake --build build
#          ctest --test-dir build --output-on-failure
#          (coverage: run the tests, then use gcov on build/**/*.gcda)
# ------------------------------------------------------------------
cmake_minimum_required(VERSION 3.14)
project(ai_generated_unit_tests C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(PROJECT_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../..")
option(ENABLE_COVERAGE "Instrument the code for gcov" ON)

find_package(GTest QUIET)
if(NOT GTest_FOUND)
  include(FetchContent)
  FetchContent_Declare(googletest
    URL https://github.com/google/googletest/releases/download/v1.17.0/googletest-1.17.0.tar.gz)
  set(gtest_force_shared_crt ON CACHE BOOL "" FORCE)
  FetchContent_MakeAvailable(googletest)
endif()

add_library(code_under_test STATIC
  "${PROJECT_ROOT}/src/fraction.cpp"
  "${PROJECT_ROOT}/src/number_utils.cpp"
  "${PROJECT_ROOT}/src/statistics.cpp"
)
target_include_directories(code_under_test PUBLIC
  "${PROJECT_ROOT}/."
  "${PROJECT_ROOT}/include/mathlib"
  "${PROJECT_ROOT}/include"
)

add_executable(unit_tests
  test_fraction.cpp
  test_number_utils.cpp
  test_statistics.cpp
)
target_link_libraries(unit_tests PRIVATE code_under_test GTest::gmock GTest::gtest_main)

if(ENABLE_COVERAGE AND CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
  target_compile_options(code_under_test PRIVATE --coverage -O0 -g)
  target_compile_options(unit_tests PRIVATE --coverage -O0 -g)
  target_link_options(unit_tests PRIVATE --coverage)
endif()

enable_testing()
include(GoogleTest)
gtest_discover_tests(unit_tests)
