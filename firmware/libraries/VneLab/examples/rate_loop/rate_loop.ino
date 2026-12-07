// rate_loop: the VneLab RateLoop module in its smallest form. A 20 Hz loop prints `gap_us:N,late_us:N` for every
// tick, from the board's own micros() clock.
//
// No wiring. Run `vnelab-log <port>` on the host, or open the Serial Plotter at 115200 baud.

#include <VneLab.h>

constexpr unsigned long kRateHz = 20;

vne::lab::RateLoop gRate(kRateHz);

void setup() {
    Serial.begin(115200);
    gRate.begin();
}

void loop() {
    if (!gRate.due()) {
        return;
    }
    vne::lab::TelemetryLine line(Serial);
    line.add(F("gap_us"), static_cast<long>(gRate.gapUs())).add(F("late_us"), static_cast<long>(gRate.lateUs()));
    line.end();
}
