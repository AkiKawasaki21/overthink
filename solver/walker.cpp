#include "walker.hpp"

#include <algorithm>
#include <cmath>
#include <optional>
#include <type_traits>

namespace overthink {
namespace {

// Weights to probabilities, for one decision. All zeros become even play.
template <int Hands>
inline void normalise(const double* __restrict weights, int actions, int count,
                      double* __restrict out, double* __restrict sums) {
  const int hands = Hands ? Hands : count;
  for (int h = 0; h < hands; ++h) sums[h] = weights[h];
  for (int a = 1; a < actions; ++a)
    for (int h = 0; h < hands; ++h) sums[h] += weights[a * hands + h];
  const double even = 1.0 / actions;
  for (int a = 0; a < actions; ++a) {
    const double* __restrict from = weights + a * hands;
    double* __restrict to = out + a * hands;
    for (int h = 0; h < hands; ++h) to[h] = sums[h] > 0 ? from[h] / sums[h] : even;
  }
}

// Calls `work` with the number of hands as a constant, for the sizes we use a lot.
template <class Work>
void with_hands(int hands, const Work& work) {
  switch (hands) {
    case 3: return work(std::integral_constant<int, 3>{});
    case 4: return work(std::integral_constant<int, 4>{});
    case 5: return work(std::integral_constant<int, 5>{});
    case 6: return work(std::integral_constant<int, 6>{});
    case 8: return work(std::integral_constant<int, 8>{});
    case 10: return work(std::integral_constant<int, 10>{});
    case 13: return work(std::integral_constant<int, 13>{});
    case 16: return work(std::integral_constant<int, 16>{});
    case 20: return work(std::integral_constant<int, 20>{});
    default: return work(std::integral_constant<int, 0>{});
  }
}

// `add_payoff` for a square table whose size is known while compiling.
template <int Hands>
inline void square_payoff(const double* __restrict table, double scale,
                          const double* __restrict reach, double* __restrict out) {
  double sum[Hands] = {};
  for (int j = 0; j < Hands; ++j) {
    const double* __restrict row = table + j * Hands;
    const double x = reach[j];
    for (int i = 0; i < Hands; ++i) sum[i] += row[i] * x;
  }
  for (int i = 0; i < Hands; ++i) out[i] = scale * sum[i];
}

}  // namespace

Walker::Walker(const Game& game) : game_(game), stride_(game.most_hands + game.most_hands % 2) {
  lay_out_memory();
  split_payoffs();
  const int first = game.nodes[0].hands[0];
  const bool same = std::all_of(game.nodes.begin(), game.nodes.end(), [&](const Node& node) {
    return node.hands[0] == first && node.hands[1] == first;
  });
  same_hands_ = same ? first : 0;
  for (const Node& node : game.nodes)
    largest_payoff_ = std::max(largest_payoff_, std::abs(node.scale));
}

// A player's reach only changes where that player moves, so nodes share it in between.
void Walker::lay_out_memory() {
  const int count = static_cast<int>(game_.nodes.size());
  long size[kPlayers] = {0, 0}, numbers = 0;
  for (int p = 0; p < kPlayers; ++p) slot_[p].assign(count, 0);
  for (int i = 0; i < count; ++i) {
    const Node& node = game_.nodes[i];
    for (int p = 0; p < kPlayers; ++p) {
      const bool moved = node.parent < 0 || game_.nodes[node.parent].player == p;
      slot_[p][i] = moved ? static_cast<int>(size[p]) : slot_[p][node.parent];
      if (moved) size[p] += node.hands[p] + node.hands[p] % 2;
      decisions_before_[p].push_back(static_cast<int>(decisions_[p].size()));
      if (node.player == p) decisions_[p].push_back(i);
    }
    numbers_before_.push_back(numbers);
    if (node.player >= 0) numbers += static_cast<long>(node.actions) * node.hands[node.player];
  }
  numbers_before_.push_back(numbers);
  for (int p = 0; p < kPlayers; ++p) {
    decisions_before_[p].push_back(static_cast<int>(decisions_[p].size()));
    reach_[p].assign(size[p], 0.0);
  }
  value_.assign(count * stride_, 0.0);
  sums_.assign(stride_, 0.0);
  for (auto* all : {&regrets_, &totals_, &plan_, &average_}) all->assign(game_.strategy_size, 0.0);
}

// Splits every payoff table into the chance that the first player wins, loses, or is dealt in.
void Walker::split_payoffs() {
  std::vector<int> deal_of(game_.tables.size(), -1);
  for (const Node& node : game_.nodes)
    if (node.payoff >= 0) deal_of[node.payoff] = node.deal;
  for (size_t t = 0; t < game_.tables.size(); ++t) {
    const Pairs& table = game_.tables[t];
    Pairs win = table, lose = table, deal = deal_of[t] < 0 ? table : game_.tables[deal_of[t]];
    for (size_t e = 0; e < table.list.size(); ++e) {
      win.list[e].value = table.list[e].value > 0;
      lose.list[e].value = table.list[e].value < 0;
      deal.list[e].value = 1.0;
    }
    for (int side = 0; side < kPlayers; ++side)
      for (size_t i = 0; i < table.table[side].size(); ++i) {
        win.table[side][i] = std::max(table.table[side][i], 0.0);
        lose.table[side][i] = std::max(-table.table[side][i], 0.0);
      }
    winning_.push_back(std::move(win));
    losing_.push_back(std::move(lose));
    dealt_.push_back(std::move(deal));
  }
}

template <int Hands>
void Walker::walk_down(int root, int player, const double* strategy) {
  const int last = decisions_before_[player][game_.nodes[root].after];
  for (int d = decisions_before_[player][root]; d < last; ++d) {
    const int index = decisions_[player][d];
    const Node& node = game_.nodes[index];
    const int hands = Hands ? Hands : node.hands[player];
    const double* __restrict here = reach(player, index);
    const double* __restrict play = strategy + node.offset;
    if (node.kind == Kind::kOpen) {
      for (int a = 0; a < node.actions; ++a) {
        double* __restrict next = mutable_reach(player, node.children[a]);
        for (int h = 0; h < hands; ++h) next[h] = here[h] * play[a * hands + h];
      }
    } else {
      double* next = mutable_reach(player, node.children[0]);
      for (int h = 0; h < hands; ++h)
        for (int a = 0; a < node.actions; ++a)
          next[h * node.actions + a] = here[h] * play[a * hands + h];
    }
  }
}

template <int Hands, Walker::Mode mode>
void Walker::own_open(const Node& node, int index, int player, double step) {
  const int hands = Hands ? Hands : node.hands[player], actions = node.actions;
  double* __restrict out = mutable_value(index);
  double* __restrict play = plan_.data() + node.offset;
  if constexpr (mode == Mode::kBest) {
    const double* __restrict first = value(node.children[0]);
    for (int h = 0; h < hands; ++h) out[h] = first[h];
    for (int a = 1; a < actions; ++a) {
      const double* __restrict next = value(node.children[a]);
      for (int h = 0; h < hands; ++h) out[h] = std::max(out[h], next[h]);
    }
    return;
  }
  for (int h = 0; h < hands; ++h) out[h] = 0;
  for (int a = 0; a < actions; ++a) {
    const double* __restrict next = value(node.children[a]);
    for (int h = 0; h < hands; ++h) out[h] += play[a * hands + h] * next[h];
  }
  if constexpr (mode == Mode::kImprove) {
    double* __restrict regret = regrets_.data() + node.offset;
    double* __restrict total = totals_.data() + node.offset;
    const double* __restrict own = reach(player, index);
    for (int a = 0; a < actions; ++a) {
      const double* __restrict next = value(node.children[a]);
      for (int h = 0; h < hands; ++h) {
        const int at = a * hands + h;
        regret[at] = std::max(regret[at] + (next[h] - out[h]), 0.0);
        total[at] += step * own[h] * play[at];
      }
    }
    normalise<Hands>(regret, actions, hands, play, sums_.data());
  }
}

template <Walker::Mode mode>
void Walker::own_hidden(const Node& node, int index, int player, double step) {
  const int hands = node.hands[player], actions = node.actions;
  double* out = mutable_value(index);
  double* play = plan_.data() + node.offset;
  const double* next = value(node.children[0]);
  for (int h = 0; h < hands; ++h) {
    const double* options = next + h * actions;
    if constexpr (mode == Mode::kBest) {
      out[h] = *std::max_element(options, options + actions);
    } else {
      out[h] = 0;
      for (int a = 0; a < actions; ++a) out[h] += play[a * hands + h] * options[a];
    }
  }
  if constexpr (mode == Mode::kImprove) {
    double *regret = regrets_.data() + node.offset, *total = totals_.data() + node.offset;
    const double* own = reach(player, index);
    for (int h = 0; h < hands; ++h)
      for (int a = 0; a < actions; ++a) {
        const int at = a * hands + h;
        regret[at] = std::max(regret[at] + (next[h * actions + a] - out[h]), 0.0);
        total[at] += step * own[h] * play[at];
      }
    normalise<0>(regret, actions, hands, play, sums_.data());
  }
}

template <int Hands, Walker::Mode mode, class End>
void Walker::walk_up(int root, int player, double step, const End& end) {
  for (int index = game_.nodes[root].after; index-- > root;) {
    const Node& node = game_.nodes[index];
    if (node.player == player) {
      if (node.kind == Kind::kOpen) {
        own_open<Hands, mode>(node, index, player, step);
      } else {
        own_hidden<mode>(node, index, player, step);
      }
      continue;
    }
    const int hands = Hands ? Hands : node.hands[player];
    double* __restrict out = mutable_value(index);
    if (node.kind == Kind::kEnd) {
      end(node, index, out);
      continue;
    }
    // the other player's choices, and chance, are already inside the reach at the endings
    const double* __restrict first = value(node.children[0]);
    for (int h = 0; h < hands; ++h) out[h] = first[h];
    for (size_t c = 1; c < node.children.size(); ++c) {
      const double* __restrict next = value(node.children[c]);
      for (int h = 0; h < hands; ++h) out[h] += next[h];
    }
  }
}

template <int Hands, Walker::Mode mode>
void Walker::walk_up(int root, int player, double step) {
  walk_up<Hands, mode>(root, player, step, [&](const Node& node, int index, double* out) {
    const Pairs& pairs = game_.tables[node.payoff];
    const double* theirs = reach(1 - player, index);
    if constexpr (Hands > 0) {
      square_payoff<Hands>(pairs.table[player].data(), player == 0 ? node.scale : -node.scale,
                           theirs, out);
    } else {
      std::fill(out, out + node.hands[player], 0.0);
      add_payoff(pairs, player, node.scale, theirs, out);
    }
  });
}

void Walker::solve(int root, const Start& start, const std::vector<int>& budgets,
                   const Snapshot& keep, const double* first_regrets) {
  const long from = first_number(root), to = last_number(root);
  std::fill(regrets_.begin() + from, regrets_.begin() + to, 0.0);
  std::fill(totals_.begin() + from, totals_.begin() + to, 0.0);
  if (first_regrets) std::copy(first_regrets + from, first_regrets + to, regrets_.begin() + from);
  with_hands(same_hands_, [&](auto hands) { run<hands()>(root, start, budgets, keep); });
}

template <int Hands>
void Walker::to_strategy(int root, const std::vector<double>& weights,
                         std::vector<double>& strategy) {
  for (int i = root; i < game_.nodes[root].after; ++i) {
    const Node& node = game_.nodes[i];
    if (node.player < 0) continue;
    normalise<Hands>(weights.data() + node.offset, node.actions, node.hands[node.player],
                     strategy.data() + node.offset, sums_.data());
  }
}

template <int Hands>
void Walker::run(int root, const Start& start, const std::vector<int>& budgets,
                 const Snapshot& keep) {
  to_strategy<Hands>(root, regrets_, plan_);
  for (int p = 0; p < kPlayers; ++p)
    std::copy(start.reach[p].begin(), start.reach[p].end(), mutable_reach(p, root));
  const bool safe = start.entrance != Entrance::kTrusted;
  std::optional<Door> door;
  if (safe) door.emplace(start, weight_of_hands(root, start.guest));
  if (safe) door->enter(mutable_reach(start.guest, root));
  for (int p = 0; p < kPlayers; ++p) walk_down<Hands>(root, p, plan_.data());

  size_t place = 0;
  for (int step = 1; place < budgets.size(); ++step) {
    for (int p = 0; p < kPlayers; ++p) {
      walk_up<Hands, Mode::kImprove>(root, p, step);
      if (safe && p == start.guest) {
        door->learn(value(root));
        door->enter(mutable_reach(p, root));
      }
      walk_down<Hands>(root, p, plan_.data());
    }
    if (step != budgets[place]) continue;
    to_strategy<Hands>(root, totals_, average_);
    keep(static_cast<int>(place++), average_.data());
  }
}

void Walker::follow(int root, int player, const std::vector<double>& start,
                    const double* strategy) {
  std::copy(start.begin(), start.end(), mutable_reach(player, root));
  with_hands(same_hands_, [&](auto hands) { walk_down<hands()>(root, player, strategy); });
  const int last = decisions_before_[player][game_.nodes[root].after];
  for (int d = decisions_before_[player][root]; d < last; ++d) {
    const Node& node = game_.nodes[decisions_[player][d]];
    const long size = static_cast<long>(node.actions) * node.hands[player];
    std::copy(strategy + node.offset, strategy + node.offset + size, plan_.begin() + node.offset);
  }
}

void Walker::best_values(int root, int player) {
  with_hands(same_hands_, [&](auto hands) { walk_up<hands(), Mode::kBest>(root, player, 0); });
}

void Walker::own_values(int root, int player) {
  with_hands(same_hands_, [&](auto hands) { walk_up<hands(), Mode::kOwn>(root, player, 0); });
}

void Walker::own_shares(int player, double payoff) {
  const double seen = player == 0 ? payoff : -payoff;  // from the first player's side
  walk_up<0, Mode::kOwn>(0, player, 0, [&](const Node& node, int index, double* out) {
    std::fill(out, out + node.hands[player], 0.0);
    if (std::abs(node.scale) != std::abs(payoff)) return;
    const bool wins = (seen > 0) == (node.scale > 0);
    const Pairs& pairs = (wins ? winning_ : losing_)[node.payoff];
    add_payoff(pairs, player, player == 0 ? 1.0 : -1.0, reach(1 - player, index), out);
  });
}

void Walker::own_lengths(int player) {
  // first the chance of being at each node, then the positions from there on
  walk_up<0, Mode::kOwn>(0, player, 0, [&](const Node& node, int index, double* out) {
    std::fill(out, out + node.hands[player], 0.0);
    add_payoff(dealt_[node.payoff], player, player == 0 ? 1.0 : -1.0, reach(1 - player, index),
               out);
  });
  const std::vector<double> here = value_;
  for (int index = game_.nodes[0].after; index-- > 0;) {
    const Node& node = game_.nodes[index];
    if (node.kind == Kind::kEnd) continue;  // already one position
    double* out = mutable_value(index);
    if (node.player == player) {
      own_turn<Mode::kOwn>(node, index, player);
    } else {
      std::fill(out, out + node.hands[player], 0.0);
      for (int child : node.children)
        for (int h = 0; h < node.hands[player]; ++h) out[h] += value(child)[h];
    }
    if (node.positions > 0)
      for (int h = 0; h < node.hands[player]; ++h) out[h] += here[index * stride_ + h];
  }
}

template <Walker::Mode mode>
void Walker::own_turn(const Node& node, int index, int player) {
  if (node.kind == Kind::kOpen) {
    own_open<0, mode>(node, index, player, 0);
  } else {
    own_hidden<mode>(node, index, player, 0);
  }
}

double Walker::chance(int index) const {
  const Pairs& deal = game_.tables[game_.nodes[index].deal];
  const double *first = reach(0, index), *second = reach(1, index);
  double total = 0;
  for (const Entry& e : deal.list) total += e.value * first[e.first] * second[e.second];
  if (deal.table[0].empty()) return total;
  for (int j = 0; j < deal.hands[1]; ++j)
    for (int i = 0; i < deal.hands[0]; ++i)
      total += deal.table[0][static_cast<size_t>(j) * deal.hands[0] + i] * first[i] * second[j];
  return total;
}

std::vector<double> Walker::weight_of_hands(int index, int player) const {
  std::vector<double> weight(game_.nodes[index].hands[player], 0.0);
  const double sign = player == 0 ? 1.0 : -1.0;  // cancels the change of sides in add_payoff
  add_payoff(game_.tables[game_.nodes[index].deal], player, sign, reach(1 - player, index),
             weight.data());
  return weight;
}

double Walker::best_response(int player, const double* strategy) {
  const Node& top = game_.nodes[0];
  follow(0, 1 - player, std::vector<double>(top.hands[1 - player], 1.0), strategy);
  best_values(0, player);
  double total = 0;
  for (int h = 0; h < top.hands[player]; ++h) total += value(0)[h];
  return total;
}

double Walker::loss(const double* strategy) {
  return (best_response(0, strategy) + best_response(1, strategy)) / 2;
}

}  // namespace overthink
