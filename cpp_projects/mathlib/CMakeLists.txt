# File:    CMakeLists.txt
# Project: mathlib
# Purpose: Builds mathlib as a static library.
cmake_minimum_required(VERSION 3.14)
project(mathlib LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(mathlib STATIC
    src/fraction.cpp
    src/number_utils.cpp
    src/statistics.cpp
)
target_include_directories(mathlib PUBLIC include)
target_compile_options(mathlib PRIVATE -Wall -Wextra)
