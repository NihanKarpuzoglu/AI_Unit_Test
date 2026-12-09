# File:    CMakeLists.txt
# Project: bank_app
# Purpose: Builds the bank console application.
cmake_minimum_required(VERSION 3.14)
project(bank_app LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(bank_core STATIC
    src/account.cpp
    src/bank.cpp
    src/command_parser.cpp
)
target_include_directories(bank_core PUBLIC include)
target_compile_options(bank_core PRIVATE -Wall -Wextra)

add_executable(bank_app src/main.cpp)
target_link_libraries(bank_app PRIVATE bank_core)
