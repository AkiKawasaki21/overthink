#include "dealer.hpp"

#include <algorithm>

namespace overthink {

Dealer::Dealer(const Game& game) : game_(game) {
  for (const Pairs& pairs : game.tables) {
    const size_t rows = pairs.hands[0], cols = pairs.hands[1];
    std::vector<double> dense = pairs.table[1];  // already [first][second]
    if (dense.empty()) dense.assign(rows * cols, 0.0);
    for (const Entry& e : pairs.list) dense[e.first * cols + e.second] = e.value;
    dense_.push_back(std::move(dense));
    width_.push_back(static_cast<int>(cols));
  }
  double total = 0;
  for (double chance : dense_[game.nodes[0].deal]) first_deal_.push_back(total += chance);
}

Hands Dealer::deal(Random& random) const {
  const double at = random.uniform() * first_deal_.back();
  const auto found = std::upper_bound(first_deal_.begin(), first_deal_.end(), at);
  const auto last = static_cast<int>(first_deal_.size()) - 1;
  const int pair = std::min(static_cast<int>(found - first_deal_.begin()), last);
  const int width = width_[game_.nodes[0].deal];
  return {pair / width, pair % width};
}

int Dealer::reveal(Random& random, int node, const Hands& hands) const {
  const std::vector<int>& children = game_.nodes[node].children;
  double total = 0;
  for (int child : children) total += number(game_.nodes[child].deal, hands);
  double left = random.uniform() * total;
  int last = children[0];
  for (int child : children) {
    const double here = number(game_.nodes[child].deal, hands);
    if (here <= 0) continue;
    last = child;
    if ((left -= here) < 0) break;
  }
  return last;
}

double Dealer::payoff(int node, const Hands& hands) const {
  const Node& end = game_.nodes[node];
  const double paid = end.scale * number(end.payoff, hands);
  return end.deal < 0 ? paid : paid / number(end.deal, hands);  // tables include the chance
}

int Dealer::move(int node, int action, Hands& hands) const {
  const Node& here = game_.nodes[node];
  if (here.kind == Kind::kOpen) return here.children[action];
  hands[here.player] = hands[here.player] * here.actions + action;
  return here.children[0];
}

int pick(Random& random, const double* chances, int count) {
  double left = random.uniform();
  for (int a = 0; a + 1 < count; ++a)
    if ((left -= chances[a]) < 0) return a;
  return count - 1;
}

}  // namespace overthink
