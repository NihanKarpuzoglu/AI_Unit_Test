// File:    account.cpp
// Project: bank_app
// Purpose: Implementation of bank::Account and formatCents.
#include "account.hpp"

#include <stdexcept>
#include <utility>

namespace bank {

Account::Account(std::string id, std::string owner, std::int64_t initialCents)
    : id_(std::move(id)), owner_(std::move(owner)), balanceCents_(initialCents) {
    if (id_.empty()) {
        throw std::invalid_argument("account id must not be empty");
    }
    if (owner_.empty()) {
        throw std::invalid_argument("owner must not be empty");
    }
    if (initialCents < 0) {
        throw std::invalid_argument("initial balance must not be negative");
    }
}

void Account::requireUsable(std::int64_t cents) const {
    if (cents <= 0) {
        throw std::invalid_argument("amount must be positive");
    }
    if (frozen_) {
        throw std::runtime_error("account " + id_ + " is frozen");
    }
}

void Account::deposit(std::int64_t cents) {
    requireUsable(cents);
    balanceCents_ += cents;
}

void Account::withdraw(std::int64_t cents) {
    requireUsable(cents);
    if (cents > balanceCents_) {
        throw std::runtime_error("insufficient funds in account " + id_);
    }
    balanceCents_ -= cents;
}

std::string formatCents(std::int64_t cents) {
    bool negative = cents < 0;
    std::int64_t abs = negative ? -cents : cents;
    std::int64_t whole = abs / 100;
    std::int64_t frac = abs % 100;
    std::string result = negative ? "-" : "";
    result += std::to_string(whole) + ".";
    if (frac < 10) {
        result += "0";
    }
    result += std::to_string(frac);
    return result;
}

}  // namespace bank
