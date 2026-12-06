#include "telemetry.h"

namespace vne {
namespace lab {

TelemetryLine::TelemetryLine(Print& out)
    : out_(out)
    , first_(true) {}

void TelemetryLine::separator() {
    if (!first_) {
        out_.print(',');
    }
    first_ = false;
}

TelemetryLine& TelemetryLine::add(const __FlashStringHelper* label, long value) {
    separator();
    out_.print(label);
    out_.print(':');
    out_.print(value);
    return *this;
}

TelemetryLine& TelemetryLine::add(const __FlashStringHelper* label, float value, uint8_t decimals) {
    separator();
    out_.print(label);
    out_.print(':');
    out_.print(value, decimals);
    return *this;
}

void TelemetryLine::end() {
    out_.println();
}

}  // namespace lab
}  // namespace vne
