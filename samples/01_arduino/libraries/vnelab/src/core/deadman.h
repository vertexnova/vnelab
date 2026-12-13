#pragma once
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

/**
 * @file deadman.h
 * @brief Hold a twist only while it keeps being refreshed: hold-to-drive.
 *
 * A remote that drives only while a key is held sends a repeat about every 100 ms. The deadman keeps the last twist for
 * a timeout a little longer than that and then gives a still twist, so a released key, a dropped signal or a remote
 * out of range all stop the car. The same rule is a host timeout for a command that arrives over a serial link.
 *
 * Plain C++11, no Arduino. Born in samples/01_arduino/10_smart_car.
 */

#include "core/diff_drive.h"

namespace vne {
namespace lab {

/**
 * @code
 * vne::lab::Deadman g_deadman(300);
 * g_deadman.refresh({0.4f, 0.0f}, millis());          // on every key press and repeat
 * const vne::lab::Twist twist = g_deadman.update(millis());  // once per tick
 * @endcode
 */
class Deadman {
   public:
    /** @param timeout_ms How long a twist holds after the last refresh(). */
    explicit Deadman(unsigned long timeout_ms) noexcept;

    /** @brief Hold `twist` from `now_ms` for the timeout. */
    void refresh(const Twist& twist, unsigned long now_ms) noexcept;

    /** @return The held twist, or a still twist once the timeout has passed or after clear(). */
    Twist update(unsigned long now_ms) const noexcept;

    /** @brief Forget the held twist at once. */
    void clear() noexcept;

   private:
    unsigned long timeout_ms_;
    unsigned long refreshed_ms_;
    Twist twist_;
    bool is_held_;
};

}  // namespace lab
}  // namespace vne
