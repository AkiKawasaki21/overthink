// Training small neural networks on sampled hands, in the style of Deep CFR (Brown et al.,
// 2019). One network per player guesses how much each move has been regretted so far. A third
// one learns the average strategy, and that is the bot.
#pragma once

#include <cstdint>
#include <vector>

#include "dealer.hpp"
#include "network.hpp"

namespace overthink {

struct NetworkRecipe {
  int hidden;           // size of each of the two hidden layers
  int hands_per_round;  // sampled per player between rounds of learning
  int batches;          // per network and round
  int batch_size;
  double learning_rate;
  int memory;  // examples kept per network, chosen evenly over all rounds
};

class NetworkTrainer {
 public:
  NetworkTrainer(const Game& game, std::uint64_t seed, const NetworkRecipe& recipe);

  // Learns on until this many positions have been visited. Every example learned from counts as
  // a visit too.
  void train_until(double positions);
  void average(double* strategy);
  double visited() const { return visited_; }
  double arithmetic() const { return arithmetic_; }

 private:
  // Examples a network learns from, kept so that every one ever seen is equally likely.
  struct Memory {
    std::vector<int> situation;
    std::vector<float> round, target;
    long seen = 0;
  };

  void remember(Memory& memory, int situation, const double* values, int actions);
  const double* plan(int player, int situation, int actions);
  double walk(int node, Hands hands, int player);
  void learn(Network& network, const Memory& memory, bool is_strategy);
  void learn_from(Network& network, const Memory& memory, size_t example, bool is_strategy);
  // Turns answers into a strategy over the legal moves.
  void to_chances(const std::vector<int>& moves, std::vector<float>& answers) const;

  const Game& game_;
  Dealer dealer_;
  Random random_;
  NetworkRecipe recipe_;
  double largest_payoff_ = 0;
  // a situation is a decision and a hand
  std::vector<int> first_situation_;            // of each node
  std::vector<std::vector<int>> facts_;         // of each situation
  std::vector<const std::vector<int>*> moves_;  // which answer each move is
  std::vector<Network> regret_;                 // per player
  std::vector<Network> strategy_;               // just one
  Memory regret_memory_[kPlayers], strategy_memory_;
  std::vector<double> plan_;  // worked out at most once between two rounds of learning
  std::vector<int> planned_in_;
  std::vector<float> answers_, push_;
  int round_ = 0, stamp_ = 0;
  double visited_ = 0, arithmetic_ = 0;
};

}  // namespace overthink
