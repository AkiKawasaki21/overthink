// Helpers for writing a game down as a public tree.
#pragma once

#include "game.hpp"

namespace overthink {

class Builder {
 public:
  explicit Builder(Game& game) : game_(game) {}

  int add_node(Kind kind, int player, int parent, int first_hands, int second_hands);
  // Dense tables are filled as table[0], [second][first]. The other side is added here.
  int add_table(Pairs pairs);
  // Numbers the decisions and finds where each part of the tree ends.
  void finish();

 private:
  Game& game_;
};

Pairs empty_table(int first_hands, int second_hands);
double count_pairs(const Pairs& pairs);  // that are possible

void build_leduc(Game& game, int ranks);
void build_liars_dice(Game& game, int sides);
void build_goofspiel(Game& game, int cards);

// The cards behind a hand of Goofspiel, in the order they were played.
std::vector<int> cards_played(int cards, int hand, int turns);

}  // namespace overthink
