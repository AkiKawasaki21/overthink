// Liar's Dice with one die each. A bid says how many of the two dice (1 or 2) show a face.
// Bids must rise. The highest face is wild. Whoever loses a call pays 1.

#include <algorithm>

#include "builder.hpp"

namespace overthink {
namespace {

class LiarsDiceBuilder {
 public:
  LiarsDiceBuilder(Game& game, int sides) : game_(game), build_(game), sides_(sides) {
    add_tables();
    game.fact_count = sides + bids() + kPlayers;  // own die, bids so far, whose turn
    game.move_count = bids() + 1;
    add_turn(-1, {});
    build_.finish();
  }

 private:
  int bids() const { return 2 * sides_; }  // one or two dice of each face

  void add_tables() {
    const double chance = 1.0 / (sides_ * sides_);
    for (int bid = 0; bid < bids(); ++bid) {
      const int count = bid / sides_ + 1, face = bid % sides_;
      const auto shows = [&](int die) { return die == face || die == sides_ - 1; };
      Pairs holds = empty_table(sides_, sides_);
      for (int i = 0; i < sides_; ++i)
        for (int j = 0; j < sides_; ++j)
          holds.table[0][static_cast<size_t>(j) * sides_ + i] =
              shows(i) + shows(j) >= count ? chance : -chance;
      holds_.push_back(build_.add_table(std::move(holds)));
    }
    Pairs even = empty_table(sides_, sides_);
    std::fill(even.table[0].begin(), even.table[0].end(), chance);
    deal_ = build_.add_table(std::move(even));
  }

  void add_turn(int parent, const std::vector<int>& made) {
    const int turn = static_cast<int>(made.size()), player = turn % 2;
    const int index = node_at(Kind::kOpen, player, parent);
    game_.nodes[index].opening = turn == 0;
    if (turn == 1) game_.thinking_starts.push_back(index);
    for (int bid : made) game_.nodes[index].facts.push_back(sides_ + bid);
    game_.nodes[index].facts.push_back(sides_ + bids() + player);
    for (int bid = made.empty() ? 0 : made.back() + 1; bid < bids(); ++bid) {
      game_.nodes[index].moves.push_back(bid);
      std::vector<int> more = made;
      more.push_back(bid);
      add_turn(index, more);
    }
    if (made.empty()) return;
    game_.nodes[index].moves.push_back(bids());  // call the last bid a lie
    const int end = node_at(Kind::kEnd, -1, index);
    game_.nodes[end].payoff = holds_[made.back()];
    game_.nodes[end].scale = player == 1 ? 1.0 : -1.0;  // the other player made that bid
  }

  int node_at(Kind kind, int player, int parent) {
    const int index = build_.add_node(kind, player, parent, sides_, sides_);
    game_.nodes[index].deal = deal_;
    game_.nodes[index].pairs = game_.nodes[index].positions = sides_ * sides_;
    return index;
  }

  Game& game_;
  Builder build_;
  int sides_;
  int deal_ = -1;
  std::vector<int> holds_;  // per bid: the first player's win if that player bid the truth
};

}  // namespace

void build_liars_dice(Game& game, int sides) { LiarsDiceBuilder(game, sides); }

}  // namespace overthink
