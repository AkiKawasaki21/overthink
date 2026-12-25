// Training on sampled hands: external sampling (Lanctot et al., 2009). For the player being
// improved every move is tried. Cards and the other player's moves are drawn at random.
#pragma once

#include <cstdint>
#include <vector>

#include "dealer.hpp"

namespace overthink {

struct SampledRecipe {
  bool cut_at_zero = false;        // forget negative regrets, as CFR+ does
  bool later_counts_more = false;  // weigh hand t by t in the average
};

class SampledTrainer {
 public:
  SampledTrainer(const Game& game, std::uint64_t seed, const SampledRecipe& recipe);

  // Plays on until this many positions have been visited in all.
  void train_until(double positions);
  void average(double* strategy) const;
  double visited() const { return visited_; }

 private:
  double walk(int node, Hands hands, int player);
  void plan(const Node& node, int hand, double* chances) const;

  const Game& game_;
  Dealer dealer_;
  Random random_;
  SampledRecipe recipe_;
  std::vector<double> regrets_, totals_;
  double visited_ = 0;
  double weight_ = 0;
};

}  // namespace overthink
