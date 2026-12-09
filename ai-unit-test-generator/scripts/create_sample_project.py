#!/usr/bin/env python3
"""
File:    scripts/create_sample_project.py
Project: AI Unit Test Generator
Purpose: Creates a small C/C++ demo project with four git commits so both
         the source code based and the difference based options can be
         tried right away.

Usage:   python scripts/create_sample_project.py [destination_folder]
         (default destination: ./sample_project)
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ACCOUNT_HPP_V1 = """\
#ifndef BANK_ACCOUNT_HPP
#define BANK_ACCOUNT_HPP

#include <stdexcept>
#include <string>

namespace bank {

/// A simple bank account holding a non-negative balance.
class Account {
public:
    explicit Account(std::string owner, double initialBalance = 0.0);

    const std::string& owner() const;
    double balance() const;

    /// Adds money. Throws std::invalid_argument for amounts <= 0.
    void deposit(double amount);

    /// Removes money. Returns false (and changes nothing) if funds are short.
    bool withdraw(double amount);

private:
    std::string owner_;
    double balance_;
};

}  // namespace bank

#endif  // BANK_ACCOUNT_HPP
"""

ACCOUNT_CPP_V1 = """\
#include "bank/account.hpp"

#include <utility>

namespace bank {

Account::Account(std::string owner, double initialBalance)
    : owner_(std::move(owner)), balance_(initialBalance) {
    if (initialBalance < 0.0) {
        throw std::invalid_argument("initial balance must not be negative");
    }
}

const std::string& Account::owner() const { return owner_; }

double Account::balance() const { return balance_; }

void Account::deposit(double amount) {
    if (amount <= 0.0) {
        throw std::invalid_argument("deposit must be positive");
    }
    balance_ += amount;
}

bool Account::withdraw(double amount) {
    if (amount <= 0.0) {
        throw std::invalid_argument("withdrawal must be positive");
    }
    if (amount > balance_) {
        return false;
    }
    balance_ -= amount;
    return true;
}

}  // namespace bank
"""

ACCOUNT_HPP_V3 = ACCOUNT_HPP_V1.replace(
    """    bool withdraw(double amount);
""",
    """    bool withdraw(double amount);

    /// Moves money to another account. Returns false if funds are short.
    bool transferTo(Account& other, double amount);

    /// Adds yearly interest for the given rate in percent (0..100).
    double applyInterest(double ratePercent);
""",
)

ACCOUNT_CPP_V3 = ACCOUNT_CPP_V1.replace(
    """}  // namespace bank
""",
    """bool Account::transferTo(Account& other, double amount) {
    if (&other == this) {
        throw std::invalid_argument("cannot transfer to the same account");
    }
    if (!withdraw(amount)) {
        return false;
    }
    other.deposit(amount);
    return true;
}

double Account::applyInterest(double ratePercent) {
    if (ratePercent < 0.0 || ratePercent > 100.0) {
        throw std::out_of_range("rate must be between 0 and 100");
    }
    const double interest = balance_ * ratePercent / 100.0;
    balance_ += interest;
    return interest;
}

}  // namespace bank
""",
)

MATH_H_V1 = """\
#ifndef MATH_UTILS_H
#define MATH_UTILS_H

#ifdef __cplusplus
extern "C" {
#endif

/* Limits value to the range [low, high]. */
int clamp_int(int value, int low, int high);

/* Greatest common divisor of two integers (always >= 0). */
int gcd(int a, int b);

/* Returns 1 if n is a prime number, otherwise 0. */
int is_prime(int n);

/* n! for 0 <= n <= 12, -1 otherwise. */
int factorial(int n);

#ifdef __cplusplus
}
#endif

#endif /* MATH_UTILS_H */
"""

MATH_C_V1 = """\
#include "math_utils.h"

int clamp_int(int value, int low, int high) {
    if (value < low) {
        return low;
    }
    if (value > high) {
        return high;
    }
    return value;
}

int gcd(int a, int b) {
    if (a < 0) {
        a = -a;
    }
    if (b < 0) {
        b = -b;
    }
    while (b != 0) {
        int t = a % b;
        a = b;
        b = t;
    }
    return a;
}

int is_prime(int n) {
    int i;
    if (n < 2) {
        return 0;
    }
    for (i = 2; i * i <= n; ++i) {
        if (n % i == 0) {
            return 0;
        }
    }
    return 1;
}

int factorial(int n) {
    int result = 1;
    int i;
    if (n < 0 || n > 12) {
        return -1;
    }
    for (i = 2; i <= n; ++i) {
        result *= i;
    }
    return result;
}
"""

MATH_H_V4 = MATH_H_V1.replace(
    """/* Returns 1 if n is a prime number, otherwise 0. */""",
    """/* Least common multiple (0 if either argument is 0). */
int lcm(int a, int b);

/* Returns 1 if n is a prime number, otherwise 0. */""",
)

MATH_C_V4 = MATH_C_V1.replace(
    """int is_prime(int n) {""",
    """int lcm(int a, int b) {
    int g;
    if (a == 0 || b == 0) {
        return 0;
    }
    g = gcd(a, b);
    a = a < 0 ? -a : a;
    b = b < 0 ? -b : b;
    return (a / g) * b;
}

int is_prime(int n) {""",
).replace(
    """    if (low > high) {""", """    if (low > high) {"""
).replace(
    """int clamp_int(int value, int low, int high) {
""",
    """int clamp_int(int value, int low, int high) {
    if (low > high) {
        int t = low;
        low = high;
        high = t;
    }
""",
)

STRING_HPP = """\
#ifndef UTIL_STRING_UTILS_HPP
#define UTIL_STRING_UTILS_HPP

#include <string>
#include <vector>

namespace util {

/// Removes leading and trailing whitespace.
std::string trim(const std::string& text);

/// Splits text at every delimiter. Empty parts are kept.
std::vector<std::string> split(const std::string& text, char delimiter);

/// True if text begins with prefix.
bool startsWith(const std::string& text, const std::string& prefix);

/// ASCII upper-case copy of text.
std::string toUpper(const std::string& text);

/// Joins parts with the separator between them.
std::string join(const std::vector<std::string>& parts, const std::string& separator);

}  // namespace util

#endif  // UTIL_STRING_UTILS_HPP
"""

STRING_CPP = """\
#include "util/string_utils.hpp"

#include <cctype>

namespace util {

std::string trim(const std::string& text) {
    std::size_t first = 0;
    while (first < text.size() && std::isspace(static_cast<unsigned char>(text[first]))) {
        ++first;
    }
    std::size_t last = text.size();
    while (last > first && std::isspace(static_cast<unsigned char>(text[last - 1]))) {
        --last;
    }
    return text.substr(first, last - first);
}

std::vector<std::string> split(const std::string& text, char delimiter) {
    std::vector<std::string> parts;
    std::string current;
    for (char c : text) {
        if (c == delimiter) {
            parts.push_back(current);
            current.clear();
        } else {
            current.push_back(c);
        }
    }
    parts.push_back(current);
    return parts;
}

bool startsWith(const std::string& text, const std::string& prefix) {
    if (prefix.size() > text.size()) {
        return false;
    }
    return text.compare(0, prefix.size(), prefix) == 0;
}

std::string toUpper(const std::string& text) {
    std::string result = text;
    for (char& c : result) {
        c = static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
    }
    return result;
}

std::string join(const std::vector<std::string>& parts, const std::string& separator) {
    std::string result;
    for (std::size_t i = 0; i < parts.size(); ++i) {
        if (i != 0) {
            result += separator;
        }
        result += parts[i];
    }
    return result;
}

}  // namespace util
"""

MAIN_CPP = """\
#include <iostream>

#include "bank/account.hpp"
#include "math_utils.h"

int main() {
    bank::Account account("Ada", 100.0);
    account.deposit(25.0);
    std::cout << account.owner() << " has " << account.balance() << "\\n";
    std::cout << "gcd(12, 18) = " << gcd(12, 18) << "\\n";
    return 0;
}
"""

CMAKE = """\
cmake_minimum_required(VERSION 3.14)
project(sample_project C CXX)
set(CMAKE_CXX_STANDARD 17)
add_library(sample src/account.cpp src/math_utils.c)
target_include_directories(sample PUBLIC include)
add_executable(sample_app src/main.cpp)
target_link_libraries(sample_app PRIVATE sample)
"""

README = """\
# Sample project

Demo project for the AI Unit Test Generator. It has four commits, so the
difference based option has something to show.
"""

COMMITS = [
    ("Initial version: bank account and math helpers", {
        "README.md": README,
        "CMakeLists.txt": CMAKE,
        "include/bank/account.hpp": ACCOUNT_HPP_V1,
        "src/account.cpp": ACCOUNT_CPP_V1,
        "include/math_utils.h": MATH_H_V1,
        "src/math_utils.c": MATH_C_V1,
        "src/main.cpp": MAIN_CPP,
    }),
    ("Add string utilities", {
        "include/util/string_utils.hpp": STRING_HPP,
        "src/string_utils.cpp": STRING_CPP,
        "CMakeLists.txt": CMAKE.replace("src/math_utils.c)", "src/math_utils.c src/string_utils.cpp)"),
    }),
    ("Account: add transferTo and applyInterest", {
        "include/bank/account.hpp": ACCOUNT_HPP_V3,
        "src/account.cpp": ACCOUNT_CPP_V3,
    }),
    ("Math: add lcm, make clamp_int accept swapped limits", {
        "include/math_utils.h": MATH_H_V4,
        "src/math_utils.c": MATH_C_V4,
    }),
]


def main() -> int:
    dest = Path(sys.argv[1] if len(sys.argv) > 1 else "sample_project").resolve()
    if dest.exists() and any(dest.iterdir()):
        print(f"Destination {dest} is not empty; choose another folder.")
        return 1
    dest.mkdir(parents=True, exist_ok=True)

    def git(*args: str) -> None:
        subprocess.run(["git", "-C", str(dest), *args], check=True, capture_output=True)

    git("init", "-b", "main")
    git("config", "user.name", "Sample Author")
    git("config", "user.email", "sample@example.com")
    git("config", "commit.gpgsign", "false")
    for message, files in COMMITS:
        for rel, content in files.items():
            path = dest / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        git("add", "-A")
        git("commit", "-m", message)
    print(f"Sample project with {len(COMMITS)} commits created in {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
