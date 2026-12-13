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

#include "core/deadman.h"

namespace vne {
namespace lab {

Deadman::Deadman(unsigned long timeout_ms) noexcept
    : timeout_ms_(timeout_ms)
    , refreshed_ms_(0)
    , twist_{0.0f, 0.0f}
    , is_held_(false) {}

void Deadman::refresh(const Twist& twist, unsigned long now_ms) noexcept {
    twist_ = twist;
    refreshed_ms_ = now_ms;
    is_held_ = true;
}

Twist Deadman::update(unsigned long now_ms) const noexcept {
    if (!is_held_ || now_ms - refreshed_ms_ >= timeout_ms_) {
        return {0.0f, 0.0f};
    }
    return twist_;
}

void Deadman::clear() noexcept {
    is_held_ = false;
}

}  // namespace lab
}  // namespace vne
