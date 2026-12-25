// What Python may call. Counting positions and scoring a given strategy always work. Training
// and thinking on a locked game are refused.

#include <algorithm>
#include <exception>
#include <string>
#include <vector>

#include "game.hpp"
#include "locks.hpp"
#include "network_training.hpp"
#include "sampled.hpp"
#include "think.hpp"
#include "walker.hpp"

#ifndef OVERTHINK_VERSION
#define OVERTHINK_VERSION "unknown"
#endif

using namespace overthink;

namespace {

enum Code { kDone = 0, kLocked = 1, kFailed = 2 };

struct Solver {
  Solver(const std::string& family, int size, const std::string& where)
      : game(make_game(family, size)), walker(game), thinker(game), repository(where) {}
  bool refuses() const {
    return is_locked(game.family, game.size) && !locked_games_are_open(repository);
  }
  Game game;
  Walker walker;
  Thinker thinker;
  std::string repository;
};

template <class Work>
int guarded(void* pointer, const Work& work) {
  try {
    Solver& solver = *static_cast<Solver*>(pointer);
    if (solver.refuses()) return kLocked;
    work(solver);
    return kDone;
  } catch (const std::exception&) {
    return kFailed;
  }
}

// Losses and costs, and the strategies too if there is room for them.
void write(const std::vector<Thought>& thoughts, double* losses, double* positions,
           double* strategies) {
  for (const Thought& thought : thoughts) {
    *losses++ = thought.loss;
    *positions++ = thought.positions_per_hand;
    if (strategies)
      strategies = std::copy(thought.strategy.begin(), thought.strategy.end(), strategies);
  }
}

}  // namespace

extern "C" {

const char* overthink_version() { return OVERTHINK_VERSION; }

void* overthink_open(const char* family, int size, const char* repository) {
  try {
    return new Solver(family, size, repository);
  } catch (const std::exception&) {
    return nullptr;
  }
}

void overthink_close(void* solver) { delete static_cast<Solver*>(solver); }

int overthink_refuses(void* solver) { return static_cast<Solver*>(solver)->refuses(); }

long overthink_strategy_size(void* solver) {
  return static_cast<Solver*>(solver)->game.strategy_size;
}

long overthink_node_count(void* solver) {
  return static_cast<long>(static_cast<Solver*>(solver)->game.nodes.size());
}

double overthink_positions(void* solver) {
  return static_cast<Solver*>(solver)->game.positions_below(0);
}

// Seven numbers per node: kind, player, parent, actions, hands of each player, and where its
// numbers start in a strategy.
void overthink_nodes(void* solver, long* out) {
  for (const Node& node : static_cast<Solver*>(solver)->game.nodes) {
    const long row[] = {static_cast<long>(node.kind), node.player,   node.parent, node.actions,
                        node.hands[0],                node.hands[1], node.offset};
    out = std::copy(std::begin(row), std::end(row), out);
  }
}

// What a perfect opponent wins in each seat.
void overthink_score(void* solver, const double* strategy, double* out) {
  Walker& walker = static_cast<Solver*>(solver)->walker;
  for (int player = 0; player < kPlayers; ++player) out[player] = walker.best_response(player, strategy);
}

// CFR+ from the start of the game. `first_regrets` may be null, for even play.
int overthink_train_full(void* pointer, const double* first_regrets, const int* levels, int count,
                         double* strategies) {
  return guarded(pointer, [&](Solver& solver) {
    const long size = solver.game.strategy_size;
    Start start;
    for (int p = 0; p < kPlayers; ++p) start.reach[p].assign(solver.game.nodes[0].hands[p], 1.0);
    const auto keep = [&](int place, const double* average) {
      std::copy(average, average + size, strategies + place * size);
    };
    solver.walker.solve(0, start, std::vector<int>(levels, levels + count), keep, first_regrets);
  });
}

// Levels are positions visited in all, which rise. `visited` says how many it really was.
int overthink_train_sampled(void* pointer, unsigned long seed, int cut_at_zero,
                            int later_counts_more, const double* levels, int count,
                            double* strategies, double* visited) {
  return guarded(pointer, [&](Solver& solver) {
    const SampledRecipe recipe{cut_at_zero != 0, later_counts_more != 0};
    SampledTrainer trainer(solver.game, seed, recipe);
    for (int i = 0; i < count; ++i) {
      trainer.train_until(levels[i]);
      trainer.average(strategies + i * solver.game.strategy_size);
      visited[i] = trainer.visited();
    }
  });
}

int overthink_train_network(void* pointer, unsigned long seed, int hidden, int hands_per_round,
                            int batches, int batch_size, double learning_rate, int memory,
                            const double* levels, int count, double* strategies, double* visited,
                            double* arithmetic) {
  return guarded(pointer, [&](Solver& solver) {
    const NetworkRecipe recipe{hidden, hands_per_round, batches, batch_size, learning_rate, memory};
    NetworkTrainer trainer(solver.game, seed, recipe);
    for (int i = 0; i < count; ++i) {
      trainer.train_until(levels[i]);
      trainer.average(strategies + i * solver.game.strategy_size);
      visited[i] = trainer.visited();
      arithmetic[i] = trainer.arithmetic();
    }
  });
}

int overthink_think(void* pointer, const double* strategy, int kind, int timing, const int* budgets,
                    int count, double nudge, double* losses, double* positions,
                    double* strategies) {
  return guarded(pointer, [&](Solver& solver) {
    solver.thinker.break_ties(nudge);
    write(solver.thinker.think(strategy, static_cast<Thinking>(kind), static_cast<Timing>(timing),
                               std::vector<int>(budgets, budgets + count)),
          losses, positions, strategies);
  });
}

// The one-step update. The last loss, position count and strategy are the exact version.
int overthink_one_step(void* pointer, const double* strategy, double step_size, double pull_to_even,
                       const int* budgets, int count, double* losses, double* positions,
                       double* strategies) {
  return guarded(pointer, [&](Solver& solver) {
    const OneStep settings{step_size, pull_to_even};
    std::vector<Thought> thoughts;
    if (count > 0)
      thoughts = solver.thinker.one_step(strategy, std::vector<int>(budgets, budgets + count), settings);
    thoughts.push_back(solver.thinker.one_step_exact(strategy, settings));
    write(thoughts, losses, positions, strategies);
  });
}

}  // extern "C"
