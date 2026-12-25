// A small neural network with two hidden layers, trained with Adam.
#pragma once

#include <vector>

#include "random.hpp"

namespace overthink {

// The input is a list of facts that are true. Hidden layers cut negative numbers to zero.
class Network {
 public:
  Network(int inputs, int hidden, int outputs, Random& random);

  void answer(const std::vector<int>& facts, float* out);
  // Adds one example's push on the weights, given the push on the answers. Must follow
  // `answer` for the same facts.
  void push(const std::vector<int>& facts, const float* on_answers);
  void step(double learning_rate);
  // Multiplications and additions behind one answer.
  double arithmetic(size_t facts) const;

 private:
  void push_second_layer(const float* on_answers);
  void push_first_layer(const std::vector<int>& facts);

  int hidden_, outputs_;
  long into_first_, first_, into_second_, second_, into_out_, out_;  // where each part starts
  std::vector<float> weights_, pushes_, mean_, square_;
  std::vector<float> one_, two_, back_one_, back_two_;
  int steps_ = 0;
};

}  // namespace overthink
