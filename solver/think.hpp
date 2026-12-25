// Every kind of thinking, once a hand or right before each own move.
#pragma once

#include <vector>

#include "walker.hpp"

namespace overthink {

enum class Thinking : int {
  kSimple = 0,
  kResolving = 1,
  kMaxMargin = 2,
  kResolvingWithPrior = 3,
};
enum class Timing : int { kOnce = 0, kEveryMove = 1 };

// The bot after thinking, for one budget.
struct Thought {
  std::vector<double> strategy;
  double loss = 0;
  double positions_per_hand = 0;  // averaged over both seats
};

// Settings of the one-step update (arXiv 2304.13138).
struct OneStep {
  double step_size = 1.0;     // in shares of the largest payoff in the game
  double pull_to_even = 0.0;  // how strongly it is pulled towards even play
};

class Thinker {
 public:
  explicit Thinker(const Game& game);

  // One `Thought` per rising budget, in steps per plan.
  std::vector<Thought> think(const double* trained, Thinking kind, Timing timing,
                             const std::vector<int>& budgets);
  // Budgets are playouts for each legal move. Always before every move. Gives what the bot plays
  // on average over all the ways the playouts can go.
  std::vector<Thought> one_step(const double* trained, const std::vector<int>& budgets,
                                const OneStep& settings);
  // The same with exact values instead of sampled playouts.
  Thought one_step_exact(const double* trained, const OneStep& settings);

  // Only for comparing two solvers. Many hands are exactly indifferent between two moves, or
  // between leaving and staying, and then rounding decides. A nudge breaks such ties: plans
  // start with this times the trained strategy as regrets, the opponent's choice at the door
  // with this times its guessed reach, and every promise rises by this many chips.
  void break_ties(double nudge) { nudge_ = nudge; }

 private:
  // A decision the bot thinks about, and where the plan for it begins.
  struct Spot {
    int decision, root;
    bool first;             // this seat's first own decision after the opening
    std::vector<int> next;  // this seat's next spots
  };
  // What a seat knows when it starts a plan: who may be here, and what it has promised.
  struct Beliefs {
    std::vector<double> reach[kPlayers];
    std::vector<double> promised;
  };
  using Budgets = std::vector<int>;

  void find_spots();
  bool is_safe() const { return kind_ != Thinking::kSimple; }
  Beliefs beliefs_at(int root, int seat) const;
  void follow_all(const double* strategy);
  void follow_from(int root, const Beliefs& beliefs, const double* strategy);
  void solve(int root, const Beliefs& beliefs, int seat, const Budgets& budgets,
             const Snapshot& keep);
  void copy_numbers(int root, const double* from, std::vector<double>& to) const;
  void copy_decision(int decision, const double* from, std::vector<double>& to) const;
  void think_once(int seat, const Budgets& budgets, std::vector<Thought>& thoughts);
  void think_every_move(int seat, const Budgets& budgets, std::vector<Thought>& thoughts);
  void plan_next(int spot, int seat, int budget, const Beliefs& here,
                 const std::vector<double>& plan, std::vector<double>& played);
  double plan_positions(int root, int budget) const;
  void score(std::vector<Thought>& thoughts, Timing timing, const Budgets& budgets);

  std::vector<double> possible_payoffs() const;
  void read_values(int seat, std::vector<double>& out) const;
  template <class Results>
  void update_everywhere(const double* trained, const OneStep& settings, const Results& results,
                         std::vector<double>& played);
  double playout_positions(const Spot& spot, int seat, const std::vector<double>& lengths) const;
  void score_one_step(const double* trained, Thought& thought, bool exact, int budget);

  const Game& game_;
  Walker walker_;
  std::vector<Spot> spots_[kPlayers];
  Thinking kind_ = Thinking::kSimple;
  double nudge_ = 0;
  std::vector<double> head_start_;  // the first regrets of every plan, empty for even play
};

}  // namespace overthink
