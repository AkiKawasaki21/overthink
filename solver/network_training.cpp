#include "network_training.hpp"

#include <algorithm>
#include <cmath>

namespace overthink {
namespace {

constexpr int kLearnCost = 3;  // learning from an example costs about three answers

}  // namespace

NetworkTrainer::NetworkTrainer(const Game& game, std::uint64_t seed, const NetworkRecipe& recipe)
    : game_(game), dealer_(game), random_(seed), recipe_(recipe) {
  for (int index = 0; index < static_cast<int>(game.nodes.size()); ++index) {
    const Node& node = game.nodes[index];
    first_situation_.push_back(static_cast<int>(facts_.size()));
    largest_payoff_ = std::max(largest_payoff_, std::abs(node.scale));
    if (node.player < 0) continue;
    for (int hand = 0; hand < node.hands[node.player]; ++hand) {
      std::vector<int> facts = game.private_facts(index, node.player, hand);
      facts.insert(facts.end(), node.facts.begin(), node.facts.end());
      facts_.push_back(std::move(facts));
      moves_.push_back(&node.moves);
    }
  }
  for (int player = 0; player < kPlayers; ++player)
    regret_.emplace_back(game.fact_count, recipe.hidden, game.move_count, random_);
  strategy_.emplace_back(game.fact_count, recipe.hidden, game.move_count, random_);
  plan_.assign(facts_.size() * kMostActions, 0.0);
  planned_in_.assign(facts_.size(), -1);
  answers_.assign(game.move_count, 0.0f);
  push_.assign(game.move_count, 0.0f);
}

void NetworkTrainer::train_until(double positions) {
  while (visited_ < positions) {
    ++round_;
    for (int player = 0; player < kPlayers; ++player) {
      ++stamp_;
      for (int hand = 0; hand < recipe_.hands_per_round; ++hand)
        walk(0, dealer_.deal(random_), player);
      learn(regret_[player], regret_memory_[player], false);
    }
    learn(strategy_[0], strategy_memory_, true);
  }
}

// Regret matching on the network's guesses. If nothing is regretted, the best guess is played.
const double* NetworkTrainer::plan(int player, int situation, int actions) {
  double* chances = plan_.data() + static_cast<size_t>(situation) * kMostActions;
  if (planned_in_[situation] == stamp_) return chances;
  planned_in_[situation] = stamp_;
  const std::vector<int>& moves = *moves_[situation];
  regret_[player].answer(facts_[situation], answers_.data());
  arithmetic_ += regret_[player].arithmetic(facts_[situation].size());
  double total = 0;
  int best = 0;
  for (int a = 0; a < actions; ++a) {
    if (answers_[moves[a]] > answers_[moves[best]]) best = a;
    total += chances[a] = std::max(answers_[moves[a]], 0.0f);
  }
  for (int a = 0; a < actions; ++a) chances[a] = total > 0 ? chances[a] / total : a == best;
  return chances;
}

void NetworkTrainer::remember(Memory& memory, int situation, const double* values, int actions) {
  const size_t width = game_.move_count;
  size_t at = static_cast<size_t>(memory.seen++);
  if (at < static_cast<size_t>(recipe_.memory)) {
    memory.situation.push_back(0), memory.round.push_back(0);
    memory.target.resize(memory.target.size() + width);
  } else {
    at = static_cast<size_t>(random_.uniform() * static_cast<double>(memory.seen));
    if (at >= static_cast<size_t>(recipe_.memory)) return;
  }
  memory.situation[at] = situation;
  memory.round[at] = static_cast<float>(round_);
  for (int a = 0; a < actions; ++a)
    memory.target[at * width + (*moves_[situation])[a]] = static_cast<float>(values[a]);
}

// What `player` wins from here on. Remembers its regrets and the other player's strategy.
double NetworkTrainer::walk(int index, Hands hands, int player) {
  const Node& node = game_.nodes[index];
  visited_ += node.positions > 0;
  if (node.kind == Kind::kEnd) {
    const double paid = dealer_.payoff(index, hands);
    return player == 0 ? paid : -paid;
  }
  if (node.kind == Kind::kReveal) return walk(dealer_.reveal(random_, index, hands), hands, player);
  const int situation = first_situation_[index] + hands[node.player];
  double chances[kMostActions];
  std::copy_n(plan(node.player, situation, node.actions), node.actions, chances);
  if (node.player != player) {
    if (node.actions > 1) remember(strategy_memory_, situation, chances, node.actions);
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
  for (int a = 0; a < node.actions; ++a) values[a] = (values[a] - average) / largest_payoff_;
  if (node.actions > 1) remember(regret_memory_[player], situation, values, node.actions);
  return average;
}

void NetworkTrainer::to_chances(const std::vector<int>& moves, std::vector<float>& answers) const {
  float top = answers[moves[0]], total = 0;
  for (int move : moves) top = std::max(top, answers[move]);
  for (int move : moves) total += answers[move] = std::exp(answers[move] - top);
  for (int move : moves) answers[move] /= total;
}

// Later rounds count more, in step with how CFR+ averages.
void NetworkTrainer::learn_from(Network& network, const Memory& memory, size_t example,
                                bool is_strategy) {
  const int situation = memory.situation[example];
  const std::vector<int>& moves = *moves_[situation];
  const float* target = memory.target.data() + example * static_cast<size_t>(game_.move_count);
  const float weight = 2 * memory.round[example] / static_cast<float>(round_) /
                       static_cast<float>(recipe_.batch_size);
  network.answer(facts_[situation], answers_.data());
  std::fill(push_.begin(), push_.end(), 0.0f);
  if (is_strategy) to_chances(moves, answers_);
  const float slope = is_strategy ? 1.0f : 2.0f;  // of the log loss, and of squared error
  for (int move : moves) push_[move] = weight * slope * (answers_[move] - target[move]);
  network.push(facts_[situation], push_.data());
  arithmetic_ += kLearnCost * network.arithmetic(facts_[situation].size());
}

void NetworkTrainer::learn(Network& network, const Memory& memory, bool is_strategy) {
  if (memory.situation.empty()) return;
  const double count = static_cast<double>(memory.situation.size());
  for (int batch = 0; batch < recipe_.batches; ++batch) {
    for (int i = 0; i < recipe_.batch_size; ++i)
      learn_from(network, memory, static_cast<size_t>(random_.uniform() * count), is_strategy);
    network.step(recipe_.learning_rate);
  }
  visited_ += static_cast<double>(recipe_.batches) * recipe_.batch_size;
}

void NetworkTrainer::average(double* strategy) {
  for (size_t index = 0; index < game_.nodes.size(); ++index) {
    const Node& node = game_.nodes[index];
    if (node.player < 0) continue;
    const int hands = node.hands[node.player];
    for (int h = 0; h < hands; ++h) {
      strategy_[0].answer(facts_[first_situation_[index] + h], answers_.data());
      double total = 0;
      to_chances(node.moves, answers_);
      for (int move : node.moves) total += answers_[move];
      for (int a = 0; a < node.actions; ++a)
        strategy[node.offset + a * hands + h] = answers_[node.moves[a]] / total;
    }
  }
}

}  // namespace overthink
