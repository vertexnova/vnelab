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

#include "core/script_player.h"

namespace vne {
namespace lab {

ScriptPlayer::ScriptPlayer() noexcept
    : rows_(nullptr)
    , count_(0)
    , row_(0)
    , row_start_ms_(0) {}

void ScriptPlayer::start(const Segment* rows, uint8_t count, unsigned long now_ms) noexcept {
    rows_ = rows;
    count_ = rows == nullptr ? 0 : count;
    row_ = 0;
    row_start_ms_ = now_ms;
}

void ScriptPlayer::stop() noexcept {
    count_ = 0;
    row_ = 0;
}

Twist ScriptPlayer::update(unsigned long now_ms) noexcept {
    // A while, not an if: a late tick moves past every row whose time is up.
    while (row_ < count_ && now_ms - row_start_ms_ >= rows_[row_].ms) {
        row_start_ms_ += rows_[row_].ms;
        ++row_;
    }
    if (row_ >= count_) {
        stop();
        return {0.0f, 0.0f};
    }
    return {rows_[row_].v, rows_[row_].w};
}

bool ScriptPlayer::isRunning() const noexcept {
    return row_ < count_;
}

uint8_t ScriptPlayer::row() const noexcept {
    return row_;
}

}  // namespace lab
}  // namespace vne
