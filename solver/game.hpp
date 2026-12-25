// Every game as one public tree.
//
// A node is what everyone at the table can see. What only one player knows (a card, a die,
// the cards already played face down) is a "hand", so each node holds one number per hand.
// Chance sits inside the payoffs, which makes both players' sums simple.
#pragma once

#include <array>
#include <string>
#include <vector>

namespace overthink {

constexpr int kPlayers = 2;

enum class Kind : int {
  kOpen = 0,    // a move everyone sees
  kHidden = 1,  // a card chosen face down: it changes the player's own hand
  kReveal = 2,  // a public card, or who won the round
  kEnd = 3,
};

struct Entry {
  int first, second;  // the two players' hands
  double value;
};

// One number per pair of hands. Dense tables suit card games, lists suit Goofspiel, where
// most pairs do not fit what everyone saw.
struct Pairs {
  int hands[kPlayers] = {0, 0};
  std::vector<double> table[kPlayers];  // [other player's hand][own hand], empty if a list
  std::vector<Entry> list;
};

struct Node {
  Kind kind = Kind::kEnd;
  int player = -1;
  int parent = -1;
  int after = 0;  // the first node that is not below this one
  std::vector<int> children;
  std::array<int, kPlayers> hands{};
  int actions = 0;
  long offset = -1;      // where this decision starts in a strategy
  int payoff = -1;       // endings: which table pays
  double scale = 0.0;    // endings: what the first player gets, times that table
  int deal = -1;         // chance of each pair of hands, given what everyone has seen
  double positions = 0;  // pairs of hands that count as a position here
  double pairs = 0;      // pairs of hands that are possible here
  bool opening = false;  // played from training, never thought about
  // What a network is told: the public facts here, and which of its answers each move is.
  std::vector<int> facts;
  std::vector<int> moves;
};

struct Game {
  std::string family;
  int size = 0;
  std::vector<Node> nodes;  // a parent always comes before its children
  std::vector<Pairs> tables;
  std::vector<int> thinking_starts;  // where the opening ends
  long strategy_size = 0;
  int most_hands = 0;
  int fact_count = 0;
  int move_count = 0;

  double positions_below(int root) const;
  // What only `player` knows at this node, for one of its hands.
  std::vector<int> private_facts(int node, int player, int hand) const;
};

// Throws std::invalid_argument for games this solver does not know.
Game make_game(const std::string& family, int size);

// Adds scale * table * reach to `out`, seen from `player`. `reach` is the other player's.
void add_payoff(const Pairs& pairs, int player, double scale, const double* reach, double* out);

}  // namespace overthink
