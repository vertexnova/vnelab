// Telemetry: one line of `label:value,label:value` on any Print (Serial, a software serial port, a test sink).
//
// This is the format the Arduino Serial Plotter reads and that vertexnova.lab.telemetry parses on the host:
// a colon after the label, a comma between parts, no space after the colon, a newline at the end. Example:
//   raw:512,avg:511.6,volts:2.50
//
// Born in samples/01_arduino/02_serial_plot, where the lesson prints each piece by hand. It graduated here
// when 03_analog_pot needed it too. No heap, no String, and labels stay in flash through F("...").
#pragma once

#include <Arduino.h>

namespace vne {
namespace lab {

class TelemetryLine {
   public:
    // The line is written straight to `out`. Nothing is buffered, so a full serial buffer slows the caller.
    explicit TelemetryLine(Print& out);

    // Append `label:value`. Labels must be identifiers (letters, digits, underscore; not starting with a
    // digit) or the host parser rejects the line. Both return *this so calls chain.
    TelemetryLine& add(const __FlashStringHelper* label, long value);
    TelemetryLine& add(const __FlashStringHelper* label, float value, uint8_t decimals);

    // Finish the line with a newline. Call exactly once per line.
    void end();

   private:
    void separator();

    Print& out_;
    bool first_;
};

}  // namespace lab
}  // namespace vne
