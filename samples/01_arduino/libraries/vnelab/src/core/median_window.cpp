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

#include "core/median_window.h"

namespace vne {
namespace lab {

void MedianWindow::push(unsigned int value) noexcept {
    ring_[next_] = value;
    next_ = static_cast<uint8_t>((next_ + 1) % kWindow);
}

unsigned int MedianWindow::median() const noexcept {
    unsigned int sorted[kWindow];
    uint8_t count = 0;
    for (uint8_t i = 0; i < kWindow; ++i) {
        if (ring_[i] == 0) {
            continue;
        }
        // Insertion sort: five values, so nothing faster is worth the code.
        uint8_t j = count;
        while (j > 0 && sorted[j - 1] > ring_[i]) {
            sorted[j] = sorted[j - 1];
            --j;
        }
        sorted[j] = ring_[i];
        ++count;
    }
    if (count < kMinValid) {
        return 0;
    }
    return sorted[(count - 1) / 2];
}

}  // namespace lab
}  // namespace vne
