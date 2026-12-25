// CFR+ and exact scoring on any part of a game.
//
// Strategies are flat arrays: each decision owns a block of [action][hand] numbers, in the
// order of the nodes, so everything below one node is one stretch of memory.
#pragma once

#include <functional>
#include <vector>

#include "door.hpp"
#include "game.hpp"

namespace overthink {

// Called with the place of a budget in the list, and the average strategy after that many steps.
using Snapshot = std::function<void(int place, const double* average)>;

class Walker {
 public:
  explicit Walker(const Game& game);

  // CFR+ from `root` down, with alternating updates and linear averaging. Calls `keep` after
  // each of the rising `budgets`. `first_regrets` is where it begins, or null for even play.
  void solve(int root, const Start& start, const std::vector<int>& budgets, const Snapshot& keep,
             const double* first_regrets = nullptr);

  // Follow a strategy from `root` down, starting from these hands.
  void follow(int root, int player, const std::vector<double>& start, const double* strategy);
  // What `player` wins from every node below `root`, playing perfectly or following the
  // strategy last given to `follow`. Needs the other player's `follow` first.
  void best_values(int root, int player);
  void own_values(int root, int player);
  // Instead of what is won: how likely an ending pays `player` exactly `payoff`.
  void own_shares(int player, double payoff);
  // Instead of what is won: how many positions a playout visits from each node on.
  void own_lengths(int player);

  // Results of the last walk: one number per hand.
  const double* reach(int player, int node) const {
    return reach_[player].data() + slot_[player][node];
  }
  const double* value(int node) const { return value_.data() + static_cast<long>(node) * stride_; }

  // Chance that both players' choices and the deal lead to this node.
  double chance(int node) const;
  // How likely the other player and the deal are to lead here, for each hand of `player`.
  std::vector<double> weight_of_hands(int node, int player) const;

  double best_response(int player, const double* strategy);
  double loss(const double* strategy);  // per hand to a perfect opponent, over both seats
  double largest_payoff() const { return largest_payoff_; }

  // The part of a strategy that belongs to `root` and everything below it.
  long first_number(int root) const { return numbers_before_[root]; }
  long last_number(int root) const { return numbers_before_[game_.nodes[root].after]; }

 private:
  enum class Mode { kImprove, kBest, kOwn };

  double* mutable_reach(int player, int node) {
    return reach_[player].data() + slot_[player][node];
  }
  double* mutable_value(int node) { return value_.data() + static_cast<long>(node) * stride_; }
  void lay_out_memory();
  void split_payoffs();
  // `Hands` is the number of hands if it is the same everywhere, known while compiling. That
  // makes these loops several times faster. 0 means: look it up at every node.
  template <int Hands>
  void walk_down(int root, int player, const double* strategy);
  template <int Hands, Mode mode, class End>
  void walk_up(int root, int player, double step, const End& end);
  template <int Hands, Mode mode>
  void walk_up(int root, int player, double step);
  template <int Hands, Mode mode>
  void own_open(const Node& node, int index, int player, double step);
  template <Mode mode>
  void own_hidden(const Node& node, int index, int player, double step);
  template <Mode mode>
  void own_turn(const Node& node, int index, int player);
  template <int Hands>
  void to_strategy(int root, const std::vector<double>& weights, std::vector<double>& strategy);
  template <int Hands>
  void run(int root, const Start& start, const std::vector<int>& budgets, const Snapshot& keep);

  const Game& game_;
  double largest_payoff_ = 0;
  int same_hands_ = 0;  // the number of hands, if every node has the same
  long stride_;
  std::vector<int> slot_[kPlayers];
  std::vector<double> reach_[kPlayers];
  std::vector<double> value_;
  std::vector<int> decisions_[kPlayers];
  std::vector<int> decisions_before_[kPlayers];
  std::vector<long> numbers_before_;
  std::vector<double> regrets_, totals_, plan_, average_, sums_;
  std::vector<Pairs> winning_, losing_, dealt_;  // chances behind each payoff table, by who wins
};

}  // namespace overthink
