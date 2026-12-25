#include "sampled.hpp"

#include <algorithm>

namespace overthink {

SampledTrainer::SampledTrainer(const Game& game, std::uint64_t seed, const SampledRecipe& recipe)
    : game_(game), dealer_(game), random_(seed), recipe_(recipe) {
  regrets_.assign(game.strategy_size, 0.0);
  totals_.assign(game.strategy_size, 0.0);
}

void SampledTrainer::train_until(double positions) {
  while (visited_ < positions) {
    weight_ = recipe_.later_counts_more ? weight_ + 1 : 1;
    for (int player = 0; player < kPlayers; ++player) walk(0, dealer_.deal(random_), player);
  }
}

void SampledTrainer::plan(const Node& node, int hand, double* chances) const {
  const int hands = node.hands[node.player];
  double total = 0;
  for (int a = 0; a < node.actions; ++a)
    total += chances[a] = std::max(regrets_[node.offset + a * hands + hand], 0.0);
  for (int a = 0; a < node.actions; ++a)
    chances[a] = total > 0 ? chances[a] / total : 1.0 / node.actions;
}

// What `player` wins from here on. Improves its regrets, and the other player's average.
double SampledTrainer::walk(int index, Hands hands, int player) {
  const Node& node = game_.nodes[index];
  visited_ += node.positions > 0;
  if (node.kind == Kind::kEnd) {
    const double paid = dealer_.payoff(index, hands);
    return player == 0 ? paid : -paid;
  }
  if (node.kind == Kind::kReveal) return walk(dealer_.reveal(random_, index, hands), hands, player);
  double chances[kMostActions];
  const int hand = hands[node.player], count = node.hands[node.player];
  plan(node, hand, chances);
  if (node.player != player) {
    for (int a = 0; a < node.actions; ++a)
      totals_[node.offset + a * count + hand] += weight_ * chances[a];
    const int next = dealer_.move(index, pick(random_, chances, node.actions), hands);
    return walk(next, hands, player);
  }
  double values[kMostActions], average = 0;
  for (int a = 0; a < node.actions; ++a) {
    Hands after = hands;
    const int next = dealer_.move(index, a, after);
    values[a] = walk(next, after, player);
    average += chances[a] * values[a];
  }
  for (int a = 0; a < node.actions; ++a) {
    double& regret = regrets_[node.offset + a * count + hand];
    regret += values[a] - average;
    if (recipe_.cut_at_zero) regret = std::max(regret, 0.0);
  }
  return average;
}

void SampledTrainer::average(double* strategy) const {
  for (const Node& node : game_.nodes) {
    if (node.player < 0) continue;
    const int hands = node.hands[node.player];
    for (int h = 0; h < hands; ++h) {
      double total = 0;
      for (int a = 0; a < node.actions; ++a) total += totals_[node.offset + a * hands + h];
      for (int a = 0; a < node.actions; ++a) {
        const long at = node.offset + a * hands + h;
        strategy[at] = total > 0 ? totals_[at] / total : 1.0 / node.actions;
      }
    }
  }
}

}  // namespace overthink
