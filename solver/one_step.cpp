// The one-step update of Sokota et al. (arXiv 2304.13138): no solving. At a decision the bot
// tries every legal move in some playouts against the trained strategy, then moves its own
// probabilities a little towards the moves that did well.
//
// Playouts are random, so the bot plays something slightly different every hand. A perfect
// opponent faces the average of that. It is worked out here without drawing anything: if move a
// gets weight w(a), then the average of w(a) / sum of w is the integral over t from 0 up of
//   E[w(a) exp(-t w(a))] * product over the other moves b of E[exp(-t w(b))].

#include <algorithm>
#include <cmath>
#include <stdexcept>

#include "think.hpp"

namespace overthink {
namespace {

constexpr int kMostResults = 16;     // different payoffs one playout can have
constexpr double kLargestStep = 1.0;  // the integral is only exact enough for small steps
constexpr double kImpossible = 1e-12;
constexpr double kPi = 3.141592653589793;

// Gauss-Laguerre points from numpy.polynomial.laguerre.laggauss(12), weights times exp(point).
constexpr int kPoints = 12;
constexpr double kPoint[kPoints] = {
    0.1157221173580207, 0.6117574845151307, 1.5126102697764188, 2.833751337743507,
    4.599227639418349,  6.844525453115177,  9.621316842456867,  13.006054993306348,
    17.116855187462257, 22.151090379397004, 28.487967250984,    37.09912104446692};
constexpr double kWeight[kPoints] = {
    0.2972096360444089, 0.6964629804305995, 1.107781394615752,  1.5384642390428336,
    1.998327606274249,  2.500745769100871,  3.0653215182823907, 3.723289110782781,
    4.52981402998177,   5.597258461835312,  7.212995460925889,  10.54383746191032};

// A few values with their chances.
struct Spread {
  int count = 0;
  double value[kMostResults] = {}, chance[kMostResults] = {};

  void add(double v, double c) {
    if (count == kMostResults) throw std::length_error("too many different payoffs");
    value[count] = v;
    chance[count++] = c;
  }
};

// The shape of a spread: its average, its standard deviation, and its third to fifth moments
// once it is moved to 0 and scaled to 1.
struct Shape {
  double mean = 0, deviation = 0, third = 0, fourth = 0, fifth = 0;
};

Shape shape_of(const Spread& spread) {
  Shape shape;
  for (int i = 0; i < spread.count; ++i) shape.mean += spread.chance[i] * spread.value[i];
  double moment[6] = {};
  for (int i = 0; i < spread.count; ++i) {
    double power = spread.chance[i];
    for (double& m : moment) m += power, power *= spread.value[i] - shape.mean;
  }
  shape.deviation = std::sqrt(moment[2]);
  if (moment[2] < kImpossible) return shape;
  shape.third = moment[3] / std::pow(shape.deviation, 3);
  shape.fourth = moment[4] / std::pow(shape.deviation, 4);
  shape.fifth = moment[5] / std::pow(shape.deviation, 5);
  return shape;
}

// The shape of the average of `draws` independent draws.
Shape shape_of_average(const Shape& one, int draws) {
  const double root = std::sqrt(draws);
  Shape shape;
  shape.mean = one.mean;
  shape.deviation = one.deviation / root;
  shape.third = one.third / root;
  shape.fourth = (one.fourth - 3) / draws + 3;
  shape.fifth = (one.fifth - 10 * one.third) / (draws * root) + 10 * shape.third;
  return shape;
}

// Three values with the same average and second to fifth moments (a Gauss rule). They are the
// roots of a cubic, x^3 + b x^2 + c x + d.
Spread three_values(const Shape& shape, double least, double most) {
  const double skew = shape.third, square = shape.fourth - skew * skew - 1;
  const double d = (shape.fifth - 2 * skew * shape.fourth + skew * skew * skew) / square;
  const double b = -(skew + d), c = skew * d - square - 1;
  const double q = b * b / 9 - c / 3, r = b * b * b / 27 - b * c / 6 + d / 2;
  const double angle = std::acos(std::clamp(r / (q * std::sqrt(q)), -1.0, 1.0));
  Spread found;
  for (int k = 0; k < 3; ++k) {
    const double x = -2 * std::sqrt(q) * std::cos((angle + 2 * kPi * k) / 3) - b / 3;
    const double next = x * x - skew * x - 1;
    found.add(std::clamp(shape.mean + x * shape.deviation, least, most),
              1 / (1 + x * x + next * next / square));
  }
  return found;
}

// What the average of `draws` playouts can be, given what one playout can be.
Spread average_of(const Spread& one, int draws) {
  const Shape shape = shape_of(one);
  if (draws == 1 || shape.deviation * shape.deviation < kImpossible) return one;
  const auto [least, most] = std::minmax_element(one.value, one.value + one.count);
  return three_values(shape_of_average(shape, draws), *least, *most);
}

// How a move's old chance `play` turns into a weight if its playouts average `value`.
double weight_of(double play, double value, const OneStep& settings) {
  if (play <= 0) return 0;
  const double less = 1 + settings.step_size * settings.pull_to_even;
  return std::exp((std::log(play) + settings.step_size * value) / less);
}

// The average new chance of every move, over everything the playouts can show.
void average_update(const std::vector<double>& play, const std::vector<Spread>& results,
                    const OneStep& settings, std::vector<double>& out) {
  const size_t moves = play.size();
  std::vector<Spread> weights(moves);
  double usual = 0;  // the weights are scaled to add up to about 1
  for (size_t a = 0; a < moves; ++a) usual += weight_of(play[a], 0, settings);
  for (size_t a = 0; a < moves; ++a)
    for (int i = 0; i < results[a].count; ++i)
      weights[a].add(weight_of(play[a], results[a].value[i], settings) / usual, results[a].chance[i]);
  std::fill(out.begin(), out.end(), 0.0);
  std::vector<double> alone(moves), chosen(moves);
  for (int point = 0; point < kPoints; ++point) {
    double together = kWeight[point];
    for (size_t a = 0; a < moves; ++a) {
      alone[a] = chosen[a] = 0;
      for (int i = 0; i < weights[a].count; ++i) {
        const double w = weights[a].value[i];
        const double fading = weights[a].chance[i] * std::exp(-kPoint[point] * w);
        alone[a] += fading;
        chosen[a] += w * fading;
      }
      together *= alone[a];
    }
    for (size_t a = 0; a < moves; ++a) out[a] += together * chosen[a] / alone[a];
  }
  double total = 0;
  for (double chance : out) total += chance;
  for (double& chance : out) chance /= total;
}

// One way a hand can end: what it pays, and its chance after every (decision, move, hand).
struct Outcome {
  double payoff;
  std::vector<double> chance;
};

// What one playout of the move at place `at` can pay. Whatever is left is a tie, for nothing.
Spread one_playout(const std::vector<Outcome>& outcomes, long at) {
  Spread found;
  double left = 1;
  for (const Outcome& outcome : outcomes) {
    if (outcome.chance[at] <= kImpossible) continue;
    found.add(outcome.payoff, outcome.chance[at]);
    left -= outcome.chance[at];
  }
  if (left > kImpossible) found.add(0, left);
  return found;
}

}  // namespace

// A value for every (decision, move, hand) of the spots, given that the bot is there, read off
// the last walk.
void Thinker::read_values(int seat, std::vector<double>& out) const {
  for (const Spot& spot : spots_[seat]) {
    const Node& node = game_.nodes[spot.decision];
    const int hands = node.hands[seat];
    const std::vector<double> weight = walker_.weight_of_hands(spot.root, seat);
    const bool open = node.kind == Kind::kOpen;
    for (int a = 0; a < node.actions; ++a) {
      const double* next = walker_.value(node.children[open ? a : 0]);
      for (int h = 0; h < hands; ++h) {
        const double value = open ? next[h] : next[h * node.actions + a];
        out[node.offset + a * hands + h] = weight[h] > 0 ? value / weight[h] : 0;
      }
    }
  }
}

// Changes every decision after the opening. `results(at)` says what the playouts of the move at
// one place can average to.
template <class Results>
void Thinker::update_everywhere(const double* trained, const OneStep& settings,
                                const Results& results, std::vector<double>& played) {
  std::vector<double> before, after;
  std::vector<Spread> shown;
  for (int seat = 0; seat < kPlayers; ++seat)
    for (const Spot& spot : spots_[seat]) {
      const Node& node = game_.nodes[spot.decision];
      const int hands = node.hands[seat], actions = node.actions;
      before.resize(actions), after.resize(actions), shown.resize(actions);
      for (int h = 0; h < hands; ++h) {
        const auto at = [&](int a) { return node.offset + a * hands + h; };
        for (int a = 0; a < actions; ++a) before[a] = trained[at(a)], shown[a] = results(at(a));
        average_update(before, shown, settings, after);
        for (int a = 0; a < actions; ++a) played[at(a)] = after[a];
      }
    }
}

Thought Thinker::one_step_exact(const double* trained, const OneStep& settings) {
  std::vector<double> values(game_.strategy_size, 0.0);
  follow_all(trained);
  for (int seat = 0; seat < kPlayers; ++seat) {
    walker_.own_values(0, seat);
    read_values(seat, values);
  }
  Thought thought;
  thought.strategy.assign(trained, trained + game_.strategy_size);
  std::vector<double> chances, wins;
  for (int seat = 0; seat < kPlayers; ++seat)
    for (const Spot& spot : spots_[seat]) {
      const Node& node = game_.nodes[spot.decision];
      const int hands = node.hands[seat];
      for (int h = 0; h < hands; ++h) {
        // scaled by the best move, so that even huge steps stay finite
        double best = -INFINITY, total = 0;
        const auto at = [&](int a) { return node.offset + a * hands + h; };
        for (int a = 0; a < node.actions; ++a)
          if (trained[at(a)] > 0) best = std::max(best, values[at(a)]);
        for (int a = 0; a < node.actions; ++a) {
          const double value = (values[at(a)] - best) / walker_.largest_payoff();
          total += thought.strategy[at(a)] = weight_of(trained[at(a)], value, settings);
        }
        for (int a = 0; a < node.actions; ++a) thought.strategy[at(a)] /= total;
      }
    }
  score_one_step(trained, thought, true, 0);
  return thought;
}

std::vector<double> Thinker::possible_payoffs() const {
  std::vector<double> payoffs;
  for (const Node& node : game_.nodes)
    for (double payoff : {node.scale, -node.scale})
      if (node.kind == Kind::kEnd &&
          std::find(payoffs.begin(), payoffs.end(), payoff) == payoffs.end())
        payoffs.push_back(payoff);
  return payoffs;
}

std::vector<Thought> Thinker::one_step(const double* trained, const std::vector<int>& budgets,
                                       const OneStep& settings) {
  if (settings.step_size > kLargestStep) throw std::invalid_argument("the step is too large");
  follow_all(trained);
  std::vector<Outcome> outcomes;
  for (double payoff : possible_payoffs()) {
    Outcome outcome{payoff / walker_.largest_payoff(),
                    std::vector<double>(game_.strategy_size, 0.0)};
    for (int seat = 0; seat < kPlayers; ++seat) {
      walker_.own_shares(seat, payoff);
      read_values(seat, outcome.chance);
    }
    outcomes.push_back(std::move(outcome));
  }
  std::vector<Thought> thoughts;
  for (int budget : budgets) {
    Thought thought;
    thought.strategy.assign(trained, trained + game_.strategy_size);
    update_everywhere(trained, settings,
                      [&](long at) { return average_of(one_playout(outcomes, at), budget); },
                      thought.strategy);
    score_one_step(trained, thought, false, budget);
    thoughts.push_back(std::move(thought));
  }
  return thoughts;
}

// Positions visited by one playout of every legal move, averaged over the hands that are here.
double Thinker::playout_positions(const Spot& spot, int seat,
                                  const std::vector<double>& lengths) const {
  const Node& node = game_.nodes[spot.decision];
  const int hands = node.hands[seat];
  const std::vector<double> weight = walker_.weight_of_hands(spot.root, seat);
  const double* own = walker_.reach(seat, spot.root);
  double total = 0, chance = 0;
  for (int h = 0; h < hands; ++h) {
    chance += own[h] * weight[h];
    for (int a = 0; a < node.actions; ++a)
      total += own[h] * weight[h] * lengths[node.offset + a * hands + h];
  }
  return chance > 0 ? total / chance : 0;
}

void Thinker::score_one_step(const double* trained, Thought& thought, bool exact, int budget) {
  std::vector<double> lengths(game_.strategy_size, 0.0);
  std::vector<double> visits[kPlayers];
  follow_all(trained);
  for (int seat = 0; seat < kPlayers; ++seat) {
    if (!exact) {
      walker_.own_lengths(seat);
      read_values(seat, lengths);
    }
    for (const Spot& spot : spots_[seat])
      // the exact version looks at everything that can follow, for the one hand it holds
      visits[seat].push_back(
          exact ? game_.positions_below(spot.root) / game_.nodes[spot.decision].hands[seat]
                : budget * playout_positions(spot, seat, lengths));
  }
  follow_all(thought.strategy.data());
  double positions = 0;
  for (int seat = 0; seat < kPlayers; ++seat)
    for (size_t i = 0; i < spots_[seat].size(); ++i)
      positions += walker_.chance(spots_[seat][i].root) * visits[seat][i] / kPlayers;
  thought.positions_per_hand = positions;
  thought.loss = walker_.loss(thought.strategy.data());
}

}  // namespace overthink
