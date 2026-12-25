// Plays single hands, for training on samples.
#pragma once

#include <array>
#include <vector>

#include "game.hpp"
#include "random.hpp"

namespace overthink {

using Hands = std::array<int, kPlayers>;
constexpr int kMostActions = 16;

class Dealer {
 public:
  explicit Dealer(const Game& game);

  Hands deal(Random& random) const;
  // The public card, or who won the round: the node that follows for these hands.
  int reveal(Random& random, int node, const Hands& hands) const;
  // What the first player wins at an ending.
  double payoff(int node, const Hands& hands) const;
  // The node after a move. A card played face down also changes the player's hand.
  int move(int node, int action, Hands& hands) const;

 private:
  double number(int table, const Hands& hands) const {
    return dense_[table][static_cast<size_t>(hands[0]) * width_[table] + hands[1]];
  }
  const Game& game_;
  std::vector<std::vector<double>> dense_;  // every table as [first][second]
  std::vector<int> width_;
  std::vector<double> first_deal_;  // running total over pairs of hands
};

// Draws a move from its chances, which add up to 1.
int pick(Random& random, const double* chances, int count);

}  // namespace overthink
