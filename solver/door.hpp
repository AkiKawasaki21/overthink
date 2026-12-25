// What makes a plan safe: the opponent may choose whether, or with which hand, to play against
// it, after every hand was promised what it could already win.
#pragma once

#include <vector>

#include "game.hpp"

namespace overthink {

// How the opponent may enter a plan. Plain solving trusts a guess at who they are.
enum class Entrance : int {
  kTrusted = 0,
  kLeaveOrStay = 1,  // the resolving gadget (Burch et al., 2014)
  kPickHand = 2,     // max-margin (Moravcik et al., 2016)
  kPriorStay = 3,    // the resolving gadget with a prior (arXiv 2601.17131)
};

struct Start {
  Entrance entrance = Entrance::kTrusted;
  int guest = -1;  // the player who may choose, for the safe kinds
  std::vector<double> reach[kPlayers];
  std::vector<double> promised;  // to each hand of the guest
  double nudge = 0;  // breaks exact ties, only for comparing two solvers (see think.hpp)
};

// The guest's choice at the door. It learns with regret matching+, like everyone else.
class Door {
 public:
  // `hand_weight`: how likely the cards and the other player make each hand of the guest.
  Door(const Start& start, std::vector<double> hand_weight);

  // How much each hand plays on, given what the guest has learned.
  void enter(double* reach) const;
  // The guest saw what each hand wins by playing on.
  void learn(const double* value);

 private:
  double chance_to_stay(size_t hand) const;
  std::vector<double> chance_to_pick() const;
  void learn_to_pick(const double* value);

  Entrance entrance_;
  std::vector<double> weight_, promised_, leave_, stay_, prior_;
};

}  // namespace overthink
