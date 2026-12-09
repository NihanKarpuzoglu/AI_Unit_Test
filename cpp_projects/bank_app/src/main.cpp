// File:    main.cpp
// Project: bank_app
// Purpose: Interactive console loop for the bank application.
#include "bank.hpp"
#include "command_parser.hpp"

#include <iostream>
#include <string>

int main() {
    bank::Bank bank;
    std::cout << "Simple bank. Type 'help' for commands, 'quit' to exit.\n";
    std::string line;
    while (std::cout << "> " && std::getline(std::cin, line)) {
        if (line == "quit" || line == "exit") {
            break;
        }
        std::string output = bank::executeCommand(bank, line);
        if (!output.empty()) {
            std::cout << output << '\n';
        }
    }
    return 0;
}
