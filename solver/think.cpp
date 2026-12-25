#include "think.hpp"

#include <algorithm>

namespace overthink {
namespace {

constexpr int kWalksPerStep = 2;
constexpr int kDoorPositions = 2;  // a safe plan adds the choice to leave, and leaving

Entrance entrance_of(Thinking kind) {
  switch (kind) {
    case Thinking::kResolving: return Entrance::kLeaveOrStay;
    case Thinking::kMaxMargin: return Entrance::kPickHand;
    case Thinking::kResolvingWithPrior: return Entrance::kPriorStay;
    default: return Entrance::kTrusted;
  }
}

}  // namespace

Thinker::Thinker(const Game& game) : game_(game), walker_(game) { find_spots(); }

void Thinker::find_spots() {
  std::vector<int> spot_at(game_.nodes.size(), -1);
  for (int index = 0; index < static_cast<int>(game_.nodes.size()); ++index) {
    const Node& node = game_.nodes[index];
    // a turn with one legal move is not a decision
    if (node.player < 0 || node.opening || node.actions < 2) continue;
    // a card chosen face down is chosen by both at once, so both plan from the first chooser
    const bool second_of_two = node.kind == Kind::kHidden && node.player == 1;
    int last = -1;
    for (int above = node.parent; above >= 0 && last < 0; above = game_.nodes[above].parent)
      if (game_.nodes[above].player == node.player) last = spot_at[above];
    std::vector<Spot>& own = spots_[node.player];
    spot_at[index] = static_cast<int>(own.size());
    if (last >= 0) own[last].next.push_back(spot_at[index]);
    own.push_back({index, second_of_two ? node.parent : index, last < 0, {}});
  }
}

// Read off the last walk: who may be at `root` and, for safe kinds, what each hand of the
// opponent could win there.
Thinker::Beliefs Thinker::beliefs_at(int root, int seat) const {
  Beliefs found;
  for (int p = 0; p < kPlayers; ++p) {
    const double* reach = walker_.reach(p, root);
    found.reach[p].assign(reach, reach + game_.nodes[root].hands[p]);
  }
  if (!is_safe()) return found;
  const double* value = walker_.value(root);
  found.promised.assign(value, value + game_.nodes[root].hands[1 - seat]);
  return found;
}

void Thinker::follow_all(const double* strategy) {
  for (int p = 0; p < kPlayers; ++p)
    walker_.follow(0, p, std::vector<double>(game_.nodes[0].hands[p], 1.0), strategy);
}

void Thinker::follow_from(int root, const Beliefs& beliefs, const double* strategy) {
  for (int p = 0; p < kPlayers; ++p) walker_.follow(root, p, beliefs.reach[p], strategy);
}

// Makes the seat's plan from `root` on.
void Thinker::solve(int root, const Beliefs& beliefs, int seat, const Budgets& budgets,
                    const Snapshot& keep) {
  Start start;
  start.entrance = entrance_of(kind_);
  start.guest = 1 - seat;
  for (int p = 0; p < kPlayers; ++p) start.reach[p] = beliefs.reach[p];
  start.promised = beliefs.promised;
  start.nudge = nudge_;
  walker_.solve(root, start, budgets, keep, head_start_.empty() ? nullptr : head_start_.data());
}

void Thinker::copy_numbers(int root, const double* from, std::vector<double>& to) const {
  std::copy(from + walker_.first_number(root), from + walker_.last_number(root),
            to.begin() + walker_.first_number(root));
}

void Thinker::copy_decision(int decision, const double* from, std::vector<double>& to) const {
  const Node& node = game_.nodes[decision];
  const long size = static_cast<long>(node.actions) * node.hands[node.player];
  std::copy(from + node.offset, from + node.offset + size, to.begin() + node.offset);
}

// One plan per situation where the opening ends, followed to the end of the hand. A simple plan
// is the same from both seats, so it serves both.
void Thinker::think_once(int seat, const Budgets& budgets, std::vector<Thought>& thoughts) {
  std::vector<Beliefs> beliefs;
  for (int root : game_.thinking_starts) beliefs.push_back(beliefs_at(root, seat));
  for (size_t i = 0; i < beliefs.size(); ++i) {
    const int root = game_.thinking_starts[i];
    const auto keep = [&](int place, const double* plan) {
      for (int node = root; node < game_.nodes[root].after; ++node) {
        const int player = game_.nodes[node].player;
        if (player == seat || (player >= 0 && !is_safe()))
          copy_decision(node, plan, thoughts[place].strategy);
      }
    };
    solve(root, beliefs[i], seat, budgets, keep);
  }
}

// The first plan starts from the trained bot's beliefs and promises, later ones from the last
// plan's. Only the decision at hand is ever played from a plan.
void Thinker::think_every_move(int seat, const Budgets& budgets, std::vector<Thought>& thoughts) {
  std::vector<int> first;
  std::vector<Beliefs> beliefs;
  for (size_t i = 0; i < spots_[seat].size(); ++i) {
    if (!spots_[seat][i].first) continue;
    first.push_back(static_cast<int>(i));
    beliefs.push_back(beliefs_at(spots_[seat][i].root, seat));
  }
  for (size_t i = 0; i < first.size(); ++i) {
    const Spot& spot = spots_[seat][first[i]];
    std::vector<std::vector<double>> plans(budgets.size(),
                                           std::vector<double>(game_.strategy_size));
    solve(spot.root, beliefs[i], seat, budgets,
          [&](int place, const double* plan) { copy_numbers(spot.root, plan, plans[place]); });
    for (size_t b = 0; b < budgets.size(); ++b) {
      copy_decision(spot.decision, plans[b].data(), thoughts[b].strategy);
      plan_next(first[i], seat, budgets[b], beliefs[i], plans[b], thoughts[b].strategy);
    }
  }
}

// Every later decision of one seat, each planned from what the last plan left behind.
void Thinker::plan_next(int spot, int seat, int budget, const Beliefs& here,
                        const std::vector<double>& plan, std::vector<double>& played) {
  const Spot& from = spots_[seat][spot];
  if (from.next.empty()) return;
  follow_from(from.root, here, plan.data());
  if (is_safe()) walker_.best_values(from.root, 1 - seat);
  std::vector<Beliefs> beliefs;
  for (int next : from.next) beliefs.push_back(beliefs_at(spots_[seat][next].root, seat));
  std::vector<double> next_plan(plan.size());
  for (size_t i = 0; i < from.next.size(); ++i) {
    const Spot& to = spots_[seat][from.next[i]];
    solve(to.root, beliefs[i], seat, {budget},
          [&](int, const double* average) { copy_numbers(to.root, average, next_plan); });
    copy_decision(to.decision, next_plan.data(), played);
    plan_next(from.next[i], seat, budget, beliefs[i], next_plan, played);
  }
}

std::vector<Thought> Thinker::think(const double* trained, Thinking kind, Timing timing,
                                    const std::vector<int>& budgets) {
  kind_ = kind;
  head_start_.assign(trained, trained + (nudge_ != 0 ? game_.strategy_size : 0));
  for (double& regret : head_start_) regret *= nudge_;
  std::vector<Thought> thoughts(budgets.size());
  for (Thought& thought : thoughts)
    thought.strategy.assign(trained, trained + game_.strategy_size);
  for (int seat = 0; seat < kPlayers; ++seat) {
    follow_all(trained);
    if (is_safe()) walker_.best_values(0, 1 - seat);
    if (timing == Timing::kOnce) {
      think_once(seat, budgets, thoughts);
      if (!is_safe()) break;
    } else {
      think_every_move(seat, budgets, thoughts);
    }
  }
  score(thoughts, timing, budgets);
  return thoughts;
}

// What one plan costs. Safe kinds also pay for the opponent's choice at the door, and for one
// walk to work out the promises.
double Thinker::plan_positions(int root, int budget) const {
  const double below = game_.positions_below(root);
  if (!is_safe()) return budget * kWalksPerStep * below;
  const double door = kDoorPositions * game_.nodes[root].pairs;
  return budget * kWalksPerStep * (below + door) + below;
}

void Thinker::score(std::vector<Thought>& thoughts, Timing timing, const Budgets& budgets) {
  for (size_t b = 0; b < budgets.size(); ++b) {
    follow_all(thoughts[b].strategy.data());
    double positions = 0;
    if (timing == Timing::kOnce) {  // whichever seat the bot has, it plans when the opening ends
      for (int root : game_.thinking_starts)
        positions += walker_.chance(root) * plan_positions(root, budgets[b]);
    } else {
      for (const auto& own : spots_)
        for (const Spot& spot : own)
          positions += walker_.chance(spot.root) * plan_positions(spot.root, budgets[b]) / kPlayers;
    }
    thoughts[b].positions_per_hand = positions;
    thoughts[b].loss = walker_.loss(thoughts[b].strategy.data());
  }
}

}  // namespace overthink
