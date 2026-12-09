// File:    bank.cpp
// Project: bank_app
// Purpose: Implementation of bank::Bank.
#include "bank.hpp"

#include <stdexcept>

namespace bank {

Account& Bank::openAccount(const std::string& id, const std::string& owner,
                           std::int64_t initialCents) {
    if (hasAccount(id)) {
        throw std::invalid_argument("account " + id + " already exists");
    }
    auto result = accounts_.emplace(id, Account(id, owner, initialCents));
    return result.first->second;
}

bool Bank::closeAccount(const std::string& id) {
    auto it = accounts_.find(id);
    if (it == accounts_.end()) {
        return false;
    }
    if (it->second.balance() != 0) {
        throw std::runtime_error("account " + id + " still holds money");
    }
    accounts_.erase(it);
    return true;
}

bool Bank::hasAccount(const std::string& id) const {
    return accounts_.count(id) != 0;
}

Account& Bank::account(const std::string& id) {
    auto it = accounts_.find(id);
    if (it == accounts_.end()) {
        throw std::out_of_range("no account " + id);
    }
    return it->second;
}

const Account& Bank::account(const std::string& id) const {
    auto it = accounts_.find(id);
    if (it == accounts_.end()) {
        throw std::out_of_range("no account " + id);
    }
    return it->second;
}

void Bank::transfer(const std::string& fromId, const std::string& toId,
                    std::int64_t cents) {
    if (fromId == toId) {
        throw std::invalid_argument("cannot transfer to the same account");
    }
    Account& from = account(fromId);
    Account& to = account(toId);
    if (to.isFrozen()) {
        throw std::runtime_error("account " + toId + " is frozen");
    }
    from.withdraw(cents);  // validates amount, frozen state and funds
    to.deposit(cents);
}

std::int64_t Bank::totalDeposits() const {
    std::int64_t total = 0;
    for (const auto& entry : accounts_) {
        total += entry.second.balance();
    }
    return total;
}

std::vector<std::string> Bank::accountsOf(const std::string& owner) const {
    std::vector<std::string> ids;
    for (const auto& entry : accounts_) {
        if (entry.second.owner() == owner) {
            ids.push_back(entry.first);
        }
    }
    return ids;
}

}  // namespace bank
