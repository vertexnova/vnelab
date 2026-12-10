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
 * @file telemetry.h
 * @brief One line of `label:value,label:value` on any Print (Serial, a software serial port, a test sink).
 *
 * The format the Arduino Serial Plotter reads and vertexnova.lab.telemetry parses on the host: a colon after the
 * label, a comma between parts, no space after the colon, a newline at the end. Example:
 *   raw:512,avg:511.6,volts:2.50
 *
 * Born in samples/01_arduino/02_serial_plot. It graduated here when 03_analog_pot needed it too. No heap, no
 * String, and labels stay in flash through F("...").
 */

#include <Arduino.h>

namespace vne {
namespace lab {

/**
 * @brief Writes one telemetry line, part by part.
 *
 * @code
 * vne::lab::TelemetryLine line(Serial);
 * line.add(F("t"), static_cast<long>(millis())).add(F("v"), 2.5f, 2);
 * line.end();
 * @endcode
 */
class TelemetryLine {
   public:
    /** @brief Start a line on `out`. Nothing is buffered, so a full serial buffer slows the caller. */
    explicit TelemetryLine(Print& out) noexcept;

    /**
     * @brief Append `label:value`.
     * @param label An identifier (letters, digits, underscore; not starting with a digit), or the host parser
     *        rejects the line.
     * @return *this, so calls chain.
     */
    TelemetryLine& add(const __FlashStringHelper* label, long value) noexcept;

    /**
     * @brief Append `label:value` with `decimals` digits after the point.
     * @warning The value must be finite and within +-4294967040. Outside that, Print writes `nan`, `inf` or `ovf`
     * and the host logger drops the whole line. Clamp first if the value can leave that range.
     */
    TelemetryLine& add(const __FlashStringHelper* label, float value, uint8_t decimals) noexcept;

    /** @brief Finish the line with a newline. Call exactly once per line. */
    void end() noexcept;

   private:
    void separator() noexcept;

    Print& out_;
    bool is_first_{true};
};

}  // namespace lab
}  // namespace vne
