#include "door.hpp"

#include <algorithm>
#include <numeric>

namespace overthink {
namespace {

constexpr double kPriorShare = 1e-3;  // both as in arXiv 2601.17131
constexpr double kPriorFloor = 1e-3;

}  // namespace

Door::Door(const Start& start, std::vector<double> hand_weight)
    : entrance_(start.entrance), weight_(std::move(hand_weight)), promised_(start.promised) {
  const std::vector<double>& guess = start.reach[start.guest];
  double top = 0;  // over the hands that can really be here
  for (size_t h = 0; h < weight_.size(); ++h) {
    const bool possible = weight_[h] > 0;
    if (possible) top = std::max(top, guess[h]);
    promised_[h] += start.nudge * weight_[h];
    leave_.push_back(0);
    stay_.push_back(possible ? start.nudge * guess[h] : 0);
  }
  for (double reach : guess) prior_.push_back(std::max(kPriorFloor, top > 0 ? reach / top : 0));
}

double Door::chance_to_stay(size_t hand) const {
  const double total = leave_[hand] + stay_[hand];
  const double stay = total > 0 ? stay_[hand] / total : 0.5;
  if (entrance_ != Entrance::kPriorStay) return stay;
  return (1 - kPriorShare) * stay + kPriorShare * prior_[hand];
}

// Only hands that can really be here may be picked.
std::vector<double> Door::chance_to_pick() const {
  const double total = std::accumulate(stay_.begin(), stay_.end(), 0.0);
  const auto possible = std::count_if(weight_.begin(), weight_.end(), [](double w) { return w > 0; });
  std::vector<double> chance(weight_.size(), 0.0);
  for (size_t h = 0; h < weight_.size(); ++h)
    if (weight_[h] > 0) chance[h] = total > 0 ? stay_[h] / total : 1.0 / static_cast<double>(possible);
  return chance;
}

void Door::enter(double* reach) const {
  if (entrance_ != Entrance::kPickHand) {
    for (size_t h = 0; h < weight_.size(); ++h) reach[h] = chance_to_stay(h);
    return;
  }
  const std::vector<double> chance = chance_to_pick();
  for (size_t h = 0; h < weight_.size(); ++h) reach[h] = weight_[h] > 0 ? chance[h] / weight_[h] : 0;
}

void Door::learn(const double* value) {
  if (entrance_ == Entrance::kPickHand) return learn_to_pick(value);
  for (size_t h = 0; h < weight_.size(); ++h) {
    const double total = leave_[h] + stay_[h];
    const double leave = total > 0 ? leave_[h] / total : 0.5, stay = total > 0 ? stay_[h] / total : 0.5;
    const double average = leave * promised_[h] + stay * value[h];
    leave_[h] = std::max(leave_[h] + promised_[h] - average, 0.0);
    stay_[h] = std::max(stay_[h] + value[h] - average, 0.0);
  }
}

// The guest wants the hand that wins the most on top of its promise, per time it is dealt.
void Door::learn_to_pick(const double* value) {
  const std::vector<double> chance = chance_to_pick();
  std::vector<double> gain(weight_.size(), 0.0);
  double average = 0;
  for (size_t h = 0; h < weight_.size(); ++h) {
    if (weight_[h] <= 0) continue;
    gain[h] = (value[h] - promised_[h]) / weight_[h];
    average += chance[h] * gain[h];
  }
  for (size_t h = 0; h < weight_.size(); ++h)
    if (weight_[h] > 0) stay_[h] = std::max(stay_[h] + gain[h] - average, 0.0);
}

}  // namespace overthink
