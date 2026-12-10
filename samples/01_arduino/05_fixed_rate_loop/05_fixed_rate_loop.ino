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

// 05_fixed_rate_loop: run the same fake control step at 50 Hz under four schedulers and measure each on the board.
//
//   mode:2,dt_us:20012,err_us:-8,work_us:4004
//
// mode     0 delay(), 1 millis() with last = now, 2 millis() with next += period, 3 micros() with next += period
// dt_us    microseconds from the start of the previous tick to the start of this one (the period, if on time)
// err_us   microseconds this tick started after its place on the ideal 50 Hz grid, counted from the start of the
//          mode. Drift shows as a trend in this number, jitter as noise around the trend.
// work_us  microseconds the fake work took (the busy-wait, plus a stall every kStallEveryTicks ticks)
//
// The sketch cycles through the four modes, kModeUs each, and repeats. Set kHoldMode to 0 to 3 to stay in one.
//
// Circuit: the 00_blink lamp. A2 -> LED long leg -> LED short leg -> 1k -> GND. The lamp is the heartbeat: it
// toggles every kRateHz / 2 ticks, so it blinks at 1 Hz when the loop keeps its rate and slower when it does not.
//
// Every timestamp is taken on the board with micros(). Timestamps made on the host carry USB and operating system
// jitter, so they cannot tell a 20 us wobble from a 2 ms one.

#include <vnelab.h>

namespace pins = vne::lab::pins;  // The track pin map in ../README.md.

constexpr unsigned long kRateHz = 50;
constexpr unsigned long kPeriodUs = 1000000UL / kRateHz;
// Modes 1 and 2 count in whole milliseconds, so the period must be a whole number of them.
static_assert(1000000UL % kRateHz == 0 && (1000000UL / kRateHz) % 1000UL == 0,
              "kRateHz must divide 1000 so the period is a whole number of milliseconds");
static_assert(kRateHz >= 2, "kRateHz must be at least 2 Hz so the heartbeat has a half period");
constexpr unsigned long kPeriodMs = kPeriodUs / 1000UL;
constexpr unsigned long kHeartbeatTicks = kRateHz / 2;  // Half of a 1 s blink.

// The fake control step: a busy-wait stands in for reading a sensor and computing an action.
constexpr unsigned long kWorkUs = 4000;
// Now and then a step runs long, like a slow sensor read. It is longer than the period on purpose: the schedulers
// only differ when a tick is late.
constexpr unsigned long kStallUs = 25000;
constexpr unsigned long kStallEveryTicks = 20;

// The four schedulers. The numbers are the `mode` channel.
enum class Mode : uint8_t { eDelay = 0, eMillisLastNow = 1, eMillisNextPlus = 2, eMicrosNextPlus = 3 };
constexpr uint8_t kModeCount = 4;
constexpr unsigned long kModeUs = 5000000UL;
// -1 cycles through the modes. 0 to 3 stays in that mode.
constexpr int kHoldMode = -1;
static_assert(kHoldMode >= -1 && kHoldMode < kModeCount, "kHoldMode must be -1 or 0 to 3");

// What a scheduler needs to know between ticks. Mode 3 is what vne::lab::RateLoop does; the other three are here to
// be measured against it.
struct Schedule {
    Mode mode;
    unsigned long mode_start_us;  // When this mode began, on the micros() clock.
    unsigned long tick_in_mode;   // Ticks run since the mode began.
    unsigned long last_ms;        // Mode 1: when the last tick fired.
    unsigned long next_ms;        // Mode 2: when the next tick is due.
    unsigned long next_us;        // Mode 3: when the next tick is due.
};

Schedule g_schedule = {Mode::eDelay, 0, 0, 0, 0, 0};

// Start a mode. The first tick is due at once, so a mode never begins with a long wait.
void beginMode(Mode mode) {
    const unsigned long now_us = micros();
    g_schedule.mode = mode;
    g_schedule.mode_start_us = now_us;
    g_schedule.tick_in_mode = 0;
    g_schedule.last_ms = millis() - kPeriodMs;
    g_schedule.next_ms = millis();
    g_schedule.next_us = now_us;
}

Mode nextMode(Mode mode) {
    return static_cast<Mode>((static_cast<uint8_t>(mode) + 1) % kModeCount);
}

// True when the loop should run a tick now. It also books the next one, which is the whole difference between the
// modes. Unsigned subtraction stays correct when millis() or micros() wraps; the long cast reads "already due".
bool tickDue() {
    switch (g_schedule.mode) {
        case Mode::eDelay:
            return true;  // loop() sleeps in delay() instead of asking the clock.
        case Mode::eMillisLastNow: {
            const unsigned long now_ms = millis();
            if (now_ms - g_schedule.last_ms < kPeriodMs) {
                return false;
            }
            g_schedule.last_ms = now_ms;  // A late tick moves every later one with it: the lateness is never repaid.
            return true;
        }
        case Mode::eMillisNextPlus:
            if (static_cast<long>(millis() - g_schedule.next_ms) < 0) {
                return false;
            }
            g_schedule.next_ms += kPeriodMs;  // The grid does not move. A late tick is followed by a short wait.
            return true;
        default:
            if (static_cast<long>(micros() - g_schedule.next_us) < 0) {
                return false;
            }
            g_schedule.next_us += kPeriodUs;
            return true;
    }
}

// Busy-wait for `duration_us`. Returns how long it really took.
unsigned long doWork(unsigned long duration_us) {
    const unsigned long started_us = micros();
    while (micros() - started_us < duration_us) {
    }
    return micros() - started_us;
}

// Runs once after power-on or reset.
void setup() {
    // The lamp output first, in a safe state.
    pinMode(pins::kLamp, OUTPUT);
    digitalWrite(pins::kLamp, LOW);

    Serial.begin(115200);
    beginMode(kHoldMode >= 0 ? static_cast<Mode>(kHoldMode) : Mode::eDelay);
}

// Runs forever after setup(). Mode 0 sleeps inside delay(); the others poll the clock and return at once.
void loop() {
    static unsigned long s_prev_start_us = 0;
    static bool s_is_first_tick = true;
    static unsigned long s_heartbeat_ticks = 0;
    static bool s_is_lamp_on = false;

    if (kHoldMode < 0 && micros() - g_schedule.mode_start_us >= kModeUs) {
        beginMode(nextMode(g_schedule.mode));
    }
    if (!tickDue()) {
        return;
    }

    // Take the time before anything else, so the work and the printing do not move what is measured.
    const unsigned long start_us = micros();
    if (s_is_first_tick) {
        s_prev_start_us = start_us;
        s_is_first_tick = false;
    }
    const long dt_us = static_cast<long>(start_us - s_prev_start_us);
    const long err_us = static_cast<long>(start_us - (g_schedule.mode_start_us + g_schedule.tick_in_mode * kPeriodUs));
    s_prev_start_us = start_us;

    const bool is_stall = (g_schedule.tick_in_mode % kStallEveryTicks) == kStallEveryTicks - 1;
    const unsigned long work_us = doWork(is_stall ? kWorkUs + kStallUs : kWorkUs);

    vne::lab::TelemetryLine line(Serial);
    line.add(F("mode"), static_cast<long>(g_schedule.mode)).add(F("dt_us"), dt_us);
    line.add(F("err_us"), err_us).add(F("work_us"), static_cast<long>(work_us));
    line.end();

    // The heartbeat counts ticks, not seconds: a loop that falls behind blinks slowly, which is the point.
    if (++s_heartbeat_ticks >= kHeartbeatTicks) {
        s_heartbeat_ticks = 0;
        s_is_lamp_on = !s_is_lamp_on;
        digitalWrite(pins::kLamp, s_is_lamp_on ? HIGH : LOW);
    }

    ++g_schedule.tick_in_mode;
    if (g_schedule.mode == Mode::eDelay) {
        delay(kPeriodMs);  // Mode 0: the period is this delay plus everything above, so it never reaches 50 Hz.
    }
}
