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

#include "arduino/telemetry.h"

namespace vne {
namespace lab {

TelemetryLine::TelemetryLine(Print& out) noexcept
    : out_(out) {}

void TelemetryLine::separator() noexcept {
    if (!is_first_) {
        out_.print(',');
    }
    is_first_ = false;
}

TelemetryLine& TelemetryLine::add(const __FlashStringHelper* label, long value) noexcept {
    separator();
    out_.print(label);
    out_.print(':');
    out_.print(value);
    return *this;
}

TelemetryLine& TelemetryLine::add(const __FlashStringHelper* label, float value, uint8_t decimals) noexcept {
    separator();
    out_.print(label);
    out_.print(':');
    out_.print(value, decimals);
    return *this;
}

void TelemetryLine::end() noexcept {
    out_.println();
}

}  // namespace lab
}  // namespace vne
