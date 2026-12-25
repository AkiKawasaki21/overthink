// Leduc poker: any number of ranks, two suits, ante 1, bets of 2 then 4, at most two raises a
// round. A pair with the public card wins, otherwise the higher rank does. Suits never matter,
// so a hand is a rank.

#include <algorithm>

#include "builder.hpp"

namespace overthink {
namespace {

constexpr int kSuits = 2;
constexpr int kAnte = 1;
constexpr int kRaise[2] = {2, 4};
constexpr int kEndings = 5;  // ways a betting round can end without a fold
constexpr int kRaisesAtEnd[kEndings] = {0, 1, 1, 2, 2};
constexpr int kSpots = 6;  // decisions in one betting round
enum Move { kFold, kCall, kBet, kMoves };

struct Result {
  enum { kGoOn, kFolded, kFinished } type;
  int value;        // next spot, who folded, or which ending
  int raises_paid;  // by whoever folded
};
struct Spot {
  int player;
  std::vector<Result> results;
  std::vector<int> moves;
};

const std::vector<Spot>& betting() {
  using R = Result;
  static const std::vector<Spot> spots = {
      {0, {{R::kGoOn, 1, 0}, {R::kGoOn, 2, 0}}, {kCall, kBet}},
      {1, {{R::kFinished, 0, 0}, {R::kGoOn, 3, 0}}, {kCall, kBet}},
      {1, {{R::kFolded, 1, 0}, {R::kFinished, 1, 0}, {R::kGoOn, 4, 0}}, {kFold, kCall, kBet}},
      {0, {{R::kFolded, 0, 0}, {R::kFinished, 2, 0}, {R::kGoOn, 5, 0}}, {kFold, kCall, kBet}},
      {0, {{R::kFolded, 0, 1}, {R::kFinished, 3, 0}}, {kFold, kCall}},
      {1, {{R::kFolded, 1, 1}, {R::kFinished, 4, 0}}, {kFold, kCall}},
  };
  return spots;
}

class LeducBuilder {
 public:
  LeducBuilder(Game& game, int ranks) : game_(game), build_(game), ranks_(ranks) {
    add_tables();
    // own rank, public rank, spot in round one, how round one ended, spot in round two
    game.fact_count = 2 * ranks + kSpots + kEndings + kSpots;
    game.move_count = kMoves;
    add_spot(-1, 0, {0, kAnte, -1, 0});
    build_.finish();
  }

 private:
  struct Situation {
    int round;
    double stakes;  // paid by each player so far
    int card;       // the public card, or -1 in round one
    int ending;     // of round one
  };

  void add_tables() {
    const double cards = kSuits * ranks_;
    Pairs deal = empty_table(ranks_, ranks_);
    for (int i = 0; i < ranks_; ++i)
      for (int j = 0; j < ranks_; ++j)
        deal.table[0][at(i, j)] = kSuits * (kSuits - (i == j)) / (cards * (cards - 1));
    for (int card = 0; card < ranks_; ++card) {
      Pairs here = empty_table(ranks_, ranks_), show = here;
      for (int i = 0; i < ranks_; ++i)
        for (int j = 0; j < ranks_; ++j) {
          const int left = std::max(kSuits - (card == i) - (card == j), 0);
          here.table[0][at(i, j)] = deal.table[0][at(i, j)] * left / (cards - 2);
          const int mine = i == card ? ranks_ : i, theirs = j == card ? ranks_ : j;
          show.table[0][at(i, j)] =
              here.table[0][at(i, j)] * ((mine > theirs) - (mine < theirs));
        }
      with_card_.push_back(build_.add_table(std::move(here)));
      showdown_.push_back(build_.add_table(std::move(show)));
    }
    deal_ = build_.add_table(std::move(deal));
  }

  size_t at(int first, int second) const { return static_cast<size_t>(second) * ranks_ + first; }

  void add_spot(int parent, int spot, const Situation& now) {
    const Spot& here = betting()[spot];
    const int index = node_at(Kind::kOpen, here.player, parent, now.card);
    game_.nodes[index].opening = now.round == 0;
    game_.nodes[index].moves = here.moves;
    game_.nodes[index].facts = facts(spot, now);
    if (now.round == 1 && spot == 0) game_.thinking_starts.push_back(index);
    for (const Result& result : here.results) {
      if (result.type == Result::kGoOn) {
        add_spot(index, result.value, now);
      } else if (result.type == Result::kFolded) {
        const double paid = now.stakes + kRaise[now.round] * result.raises_paid;
        const int table = now.card < 0 ? deal_ : with_card_[now.card];
        add_end(index, now.card, table, result.value == 0 ? -paid : paid);
      } else {
        const double paid = now.stakes + kRaise[now.round] * kRaisesAtEnd[result.value];
        if (now.round == 1) {
          add_end(index, now.card, showdown_[now.card], paid);
        } else {
          const int reveal = node_at(Kind::kReveal, -1, index, -1);
          for (int card = 0; card < ranks_; ++card) add_spot(reveal, 0, {1, paid, card, result.value});
        }
      }
    }
  }

  std::vector<int> facts(int spot, const Situation& now) const {
    if (now.round == 0) return {2 * ranks_ + spot};
    return {ranks_ + now.card, 2 * ranks_ + kSpots + now.ending,
            2 * ranks_ + kSpots + kEndings + spot};
  }

  int node_at(Kind kind, int player, int parent, int card) {
    const int index = build_.add_node(kind, player, parent, ranks_, ranks_);
    Node& node = game_.nodes[index];
    node.deal = card < 0 ? deal_ : with_card_[card];
    node.pairs = node.positions = count_pairs(game_.tables[node.deal]);
    return index;
  }

  void add_end(int parent, int card, int payoff, double scale) {
    const int index = node_at(Kind::kEnd, -1, parent, card);
    game_.nodes[index].payoff = payoff;
    game_.nodes[index].scale = scale;
  }

  Game& game_;
  Builder build_;
  int ranks_;
  int deal_ = -1;
  std::vector<int> with_card_, showdown_;
};

}  // namespace

void build_leduc(Game& game, int ranks) { LeducBuilder(game, ranks); }

}  // namespace overthink
