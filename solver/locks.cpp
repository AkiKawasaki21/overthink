#include "locks.hpp"

#include <spawn.h>
#include <sys/wait.h>
#include <unistd.h>

#include <fstream>
#include <iterator>
#include <optional>
#include <vector>

extern char** environ;

namespace overthink {
namespace {

const char* const kPrediction = "PREDICTION.md";
const char* const kApproval = "refs/tags/locked-games-approved";
const char* const kOnGitHub = "refs/remotes/origin/";

// What a git command prints, or nothing if it fails.
std::optional<std::string> git(const std::string& repository, std::vector<std::string> words) {
  words.insert(words.begin(), {"git", "-C", repository});
  std::vector<char*> arguments;
  for (std::string& word : words) arguments.push_back(word.data());
  arguments.push_back(nullptr);
  int ends[2];
  if (pipe(ends) != 0) return std::nullopt;
  posix_spawn_file_actions_t actions;
  posix_spawn_file_actions_init(&actions);
  posix_spawn_file_actions_adddup2(&actions, ends[1], STDOUT_FILENO);
  posix_spawn_file_actions_addclose(&actions, ends[0]);
  posix_spawn_file_actions_addopen(&actions, STDERR_FILENO, "/dev/null", 1 /* write only */, 0);
  pid_t child = 0;
  const int failed = posix_spawnp(&child, "git", &actions, nullptr, arguments.data(), environ);
  posix_spawn_file_actions_destroy(&actions);
  close(ends[1]);
  std::string printed;
  char part[4096];
  for (ssize_t size; !failed && (size = read(ends[0], part, sizeof part)) > 0;)
    printed.append(part, static_cast<size_t>(size));
  close(ends[0]);
  int status = 0;
  if (failed || waitpid(child, &status, 0) != child) return std::nullopt;
  if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) return std::nullopt;
  return printed;
}

}  // namespace

bool is_locked(const std::string& family, int size) {
  return (family == "leduc" && size == 20) || (family == "liars_dice" && size == 6) ||
         (family == "goofspiel" && size == 5);
}

bool locked_games_are_open(const std::string& repository) {
  std::ifstream file(repository + "/" + kPrediction, std::ios::binary);
  const std::string here((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
  if (here.find_first_not_of(" \t\r\n") == std::string::npos) return false;
  const auto follows = git(repository, {"rev-parse", "--symbolic-full-name", "@{upstream}"});
  if (!follows || follows->rfind(kOnGitHub, 0) != 0) return false;
  for (const std::string& commit : {std::string("@{upstream}"), std::string(kApproval)}) {
    const auto there = git(repository, {"show", commit + ":" + kPrediction});
    if (!there || *there != here) return false;
  }
  return true;
}

}  // namespace overthink
