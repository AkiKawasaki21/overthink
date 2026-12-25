// Goofspiel: both players hold cards 1 to n and play for prizes n down to 1. Cards stay hidden,
// only who won each prize is shown. A tie throws the prize away. More points win 1. The last
// card plays itself.

#include "builder.hpp"

namespace overthink {
namespace {

int sign(int x) { return (x > 0) - (x < 0); }

class GoofspielBuilder {
 public:
  GoofspielBuilder(Game& game, int cards) : game_(game), build_(game), cards_(cards) {
    // own card in each turn, who won each turn, whose choice
    game.fact_count = cards * cards + 3 * cards + kPlayers;
    game.move_count = cards;
    add_turn(-1, {});
    build_.finish();
  }

 private:
  // Each choice picks one of the cards left, so a hand is a number with those choices as digits.
  int hands_after(int turns) const {
    int hands = 1;
    for (int turn = 0; turn < turns; ++turn) hands *= cards_ - turn;
    return hands;
  }

  // Pairs of hands that fit the winners everyone saw. With `pay`, what the first player wins.
  Pairs fitting(const std::vector<int>& winners, int turns, bool pay) const {
    Pairs pairs;
    pairs.hands[0] = pairs.hands[1] = hands_after(turns);
    for (int i = 0; i < pairs.hands[0]; ++i) {
      const std::vector<int> mine = cards_played(cards_, i, turns);
      for (int j = 0; j < pairs.hands[1]; ++j) {
        const std::vector<int> theirs = cards_played(cards_, j, turns);
        bool fits = true;
        for (size_t turn = 0; turn < winners.size() && fits; ++turn)
          fits = sign(mine[turn] - theirs[turn]) == winners[turn];
        if (!fits) continue;
        int points = 0;
        for (int turn = 0; pay && turn < cards_; ++turn)
          points += sign(mine[turn] - theirs[turn]) * (cards_ - turn);
        pairs.list.push_back({i, j, pay ? static_cast<double>(sign(points)) : 1.0});
      }
    }
    return pairs;
  }

  void add_turn(int parent, const std::vector<int>& winners) {
    const int turn = static_cast<int>(winners.size()), left = cards_ - turn;
    const int hands = hands_after(turn), next = hands * left;
    const int table = build_.add_table(fitting(winners, turn, false));
    const int first = build_.add_node(Kind::kHidden, 0, parent, hands, hands);
    const int second = build_.add_node(Kind::kHidden, 1, first, next, hands);
    for (int index : {first, second}) describe_choice(index, table, winners);
    // both choose at once, so the two choices are one position
    game_.nodes[first].positions = game_.nodes[first].pairs;
    if (turn == 1) game_.thinking_starts.push_back(first);
    if (left == 2) {  // after this choice the last card plays itself
      add_end(second, next, winners);
      return;
    }
    const int reveal = build_.add_node(Kind::kReveal, -1, second, next, next);
    for (int winner : {1, 0, -1}) {
      std::vector<int> more = winners;
      more.push_back(winner);
      add_turn(reveal, more);
    }
  }

  void describe_choice(int index, int table, const std::vector<int>& winners) {
    Node& node = game_.nodes[index];
    const int turn = static_cast<int>(winners.size());
    node.actions = cards_ - turn;
    node.deal = table;
    node.pairs = count_pairs(game_.tables[table]);
    node.opening = turn == 0;
    for (int past = 0; past < turn; ++past)
      node.facts.push_back(cards_ * cards_ + 3 * past + winners[past] + 1);
    node.facts.push_back(cards_ * cards_ + 3 * cards_ + node.player);
    // which card a choice means depends on the cards left, so its place among them is the move
    for (int a = 0; a < node.actions; ++a) node.moves.push_back(a);
  }

  void add_end(int parent, int hands, const std::vector<int>& winners) {
    const int end = build_.add_node(Kind::kEnd, -1, parent, hands, hands);
    const int turns = static_cast<int>(winners.size()) + 1;
    const int payoff = build_.add_table(fitting(winners, turns, true));
    Node& node = game_.nodes[end];
    node.payoff = payoff;
    node.scale = 1.0;
    node.positions = node.pairs = count_pairs(game_.tables[payoff]);
  }

  Game& game_;
  Builder build_;
  int cards_;
};

}  // namespace

std::vector<int> cards_played(int cards, int hand, int turns) {
  std::vector<int> picks(turns);
  for (int turn = turns; turn-- > 0;) {
    picks[turn] = hand % (cards - turn);
    hand /= cards - turn;
  }
  std::vector<int> left, played;
  for (int card = 1; card <= cards; ++card) left.push_back(card);
  for (int pick : picks) {
    played.push_back(left[pick]);
    left.erase(left.begin() + pick);
  }
  if (static_cast<int>(left.size()) == 1) played.push_back(left[0]);
  return played;
}

void build_goofspiel(Game& game, int cards) { GoofspielBuilder(game, cards); }

}  // namespace overthink
