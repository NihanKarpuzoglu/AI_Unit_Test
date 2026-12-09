// File:    bank.hpp
// Project: bank_app
// Purpose: Manages a set of accounts and transfers between them.
#pragma once

#include "account.hpp"

#include <cstdint>
#include <map>
#include <string>
#include <vector>

namespace bank {

class Bank {
public:
    // Throws std::invalid_argument if the id already exists.
    Account& openAccount(const std::string& id, const std::string& owner,
                         std::int64_t initialCents = 0);
    // Returns false if no such account. Accounts with money cannot be closed
    // (throws std::runtime_error).
    bool closeAccount(const std::string& id);

    bool hasAccount(const std::string& id) const;
    // Throws std::out_of_range if the account does not exist.
    Account& account(const std::string& id);
    const Account& account(const std::string& id) const;

    // Moves money atomically; on any error no balance changes.
    void transfer(const std::string& fromId, const std::string& toId,
                  std::int64_t cents);

    std::int64_t totalDeposits() const;
    std::size_t accountCount() const { return accounts_.size(); }
    std::vector<std::string> accountsOf(const std::string& owner) const;

private:
    std::map<std::string, Account> accounts_;
};

}  // namespace bank
