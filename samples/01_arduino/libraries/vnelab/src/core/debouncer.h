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
 * @file debouncer.h
 * @brief The debounce rule: a level counts only after it has held for the debounce time.
 *
 * Plain C++11, no Arduino: it takes a time and a level, so it runs and tests anywhere. vne::lab::Button feeds it
 * from a pin.
 *
 * Born in samples/01_arduino/01_button.
 */

#include <stdint.h>

namespace vne {
namespace lab {

/** @brief Turns a bouncing level into a clean level with press and release edges. */
class Debouncer {
   public:
    /** @param debounce_ms How long a level must hold. Tactile buttons bounce for 1 to 5 ms; 20 is safe. */
    explicit Debouncer(unsigned long debounce_ms) noexcept;

    /** @brief Start from `is_pressed` with no edge, so a button held at power-up is not reported as a press. */
    void reset(unsigned long now_ms, bool is_pressed) noexcept;

    /** @brief Feed one reading. Call it every pass. Unsigned subtraction keeps it correct when millis() wraps. */
    void update(unsigned long now_ms, bool is_pressed) noexcept;

    /** @brief The debounced level: true while held down. */
    bool isPressed() const noexcept { return is_stable_pressed_; }

    /** @brief True only on the update() where a press was accepted. */
    bool hasPressEdge() const noexcept { return has_press_edge_; }

    /** @brief True only on the update() where a release was accepted. */
    bool hasReleaseEdge() const noexcept { return has_release_edge_; }

    /** @return Milliseconds held since the press was accepted, or 0 while up. */
    unsigned long heldMs(unsigned long now_ms) const noexcept {
        return is_stable_pressed_ ? now_ms - stable_since_ms_ : 0;
    }

   private:
    unsigned long debounce_ms_{0};
    bool is_raw_pressed_{false};
    bool is_stable_pressed_{false};
    bool has_press_edge_{false};
    bool has_release_edge_{false};
    unsigned long raw_changed_ms_{0};
    unsigned long stable_since_ms_{0};
};

}  // namespace lab
}  // namespace vne
