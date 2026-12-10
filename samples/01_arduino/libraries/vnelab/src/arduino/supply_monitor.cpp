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

#include "arduino/supply_monitor.h"

namespace vne {
namespace lab {

SupplyMonitor::SupplyMonitor(uint8_t pin) noexcept
    : pin_{pin} {}

void SupplyMonitor::sample() noexcept {
    window_.add(analogRead(pin_));
}

MinMeanWindow::Window SupplyMonitor::take() noexcept {
    if (window_.isEmpty()) {
        sample();
    }
    return window_.take();
}

}  // namespace lab
}  // namespace vne
