#include "builder.hpp"

#include <algorithm>

namespace overthink {

int Builder::add_node(Kind kind, int player, int parent, int first_hands, int second_hands) {
  Node node;
  node.kind = kind;
  node.player = player;
  node.parent = parent;
  node.hands = {first_hands, second_hands};
  const int index = static_cast<int>(game_.nodes.size());
  game_.nodes.push_back(node);
  if (parent >= 0) game_.nodes[parent].children.push_back(index);
  return index;
}

int Builder::add_table(Pairs pairs) {
  if (!pairs.table[0].empty()) {
    const size_t rows = pairs.hands[0], cols = pairs.hands[1];
    pairs.table[1].assign(rows * cols, 0.0);
    for (size_t i = 0; i < rows; ++i)
      for (size_t j = 0; j < cols; ++j) pairs.table[1][i * cols + j] = pairs.table[0][j * rows + i];
  }
  game_.tables.push_back(std::move(pairs));
  return static_cast<int>(game_.tables.size()) - 1;
}

void Builder::finish() {
  long offset = 0;
  for (size_t i = 0; i < game_.nodes.size(); ++i) {
    Node& node = game_.nodes[i];
    node.after = static_cast<int>(i) + 1;
    game_.most_hands = std::max({game_.most_hands, node.hands[0], node.hands[1]});
    if (node.player < 0) continue;
    if (node.kind == Kind::kOpen) node.actions = static_cast<int>(node.children.size());
    node.offset = offset;
    offset += static_cast<long>(node.actions) * node.hands[node.player];
  }
  for (size_t i = game_.nodes.size(); i-- > 1;) {
    Node& parent = game_.nodes[game_.nodes[i].parent];
    parent.after = std::max(parent.after, game_.nodes[i].after);
  }
  game_.strategy_size = offset;
}

Pairs empty_table(int first_hands, int second_hands) {
  Pairs pairs;
  pairs.hands[0] = first_hands;
  pairs.hands[1] = second_hands;
  pairs.table[0].assign(static_cast<size_t>(first_hands) * second_hands, 0.0);
  return pairs;
}

double count_pairs(const Pairs& pairs) {
  if (!pairs.list.empty()) return static_cast<double>(pairs.list.size());
  return static_cast<double>(
      std::count_if(pairs.table[0].begin(), pairs.table[0].end(), [](double x) { return x != 0; }));
}

}  // namespace overthink
