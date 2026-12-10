/* ---------------------------------------------------------------------
 * Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
 * Licensed under the Apache License, Version 2.0 (the "License")
 *
 * Author:    Ajeet Singh Yadav
 * Created:   December 2026
 *
 * Autodoc:   yes
 * ----------------------------------------------------------------------
 */

#include "core/min_mean_window.h"

namespace vne {
namespace lab {

namespace {

constexpr int kMaxCounts = 1023;  // The 10-bit ADC's full scale: any real sample is at or below it.

}  // namespace

void MinMeanWindow::add(int counts) noexcept {
    if (counts < low_) {
        low_ = counts;
    }
    sum_ += static_cast<unsigned long>(counts);
    ++count_;
}

MinMeanWindow::Window MinMeanWindow::take() noexcept {
    const int mean = count_ == 0 ? 0 : static_cast<int>(sum_ / count_);
    const Window window = {low_, mean};
    low_ = kMaxCounts;
    sum_ = 0;
    count_ = 0;
    return window;
}

}  // namespace lab
}  // namespace vne
