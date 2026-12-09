// File:    command_parser.cpp
// Project: bank_app
// Purpose: Implementation of the text command interface.
#include "command_parser.hpp"

#include <cctype>
#include <exception>
#include <sstream>
#include <stdexcept>

namespace bank {

std::vector<std::string> tokenize(const std::string& line) {
    std::vector<std::string> tokens;
    std::istringstream stream(line);
    std::string token;
    while (stream >> token) {
        tokens.push_back(token);
    }
    return tokens;
}

std::int64_t parseAmount(const std::string& text) {
    if (text.empty()) {
        throw std::invalid_argument("empty amount");
    }
    std::int64_t whole = 0;
    std::int64_t frac = 0;
    int fracDigits = 0;
    bool seenDot = false;
    bool seenDigit = false;
    for (char c : text) {
        if (c == '.') {
            if (seenDot) {
                throw std::invalid_argument("bad amount: " + text);
            }
            seenDot = true;
        } else if (std::isdigit(static_cast<unsigned char>(c))) {
            seenDigit = true;
            if (seenDot) {
                if (++fracDigits > 2) {
                    throw std::invalid_argument("too many decimals: " + text);
                }
                frac = frac * 10 + (c - '0');
            } else {
                whole = whole * 10 + (c - '0');
                if (whole > 1000000000000LL) {
                    throw std::invalid_argument("amount too large: " + text);
                }
            }
        } else {
            throw std::invalid_argument("bad amount: " + text);
        }
    }
    if (!seenDigit) {
        throw std::invalid_argument("bad amount: " + text);
    }
    if (fracDigits == 1) {
        frac *= 10;
    }
    return whole * 100 + frac;
}

namespace {

void requireArgs(const std::vector<std::string>& t, std::size_t count,
                 const char* usage) {
    if (t.size() != count) {
        throw std::invalid_argument(std::string("usage: ") + usage);
    }
}

const char* kHelp =
    "commands: open <id> <owner> [amount], close <id>, deposit <id> <amount>,\n"
    "          withdraw <id> <amount>, transfer <from> <to> <amount>,\n"
    "          balance <id>, freeze <id>, unfreeze <id>, total, help, quit";

}  // namespace

std::string executeCommand(Bank& bank, const std::string& line) {
    std::vector<std::string> t = tokenize(line);
    if (t.empty()) {
        return "";
    }
    const std::string& cmd = t[0];
    try {
        if (cmd == "help") {
            return kHelp;
        }
        if (cmd == "open") {
            if (t.size() != 3 && t.size() != 4) {
                throw std::invalid_argument("usage: open <id> <owner> [amount]");
            }
            std::int64_t initial = t.size() == 4 ? parseAmount(t[3]) : 0;
            bank.openAccount(t[1], t[2], initial);
            return "opened " + t[1] + " for " + t[2];
        }
        if (cmd == "close") {
            requireArgs(t, 2, "close <id>");
            return bank.closeAccount(t[1]) ? "closed " + t[1]
                                           : "error: no account " + t[1];
        }
        if (cmd == "deposit") {
            requireArgs(t, 3, "deposit <id> <amount>");
            bank.account(t[1]).deposit(parseAmount(t[2]));
            return t[1] + " balance " + formatCents(bank.account(t[1]).balance());
        }
        if (cmd == "withdraw") {
            requireArgs(t, 3, "withdraw <id> <amount>");
            bank.account(t[1]).withdraw(parseAmount(t[2]));
            return t[1] + " balance " + formatCents(bank.account(t[1]).balance());
        }
        if (cmd == "transfer") {
            requireArgs(t, 4, "transfer <from> <to> <amount>");
            std::int64_t cents = parseAmount(t[3]);
            bank.transfer(t[1], t[2], cents);
            return "moved " + formatCents(cents) + " from " + t[1] + " to " + t[2];
        }
        if (cmd == "balance") {
            requireArgs(t, 2, "balance <id>");
            const Account& a = bank.account(t[1]);
            std::string text = a.id() + " (" + a.owner() + ") " + formatCents(a.balance());
            return a.isFrozen() ? text + " [frozen]" : text;
        }
        if (cmd == "freeze" || cmd == "unfreeze") {
            requireArgs(t, 2, "freeze|unfreeze <id>");
            Account& a = bank.account(t[1]);
            if (cmd == "freeze") {
                a.freeze();
            } else {
                a.unfreeze();
            }
            return cmd + " " + t[1] + " done";
        }
        if (cmd == "total") {
            return "total " + formatCents(bank.totalDeposits()) + " in " +
                   std::to_string(bank.accountCount()) + " accounts";
        }
        return "error: unknown command '" + cmd + "' (try help)";
    } catch (const std::exception& e) {
        return std::string("error: ") + e.what();
    }
}

}  // namespace bank
