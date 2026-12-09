// File:    account.hpp
// Project: bank_app
// Purpose: A single bank account holding a balance in cents.
#pragma once

#include <cstdint>
#include <string>

namespace bank {

class Account {
public:
    // Throws std::invalid_argument if id or owner is empty or the initial
    // balance is negative.
    Account(std::string id, std::string owner, std::int64_t initialCents = 0);

    const std::string& id() const { return id_; }
    const std::string& owner() const { return owner_; }
    std::int64_t balance() const { return balanceCents_; }
    bool isFrozen() const { return frozen_; }

    // Amounts must be positive; frozen accounts reject both operations.
    // Throws std::invalid_argument for bad amounts and std::runtime_error
    // when frozen or (for withdraw) when funds are insufficient.
    void deposit(std::int64_t cents);
    void withdraw(std::int64_t cents);

    void freeze() { frozen_ = true; }
    void unfreeze() { frozen_ = false; }

private:
    void requireUsable(std::int64_t cents) const;

    std::string id_;
    std::string owner_;
    std::int64_t balanceCents_;
    bool frozen_ = false;
};

// Formats cents as "12.34" or "-0.05".
std::string formatCents(std::int64_t cents);

}  // namespace bank
