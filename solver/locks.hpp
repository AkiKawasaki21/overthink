// The fast solver's own lock. It repeats the rule in overthink/locks.py, so a script that
// forgets to ask Python is still refused.
#pragma once

#include <string>

namespace overthink {

bool is_locked(const std::string& family, int size);

// True only if PREDICTION.md in the repository is the same as the copy on GitHub and as the
// copy the author approved with the tag locked-games-approved.
bool locked_games_are_open(const std::string& repository);

}  // namespace overthink
