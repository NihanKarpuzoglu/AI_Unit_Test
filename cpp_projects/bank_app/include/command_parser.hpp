// File:    command_parser.hpp
// Project: bank_app
// Purpose: Parses and executes text commands against a Bank.
#pragma once

#include "bank.hpp"

#include <cstdint>
#include <string>
#include <vector>

namespace bank {

// Splits on whitespace, dropping empty pieces.
std::vector<std::string> tokenize(const std::string& line);

// Parses "12", "12.3" or "12.34" into cents. Throws std::invalid_argument
// for negative, malformed or more-than-two-decimal input.
std::int64_t parseAmount(const std::string& text);

// Executes one command and returns the text to print. Supported commands:
//   open <id> <owner> [amount]   close <id>
//   deposit <id> <amount>        withdraw <id> <amount>
//   transfer <from> <to> <amount>
//   balance <id>   freeze <id>   unfreeze <id>   total   help
// Errors are returned as "error: <message>"; this function never throws.
std::string executeCommand(Bank& bank, const std::string& line);

}  // namespace bank
