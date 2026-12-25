#include "network.hpp"

#include <algorithm>
#include <cmath>

namespace overthink {
namespace {

constexpr float kKeepMean = 0.9f, kKeepSquare = 0.999f, kTiny = 1e-8f;  // Adam's usual settings
constexpr double kFactSpread = 0.5;     // few facts are true at once, so their weights start larger
constexpr double kAnswerSpread = 0.1;   // answers start close to zero

}  // namespace

Network::Network(int inputs, int hidden, int outputs, Random& random)
    : hidden_(hidden), outputs_(outputs) {
  into_first_ = 0;
  first_ = into_first_ + static_cast<long>(inputs) * hidden;
  into_second_ = first_ + hidden;
  second_ = into_second_ + static_cast<long>(hidden) * hidden;
  into_out_ = second_ + hidden;
  out_ = into_out_ + static_cast<long>(hidden) * outputs;
  for (auto* numbers : {&weights_, &pushes_, &mean_, &square_}) numbers->assign(out_ + outputs, 0.0f);
  for (auto* layer : {&one_, &two_, &back_one_, &back_two_}) layer->assign(hidden, 0.0f);
  const auto fill = [&](long from, long to, double spread) {
    for (long i = from; i < to; ++i) weights_[i] = static_cast<float>(spread * random.normal());
  };
  fill(into_first_, first_, kFactSpread);
  fill(into_second_, second_, std::sqrt(2.0 / hidden));
  fill(into_out_, out_, kAnswerSpread * std::sqrt(1.0 / hidden));
}

double Network::arithmetic(size_t facts) const {
  return 2.0 * hidden_ * (static_cast<double>(facts) + hidden_ + outputs_);
}

void Network::answer(const std::vector<int>& facts, float* __restrict out) {
  float *__restrict one = one_.data(), *__restrict two = two_.data();
  const float* w = weights_.data();
  for (int j = 0; j < hidden_; ++j) one[j] = w[first_ + j], two[j] = w[second_ + j];
  for (int fact : facts) {
    const float* __restrict row = w + into_first_ + static_cast<long>(fact) * hidden_;
    for (int j = 0; j < hidden_; ++j) one[j] += row[j];
  }
  for (int i = 0; i < hidden_; ++i) {
    one[i] = std::max(one[i], 0.0f);
    if (one[i] == 0) continue;
    const float* __restrict row = w + into_second_ + static_cast<long>(i) * hidden_;
    for (int j = 0; j < hidden_; ++j) two[j] += one[i] * row[j];
  }
  for (int o = 0; o < outputs_; ++o) out[o] = w[out_ + o];
  for (int i = 0; i < hidden_; ++i) {
    two[i] = std::max(two[i], 0.0f);
    if (two[i] == 0) continue;
    const float* __restrict row = w + into_out_ + static_cast<long>(i) * outputs_;
    for (int o = 0; o < outputs_; ++o) out[o] += two[i] * row[o];
  }
}

void Network::push(const std::vector<int>& facts, const float* on_answers) {
  for (int o = 0; o < outputs_; ++o) pushes_[out_ + o] += on_answers[o];
  push_second_layer(on_answers);
  push_first_layer(facts);
}

void Network::push_second_layer(const float* __restrict on_answers) {
  for (int i = 0; i < hidden_; ++i) {
    back_two_[i] = 0;
    if (two_[i] == 0) continue;
    const float* __restrict row = weights_.data() + into_out_ + static_cast<long>(i) * outputs_;
    float* __restrict pushed = pushes_.data() + into_out_ + static_cast<long>(i) * outputs_;
    for (int o = 0; o < outputs_; ++o) {
      back_two_[i] += on_answers[o] * row[o];
      pushed[o] += two_[i] * on_answers[o];
    }
  }
  for (int j = 0; j < hidden_; ++j) pushes_[second_ + j] += back_two_[j];
}

void Network::push_first_layer(const std::vector<int>& facts) {
  const float* __restrict from_above = back_two_.data();
  for (int i = 0; i < hidden_; ++i) {
    back_one_[i] = 0;
    if (one_[i] == 0) continue;
    const float* __restrict row = weights_.data() + into_second_ + static_cast<long>(i) * hidden_;
    float* __restrict pushed = pushes_.data() + into_second_ + static_cast<long>(i) * hidden_;
    float sum = 0;
#pragma clang loop vectorize(enable) interleave(enable)
    for (int j = 0; j < hidden_; ++j) {
#pragma clang fp reassociate(on)
      sum += from_above[j] * row[j];
      pushed[j] += one_[i] * from_above[j];
    }
    back_one_[i] = sum;
  }
  for (int j = 0; j < hidden_; ++j) pushes_[first_ + j] += back_one_[j];
  for (int fact : facts) {
    float* __restrict pushed = pushes_.data() + into_first_ + static_cast<long>(fact) * hidden_;
    for (int j = 0; j < hidden_; ++j) pushed[j] += back_one_[j];
  }
}

void Network::step(double learning_rate) {
  ++steps_;
  const double early = std::sqrt(1 - std::pow(static_cast<double>(kKeepSquare), steps_)) /
                       (1 - std::pow(static_cast<double>(kKeepMean), steps_));
  const float rate = static_cast<float>(learning_rate * early);
  float *__restrict w = weights_.data(), *__restrict g = pushes_.data();
  float *__restrict m = mean_.data(), *__restrict v = square_.data();
  const long size = static_cast<long>(weights_.size());
  for (long i = 0; i < size; ++i) {
    m[i] = kKeepMean * m[i] + (1 - kKeepMean) * g[i];
    v[i] = kKeepSquare * v[i] + (1 - kKeepSquare) * g[i] * g[i];
    w[i] -= rate * m[i] / (std::sqrt(v[i]) + kTiny);
    g[i] = 0;
  }
}

}  // namespace overthink
