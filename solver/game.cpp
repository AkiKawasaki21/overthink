#include "game.hpp"

#include <stdexcept>

#include "builder.hpp"

namespace overthink {

double Game::positions_below(int root) const {
  double total = 0;
  for (int i = root; i < nodes[root].after; ++i) total += nodes[i].positions;
  return total;
}

std::vector<int> Game::private_facts(int node, int player, int hand) const {
  if (family != "goofspiel") return {hand};
  int turns = 0;
  for (int hands = 1; hands < nodes[node].hands[player]; ++turns) hands *= size - turns;
  const std::vector<int> played = cards_played(size, hand, turns);
  std::vector<int> facts;
  for (int turn = 0; turn < turns; ++turn) facts.push_back(size * turn + played[turn] - 1);
  return facts;
}

Game make_game(const std::string& family, int size) {
  Game game;
  game.family = family;
  game.size = size;
  if (family == "leduc" && size >= 2 && size <= 64) {
    build_leduc(game, size);
  } else if (family == "liars_dice" && size >= 2 && size <= 6) {
    build_liars_dice(game, size);
  } else if (family == "goofspiel" && size >= 3 && size <= 5) {
    build_goofspiel(game, size);
  } else {
    throw std::invalid_argument("unknown game");
  }
  return game;
}

void add_payoff(const Pairs& pairs, int player, double scale, const double* reach, double* out) {
  const double sign = player == 0 ? scale : -scale;
  if (pairs.table[0].empty()) {
    if (player == 0) {
      for (const Entry& e : pairs.list) out[e.first] += sign * e.value * reach[e.second];
    } else {
      for (const Entry& e : pairs.list) out[e.second] += sign * e.value * reach[e.first];
    }
    return;
  }
  const int own = pairs.hands[player], other = pairs.hands[1 - player];
  const double* table = pairs.table[player].data();
  for (int j = 0; j < other; ++j) {
    const double* __restrict row = table + static_cast<size_t>(j) * own;
    const double x = sign * reach[j];
    for (int i = 0; i < own; ++i) out[i] += row[i] * x;
  }
}

}  // namespace overthink
