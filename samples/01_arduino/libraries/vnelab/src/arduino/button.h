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
 * @file button.h
 * @brief A push button from a pin to GND, read with the internal pull-up and debounced by vne::lab::Debouncer.
 *
 * Released reads HIGH, pressed reads LOW. The pin is never made an OUTPUT: a pressed button would then short a
 * driven pin to GND.
 *
 * Born in samples/01_arduino/01_button. It graduated here when 06_estop_lcd needed a second button (reset).
 */

#include "core/debouncer.h"

#include <Arduino.h>

namespace vne {
namespace lab {

/**
 * @brief A debounced button with press and release edges.
 *
 * @code
 * vne::lab::Button g_button(4, 20);   // D4, 20 ms debounce
 * g_button.begin();                   // in setup()
 * g_button.update(millis());          // every pass of loop()
 * if (g_button.hasPressEdge()) { ... }
 * @endcode
 */
class Button {
   public:
    /**
     * @brief Create a button. The pin is not touched until begin().
     * @param pin The input pin, wired through the button to GND.
     * @param debounce_ms How long a level must hold. 20 is safe for tactile buttons.
     */
    Button(uint8_t pin, unsigned long debounce_ms) noexcept;

    /** @brief Make the pin an input with the pull-up, and take the level it has now as the start. */
    void begin() noexcept;

    /** @brief Read the pin. Call it every pass of loop(). */
    void update(unsigned long now_ms) noexcept;

    /** @brief The debounced level: true while the button is held down. */
    bool isPressed() const noexcept { return debouncer_.isPressed(); }

    /** @brief True only on the update() where a press was accepted. */
    bool hasPressEdge() const noexcept { return debouncer_.hasPressEdge(); }

    /** @brief True only on the update() where a release was accepted. */
    bool hasReleaseEdge() const noexcept { return debouncer_.hasReleaseEdge(); }

    /** @return Milliseconds held since the press was accepted, or 0 while the button is up. */
    unsigned long heldMs(unsigned long now_ms) const noexcept { return debouncer_.heldMs(now_ms); }

   private:
    uint8_t pin_{0};
    Debouncer debouncer_;
};

}  // namespace lab
}  // namespace vne
